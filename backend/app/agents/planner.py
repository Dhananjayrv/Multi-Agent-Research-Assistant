"""
Planner Agent - Decomposes research questions into sub-questions.

Uses a reasoning model to break down complex research questions
into independent, researchable sub-questions.
"""

from typing import Dict, Any, List
from uuid import uuid4

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from app.orchestration.state import ResearchState, SubQuestion
from app.core.logging import get_logger

logger = get_logger(__name__)


class PlannerOutput(BaseModel):
    """Planner agent output."""
    sub_questions: List[SubQuestion] = Field(
        description="List of sub-questions to research"
    )
    estimated_sources: int = Field(
        description="Estimated total number of sources needed"
    )
    estimated_duration_seconds: int = Field(
        description="Estimated duration in seconds"
    )
    max_revisions: int = Field(
        default=2,
        description="Maximum critic revisions allowed"
    )
    max_steps: int = Field(
        default=10,
        description="Maximum researcher steps allowed"
    )


PLANNER_SYSTEM_PROMPT = """You are a research planner. Your job is to decompose a complex research question into independent, researchable sub-questions.

Guidelines:
1. Break the main question into 2-6 sub-questions based on depth
2. Each sub-question should be specific and independently researchable
3. Assign appropriate agent types: web_researcher, document_researcher, technical_specialist, academic_specialist
4. Set priority (higher = more important)
5. Estimate sources needed per sub-question
5. Output valid JSON matching the PlannerOutput schema

Depth presets:
- quick: 2-3 sub-questions, 3 sources each, max 1 revision
- standard: 3-5 sub-questions, 5 sources each, max 2 revisions
- deep: 5-8 sub-questions, 8 sources each, max 3 revisions

Agent types:
- web_researcher: General web search and content extraction
- document_researcher: Search uploaded documents and vector store
- technical_specialist: Technical documentation, APIs, specifications
- academic_specialist: Academic papers, citations, arXiv

Output ONLY the JSON object matching the PlannerOutput schema."""


async def planner_node(state: dict) -> dict:
    """
    Planner node - creates research plan from question.

    This node runs once at the start of the research workflow.
    """
    from app.agents.llm import get_reasoning_llm

    question = state.get("question", "")
    depth = state.get("depth", "standard")
    preferred_domains = state.get("preferred_domains", [])
    document_ids = state.get("document_ids", [])

    logger.info("planner_starting", question=question[:100], depth=depth)

    try:
        llm = get_reasoning_llm()
        parser = PydanticOutputParser(pydantic_object=PlannerOutput)

        # Build context
        context = f"""
Research Question: {question}
Depth: {depth}
Preferred Domains: {', '.join(preferred_domains) if preferred_domains else 'Any'}
Document IDs: {len(document_ids)} documents available
"""

        messages = [
            SystemMessage(content=PLANNER_SYSTEM_PROMPT),
            HumanMessage(content=f"{context}\n\n{parser.get_format_instructions()}"),
        ]

        response = await llm.ainvoke(messages)
        result = parser.parse(response.content)

        logger.info(
            "planner_completed",
            sub_questions_count=len(result.sub_questions),
            estimated_sources=result.estimated_sources,
        )

        return {
            "plan": [dict(sq) for sq in result.sub_questions],
            "max_revisions": result.max_revisions,
            "max_steps": result.max_steps,
            "step_count": 0,
            "revision_count": 0,
        }

    except Exception as e:
        logger.error("planner_failed", error=str(e))
        # Fallback plan
        fallback_subquestions = [
            {
                "id": str(uuid4()),
                "question": f"Overview of {state.get('question', '')}",
                "priority": 1,
                "expected_sources": 3,
                "agent_type": "web_researcher",
            }
        ]
        return {
            "plan": fallback_subquestions,
            "max_revisions": 1,
            "max_steps": 5,
            "step_count": 0,
            "revision_count": 0,
        }