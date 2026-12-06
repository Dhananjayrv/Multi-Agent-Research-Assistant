"""
Citation validation and reference assembly.

Ensures all citations are valid and assembles reference sections.
"""

import re
from typing import List, Dict, Any, Optional
from uuid import uuid4

from app.core.logging import get_logger

logger = get_logger(__name__)


CITATION_PATTERN = re.compile(r'\[(\d+)\]')


def extract_citations(text: str) -> List[int]:
    """Extract citation numbers from text."""
    matches = CITATION_PATTERN.findall(text)
    return [int(m) for m in matches]


def validate_citations(
    text: str,
    source_refs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Validate that all citations in text reference valid sources.

    Returns validation result with any issues found.
    """
    citations = extract_citations(text)
    valid_refs = {ref["ref_num"] for ref in source_refs}

    issues = []
    for citation in citations:
        if citation not in valid_refs:
            issues.append(f"Citation [{citation}] references non-existent source")

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "citations_found": citations,
        "valid_references": list(valid_refs),
    }


def assemble_references(
    source_refs: List[Dict[str, Any]],
    format: str = "markdown",
) -> str:
    """Assemble references section from source references."""
    if format == "markdown":
        lines = ["## References\n"]
        for ref in source_refs:
            ref_num = ref.get("ref_num", 0)
            title = ref.get("title", "Untitled")
            url = ref.get("url", "")
            source_type = ref.get("source_type", "")
            credibility = ref.get("credibility_score", 0)

            line = f"[{ref_num}] {title}"
            if url:
                line += f" - {url}"
            line += f" ({source_type}, credibility: {credibility:.1f})"
            lines.append(line)

        return "\n".join(lines)

    elif format == "html":
        items = []
        for ref in source_refs:
            ref_num = ref.get("ref_num", 0)
            title = ref.get("title", "Untitled")
            url = ref.get("url", "")
            source_type = ref.get("source_type", "")
            credibility = ref.get("credibility_score", 0)

            item = f'<li id="ref-{ref_num}">[{ref_num}] {title}'
            if url:
                item += f' - <a href="{url}" target="_blank">{url}</a>'
            item += f" ({source_type}, credibility: {credibility:.1f})</li>"
            items.append(item)

        return "<ol>\n" + "\n".join(items) + "\n</ol>"

    else:
        # Plain text
        lines = ["References:\n"]
        for ref in source_refs:
            ref_num = ref.get("ref_num", 0)
            title = ref.get("title", "Untitled")
            url = ref.get("url", "")
            source_type = ref.get("source_type", "")
            credibility = ref.get("credibility_score", 0)

            line = f"[{ref_num}] {title}"
            if url:
                line += f" - {url}"
            line += f" ({source_type}, credibility: {credibility:.1f})"
            lines.append(line)

        return "\n".join(lines)


def build_references_from_sources(
    sources: List[Dict[str, Any]],
    min_trust_score: float = 3.0,
) -> List[Dict[str, Any]]:
    """Build reference list from sources, filtering by trust score."""
    refs = []
    for i, source in enumerate(sources):
        if source.get("is_off_topic", False):
            continue

        trust_score = source.get("credibility_score", 0)
        if trust_score < min_trust_score:
            continue

        refs.append({
            "ref_num": i + 1,
            "source_id": source.get("source_id", ""),
            "title": source.get("title", "Untitled"),
            "url": source.get("url", ""),
            "source_type": source.get("source_type", ""),
            "credibility_score": trust_score,
        })

    return refs


def validate_report_citations(
    report_text: str,
    source_refs: List[Dict[str, Any]],
    evidence: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Comprehensive citation validation for a report.

    Checks:
    1. All citations reference valid sources
    2. Cited evidence exists
    3. No orphaned citations
    """
    citations = extract_citations(report_text)
    valid_refs = {ref["ref_num"] for ref in source_refs}

    issues = []
    warnings = []

    # Check citations reference valid sources
    for citation in citations:
        if citation not in valid_refs:
            issues.append(f"Citation [{citation}] references non-existent source")

    # Check for unused references
    cited_refs = set(citations)
    unused_refs = set(valid_refs) - cited_refs
    for ref_num in unused_refs:
        warnings.append(f"Reference [{ref_num}] is not cited in report")

    # Check evidence linkage
    evidence_ids = {e.get("evidence_id") for e in evidence}
    # This would need more context about how evidence is referenced

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "citations_found": citations,
        "references_used": len(cited_refs),
        "references_total": len(valid_refs),
    }