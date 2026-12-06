"""
Evidence verification service.

Provides deterministic claim verification against source passages.
"""

import hashlib
from typing import List, Dict, Any, Optional, Tuple
from uuid import uuid4

from app.core.logging import get_logger
from app.agents.llm import get_reasoning_llm

logger = get_logger(__name__)


class EvidenceVerifier:
    """Verifies claims against source passages."""

    def __init__(self):
        self.llm = get_reasoning_llm()

    def verify_claim(
        self,
        claim: str,
        evidence: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Verify a claim against evidence passages.

        Returns verification result with status and supporting evidence.
        """
        if not evidence:
            return {
                "claim": claim,
                "status": "unsupported",
                "supporting_evidence": [],
                "confidence": 0.0,
            }

        # Simple deterministic check first
        supporting = []
        for e in evidence:
            if self._claim_supported_by_excerpt(claim, e.get("excerpt", "")):
                supporting.append(e)

        if supporting:
            # Calculate confidence based on number and quality of supporting evidence
            confidence = min(1.0, len(supporting) * 0.3)
            return {
                "claim": claim,
                "status": "verified",
                "supporting_evidence": [e.get("evidence_id") for e in supporting],
                "confidence": confidence,
            }

        return {
            "claim": claim,
            "status": "unsupported",
            "supporting_evidence": [],
            "confidence": 0.0,
        }

    def _claim_supported_by_excerpt(self, claim: str, excerpt: str) -> bool:
        """Simple deterministic check if claim is supported by excerpt."""
        # Normalize
        claim_lower = claim.lower().strip()
        excerpt_lower = excerpt.lower().strip()

        # Check for key terms from claim in excerpt
        claim_words = set(claim_lower.split())
        excerpt_words = set(excerpt_lower.split())

        # Require at least 50% overlap of significant words
        significant_words = {w for w in claim_words if len(w) > 3}
        if not significant_words:
            return False

        matches = significant_words & excerpt_words
        overlap = len(matches) / len(significant_words)

        return overlap >= 0.5

    async def verify_claims_batch(
        self,
        claims: List[str],
        evidence: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Verify multiple claims against evidence."""
        results = []
        for claim in claims:
            result = self.verify_claim(claim, evidence)
            results.append(result)
        return results

    async def detect_conflicts(
        self,
        claims: List[str],
        evidence: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Detect conflicting claims in evidence."""
        conflicts = []

        # Group evidence by claim
        for claim in claims:
            supporting = []
            contradicting = []

            for e in evidence:
                excerpt = e.get("excerpt", "").lower()
                claim_lower = e.get("claim", "").lower()

                # Check if excerpt supports or contradicts
                if self._excerpt_contradicts_claim(claim, excerpt):
                    contradicting.append(e)
                elif self._claim_supported_by_excerpt(claim, excerpt):
                    supporting.append(e)

            if contradicting:
                conflicts.append({
                    "claim": claim,
                    "supporting_count": len(supporting),
                    "contradicting_count": len(contradicting),
                    "contradicting_evidence": [e.get("evidence_id") for e in contradicting],
                })

        return conflicts

    def _excerpt_contradicts_claim(self, claim: str, excerpt: str) -> bool:
        """Check if excerpt contradicts claim."""
        # Simple contradiction detection
        claim_lower = claim.lower()
        excerpt_lower = excerpt.lower()

        # Check for negation patterns
        negation_words = ["not", "no", "never", "cannot", "does not", "did not", "is not", "are not"]
        for neg in negation_words:
            if neg in excerpt_lower and neg not in claim_lower:
                # Potential contradiction
                return True

        return False

    def calculate_content_hash(self, text: str) -> str:
        """Calculate SHA256 hash of text content."""
        return hashlib.sha256(text.encode()).hexdigest()

    def verify_excerpt_integrity(
        self,
        excerpt: str,
        source_content: str,
        offset_start: int,
        offset_end: int,
    ) -> bool:
        """Verify that excerpt matches source content at given offsets."""
        if offset_start < 0 or offset_end > len(source_content):
            return False

        actual_excerpt = source_content[offset_start:offset_end]
        return excerpt.strip() == actual_excerpt.strip()


# Global instance
_verifier: Optional["EvidenceVerifier"] = None


def get_evidence_verifier() -> EvidenceVerifier:
    """Get or create evidence verifier instance."""
    global _verifier
    if _verifier is None:
        _verifier = EvidenceVerifier()
    return _verifier