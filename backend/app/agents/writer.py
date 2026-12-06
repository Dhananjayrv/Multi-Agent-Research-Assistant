"""
Writer Agent - Synthesizes the final research report.

Generates comprehensive, structured reports with proper citations.
"""

from typing import Dict, Any, List
from uuid import uuid4

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from app.orchestration.state import ResearchState, Source, Evidence
from app.core.logging import get_logger

logger = get_logger(__name__)


class WriterOutput(BaseModel):
    """Writer agent output."""
    executive_summary: str = Field(description="Executive summary")
    methodology: str = Field(description="Research methodology description")
    findings: List[Dict[str, Any]] = Field(default_factory=list, description="Main findings")
    conflicting_findings: List[Dict[str, Any]] = Field(default_factory=list, description="Conflicting findings")
    limitations: List[str] = Field(default_factory=list, description="Research limitations")
    conclusions: List[str] = Field(default_factory=list, description="Conclusions")
    recommendations: List[str] = Field(default_factory=list, description="Recommendations")
    source_references: List[Dict[str, Any]] = Field(default_factory=list, description="Source references")
    markdown_content: str = Field(description="Complete markdown report")


WRITER_SYSTEM_PROMPT = """You are a research report writer. Your job is to synthesize research findings into a comprehensive, well-structured report.

Input:
- Research question
- Verified sources with credibility scores
- Verified evidence with claims and excerpts
- Fact-check results (verified, partial, unsupported, conflicting)
- Detected conflicts

Requirements:
1. Write in clear, professional academic style
2. Cite sources using [n] format where n is the source reference number
3. Include ALL sections: Executive Summary, Methodology, Findings, Conflicting Findings, Limitations, Conclusions, Recommendations, References
3. DO NOT write a References section - it will be assembled from code
4. Every factual claim MUST have a citation [n]
5. Flag conflicting findings explicitly
5. Note limitations honestly
6. Be objective and evidence-based

Citation format: Use [1], [2], [3] etc. corresponding to the source reference numbers provided.

Output ONLY the JSON object matching the WriterOutput schema."""


async def writer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Writer node - generates the final research report.

    Runs after fact checker completes.
    """
    from app.agents.llm import get_reasoning_llm

    sources = state.get("sources", [])
    evidence = state.get("evidence", [])
    question = state.get("question", "")
    fact_check = state.get("fact_check", {})
    conflicts = state.get("critique", {}).get("conflicts", [])

    # Filter out off-topic sources
    valid_sources = [s for s in sources if not s.get("is_off_topic", False)]

    # Create source reference list for citations
    source_refs = []
    for i, s in enumerate(valid_sources):
        source_refs.append({
            "ref_num": i + 1,
            "source_id": s.get("source_id", ""),
            "title": s.get("title", ""),
            "url": s.get("url", ""),
            "source_type": s.get("source_type", ""),
            "credibility_score": s.get("credibility_score", 0),
            "publication_date": s.get("publication_date"),
        })

    logger.info("writer_starting", sources_count=len(valid_sources), evidence_count=len(evidence))

    try:
        llm = get_reasoning_llm()
        parser = PydanticOutputParser(pydantic_object=WriterOutput)

        # Prepare context
        evidence_summary = []
        for e in evidence:
            if e.get("verification_status") in ["verified", "partially_supported"]:
                evidence_summary.append({
                    "claim": e.get("claim", ""),
                    "excerpt": e.get("excerpt", ""),
                    "source_id": e.get("source_id", ""),
                    "verification_status": e.get("verification_status", ""),
                })

        messages = [
            SystemMessage(content=WRITER_SYSTEM_PROMPT),
            HumanMessage(content=f"""
Research Question: {state.get('question', '')}

Sources ({len(source_refs)}):
{json.dumps(source_refs, indent=2)}

Evidence ({len(evidence_summary)} items):
{json.dumps(evidence_summary, indent=2)}

Conflicts Detected:
{json.dumps(conflicts, indent=2)}

Fact Check Results:
{json.dumps(state.get('fact_check', {}), indent=2)}

