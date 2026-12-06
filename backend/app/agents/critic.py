"""
Critic Agent - Evaluates research quality and identifies gaps.

Performs deterministic source scoring and LLM-based sufficiency judgment.
"""

from typing import Dict, Any, List, Optional
from uuid import uuid4

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from app.orchestration.state import ResearchState, Source
from app.tools.credibility import score_source, deduplicate_sources
from app.core.logging import get_logger

logger = get_logger(__name__)


class CriticOutput(BaseModel):
    """Critic agent output."""
    sufficient: bool = Field(description="Whether research is sufficient")
    conflicts: List[Dict[str, Any]] = Field(default_factory=list, description="Detected conflicts")
    irrelevant_indices: List[int] = Field(default_factory=list, description="Indices of off-topic sources")
    gaps: List[str] = Field(default_factory=list, description="Identified research gaps")
    revision_count: int = Field(description="Current revision count")
    step_count: int = Field(description="Current step count")


CRITIC_SYSTEM_PROMPT = """You are a research critic. Your job is to evaluate the quality and completeness of collected research.

Tasks:
1. Review all collected sources (already scored for credibility)
2. Identify any conflicting information between sources
3. Flag sources that are off-topic or irrelevant to the research question
4. Identify specific gaps where more research is needed
5. Judge whether the research is sufficient to write a comprehensive report

Guidelines:
- Be thorough but fair in evaluation
- Conflicts should be specific (e.g., "Source A says X, Source B says Y")
- Gaps should be specific research questions that remain unanswered
- Off-topic sources are those that don't address the research question at all
- Consider source credibility scores when weighing evidence

Output ONLY the JSON object matching the CriticOutput schema."""


async def critic_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Critic node - evaluates research quality.

    Runs after all researchers complete.
    """
    from app.agents.llm import get_reasoning_llm

    sources = state.get("sources", [])
    evidence = state.get("evidence", [])
    question = state.get("question", "")
    revision_count = state.get("revision_count", 0)
    step_count = state.get("step_count", 0)
    max_revisions = state.get("max_revisions", 2)
    max_steps = state.get("max_steps", 10)

    logger.info("critic_starting", sources_count=len(sources), evidence_count=len(evidence))

    try:
        # Step 1: Deterministic deduplication and scoring
        unique_sources = deduplicate_sources(state.get("sources", []))
        scored_sources = [score_source(s.get("url", ""), s.get("content", ""), s) for s in unique_sources]

        # Step 2: LLM-based evaluation
        llm = get_reasoning_llm()
        parser = PydanticOutputParser(pydantic_object=CriticOutput)

        # Prepare source summaries for LLM
        source_summaries = []
        for i, s in enumerate(scored_sources):
            source_summaries.append({
                "index": i,
                "title": s.get("title", ""),
                "url": s.get("url", ""),
                "source_type": s.get("source_type", ""),
                "credibility_score": s.get("credibility_score", 0),
                "excerpt": s.get("content", "")[:500] if s.get("content") else "",
            })

        messages = [
            SystemMessage(content=CRITIC_SYSTEM_PROMPT),
            HumanMessage(content=f"""
Research Question: {state.get('question', '')}

Sources ({len(scored_sources)} total):
{json.dumps(source_summaries, indent=2)}

Current revision: {revision_count}/{state.get('max_revisions', 2)}
Current step: {step_count}/{state.get('max_steps', 10)}

{parser.get_format_instructions()}
"""),
        ]

        response = await get_reasoning_llm().ainvoke(messages)
        result = parser.parse(response.content)

        # Mark off-topic sources
        for idx in result.irrelevant_indices:
            if 0 <= idx < len(scored_sources):
                scored_sources[idx]["is_off_topic"] = True

        logger.info(
            "critic_completed",
            sufficient=result.sufficient,
            conflicts_count=len(result.conflicts),
            irrelevant_count=len(result.irrelevant_indices),
            gaps_count=len(result.gaps),
        )

        return {
            "sources": [dict(s) if hasattr(s, "model_dump") else s for s in scored_sources],
            "critique": dict(result) if hasattr(result, "model_dump") else result,
            "revision_count": revision_count + 1,
            "step_count": step_count,
        }

    except Exception as e:
        logger.error("critic_failed", error=str(e))
        # Fail-open: assume sufficient to prevent infinite loops
        return {
            "sources": state.get("sources", []),
            "critique": {
                "sufficient": True,
                "conflicts": [],
                "irrelevant_indices": [],
                "gaps": [],
                "revision_count": revision_count + 1,
                "step_count": step_count,
            },
            "revision_count": revision_count + 1,
            "step_count": step_count,
        }