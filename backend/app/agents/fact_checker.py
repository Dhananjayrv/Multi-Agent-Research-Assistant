"""
Fact Checker Agent - Verifies claims against evidence.

Compares claims against source passages, identifies unsupported
and conflicting claims.
"""

from typing import Dict, Any, List, Optional
from uuid import uuid4

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from app.orchestration.state import ResearchState, Evidence
from app.core.logging import get_logger

logger = get_logger(__name__)


class FactCheckOutput(BaseModel):
    """Fact checker output."""
    verified_claims: List[Dict[str, Any]] = Field(default_factory=list)
    partially_supported: List[Dict[str, Any]] = Field(default_factory=list)
    unsupported_claims: List[Dict[str, Any]] = Field(default_factory=list)
    conflicting_claims: List[Dict[str, Any]] = Field(default_factory=list)


FACT_CHECKER_SYSTEM_PROMPT = """You are a fact checker. Your job is to verify claims against extracted evidence.

Input:
- A list of claims from the draft report
- A list of evidence with source passages and verification status

Tasks:
1. For each claim, find supporting evidence
2. Compare claim against exact source passages
3. Identify:
   - Verified: Claim directly supported by evidence
   - Partially supported: Claim partially supported, needs qualification
   - Unsupported: Claim has no supporting evidence
   - Conflicting: Evidence contradicts the claim

Guidelines:
- Be precise: match claims to exact evidence passages
- Consider evidence verification status (verified, partial, unsupported)
- If evidence contradicts a claim, mark as conflicting
- If no evidence supports a claim, mark as unsupported
- Evidence with "verified" status counts as strong support
- Evidence with "partially_supported" counts as weak support

Output ONLY the JSON object matching the FactCheckOutput schema."""


async def fact_checker_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fact checker node - verifies claims against evidence.

    Runs after reflector approves proceeding to writing.
    """
    from app.agents.llm import get_reasoning_llm

    evidence = state.get("evidence", [])
    question = state.get("question", "")

    logger.info("fact_checker_starting", evidence_count=len(evidence))

    try:
        # Extract claims from the report (if available) or from evidence
        claims = _extract_claims_from_evidence(evidence)

        if not claims:
            logger.info("fact_checker_no_claims")
            return {"evidence": state.get("evidence", [])}

        llm = get_reasoning_llm()
        parser = PydanticOutputParser(pydantic_object=FactCheckOutput)

        # Prepare evidence for LLM
        evidence_summaries = []
        for e in evidence:
            evidence_summaries.append({
                "evidence_id": e.get("evidence_id", ""),
                "source_id": e.get("source_id", ""),
                "claim": e.get("claim", ""),
                "excerpt": e.get("excerpt", ""),
                "verification_status": e.get("verification_status", ""),
                "content_hash": e.get("content_hash", ""),
            })

        messages = [
            SystemMessage(content=FACT_CHECKER_SYSTEM_PROMPT),
            HumanMessage(content=f"""
Research Question: {state.get('question', '')}

Claims to verify ({len(claims)}):
{json.dumps(claims, indent=2)}

Available Evidence ({len(evidence_summaries)} items):
{json.dumps(evidence_summaries, indent=2)}

{parser.get_format_instructions()}
"""),
        ]

        response = await get_reasoning_llm().ainvoke(messages)
        result = parser.parse(response.content)

        # Update evidence verification status based on fact check
        updated_evidence = []
        for e in evidence:
            e_copy = e.copy()
            e_id = e.get("evidence_id", "")
            
            # Check if this evidence supports any verified claim
            verified = False
            for vc in result.verified_claims:
                if e.get("claim") in vc.get("claim", ""):
                    verified = True
                    break
            
            if verified:
                e_copy["verification_status"] = "verified"
            elif any(e.get("claim") in pc.get("claim", "") for pc in result.partially_supported):
                e_copy["verification_status"] = "partially_supported"
            elif any(e.get("claim") in uc.get("claim", "") for uc in result.unsupported_claims):
                e_copy["verification_status"] = "unsupported"
            elif any(e.get("claim") in cc.get("claim", "") for cc in result.conflicting_claims):
                e_copy["verification_status"] = "conflicting"
            
            updated_evidence.append(e_copy)

        logger.info(
            "fact_checker_completed",
            verified=len(result.verified_claims),
            partial=len(result.partially_supported),
            unsupported=len(result.unsupported_claims),
            conflicting=len(result.conflicting_claims),
        )

        return {
            "evidence": updated_evidence,
            "fact_check": dict(result) if hasattr(result, "model_dump") else result,
        }

    except Exception as e:
        logger.error("fact_checker_failed", error=str(e))
        return {"evidence": state.get("evidence", [])}


def _extract_claims_from_evidence(evidence: List[Dict[str, Any]]) -> List[str]:
    """Extract atomic claims from evidence."""
    claims = []
    for e in evidence:
        claim = e.get("claim", "")
        if claim and claim not in claims:
            claims.append(claim)
    return claims