{parser.get_format_instructions()}
"""),
        ]

        response = await get_reasoning_llm().ainvoke(messages)
        result = parser.parse(response.content)

        # Assemble complete report with code-built references
        full_report = _assemble_report(result, source_refs, conflicts)

        logger.info("writer_completed", report_length=len(full_report))

        result_dict = dict(result) if hasattr(result, "model_dump") else result
        return {
            "report": {
                **result_dict,
                "markdown_content": full_report,
                "source_references": source_refs,
                "conflicting_findings": conflicts,
            },
            "step_count": state.get("step_count", 0) + 1,
        }

    except Exception as e:
        logger.error("writer_failed", error=str(e))
        # Fallback report
        fallback = _generate_fallback_report(state.get("question", ""), valid_sources)
        return {
            "report": fallback,
            "step_count": state.get("step_count", 0) + 1,
        }


def _assemble_report(
    writer_output: Any,
    source_refs: List[Dict[str, Any]],
    conflicts: List[Dict[str, Any]],
) -> str:
    """Assemble complete markdown report with code-built references."""
    from datetime import datetime

    sections = []

    # Title
    sections.append(f"# Research Report\n")
    sections.append(f"**Question:** {writer_output.executive_summary[:200]}...\n")
    sections.append(f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}\n")
    sections.append("---\n")

    # Executive Summary
    sections.append("## Executive Summary\n")
    sections.append(f"{writer_output.executive_summary}\n")

    # Methodology
    sections.append("## Methodology\n")
    sections.append(f"{writer_output.methodology}\n")

    # Findings
    sections.append("## Key Findings\n")
    for finding in writer_output.findings:
        claim = finding.get("claim", "")
        evidence_ids = finding.get("evidence_ids", [])
        citations = "".join([f"[{eid}]" for eid in evidence_ids])
        sections.append(f"- {claim} {citations}\n")

    # Conflicting Findings
    if writer_output.conflicting_findings:
        sections.append("## Conflicting Findings\n")
        for conflict in writer_output.conflicting_findings:
            sections.append(f"- **{conflict.get('claim', '')}**: {conflict.get('description', '')}\n")

    # Limitations
    if writer_output.limitations:
        sections.append("## Limitations\n")
        for lim in writer_output.limitations:
            sections.append(f"- {lim}\n")

    # Conclusions
    sections.append("## Conclusions\n")
    for conc in writer_output.conclusions:
        sections.append(f"- {conc}\n")

    # Recommendations
    if writer_output.recommendations:
        sections.append("## Recommendations\n")
        for rec in writer_output.recommendations:
            sections.append(f"- {rec}\n")

    # References (code-assembled)
    sections.append("## References\n")
    for ref in writer_output.source_references:
        ref_num = ref.get("ref_num", 0)
        title = ref.get("title", "Untitled")
        url = ref.get("url", "")
        source_type = ref.get("source_type", "")
        credibility = ref.get("credibility_score", 0)

        ref_str = f"[{ref_num}] {title}"
        if url:
            ref_str += f" - {url}"
        ref_str += f" ({source_type}, credibility: {credibility:.1f})"
        sections.append(f"{ref_str}\n")

    return "\n".join(sections)


def _generate_fallback_report(question: str, sources: List[Dict]) -> Dict[str, Any]:
    """Generate a minimal fallback report."""
    from datetime import datetime

    markdown = f"""# Research Report

**Question:** {question}

**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}

---

## Executive Summary
Research completed with {len(sources)} sources. Automated report generation encountered an issue; this is a fallback report.

## Methodology
Research conducted using multi-agent system with web search and document retrieval.

## Findings
- Research completed with {len(sources)} sources collected.

## Limitations
- Automated report generation failed; manual review recommended.

## Conclusions
- Research completed but report generation requires manual completion.

## References
""" + "\n".join([f"[{i+1}] {s.get('title', 'Untitled')} - {s.get('url', '')}" for i, s in enumerate(sources)])

    return {
        "executive_summary": "Research completed with fallback report.",
        "methodology": "Multi-agent research with web search and document retrieval.",
        "findings": [{"claim": f"Research completed with {len(sources)} sources", "evidence_ids": []}],
        "conflicting_findings": [],
        "limitations": ["Automated report generation failed"],
        "conclusions": ["Manual review recommended"],
        "recommendations": ["Review sources manually"],
        "source_references": [
            {"ref_num": i+1, "source_id": s.get("source_id", ""), "title": s.get("title", ""), "url": s.get("url", ""), "source_type": s.get("source_type", ""), "credibility_score": s.get("credibility_score", 0)}
            for i, s in enumerate(sources)
        ],
        "markdown_content": markdown,
    }