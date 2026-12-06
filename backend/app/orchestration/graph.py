"""
LangGraph graph definition for the Multi-Agent Research Assistant.

Defines the agent workflow with parallel researcher dispatch and critic loop.
"""

from typing import Dict, Any, List, Optional
from uuid import uuid4

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from app.orchestration.state import ResearchState, PlannerOutput, CriticOutput, ReflectorOutput
from app.agents.planner import planner_node
from app.agents.researcher import researcher_node
from app.agents.critic import critic_node
from app.agents.reflector import reflector_node
from app.agents.writer import writer_node
from app.agents.fact_checker import fact_checker_node

from app.core.logging import get_logger

logger = get_logger(__name__)


def build_graph() -> StateGraph:
    """Build the LangGraph research workflow."""

    graph = StateGraph(ResearchState)

    # Add nodes
    graph.add_node("planner", planner_node)
    graph.add_node("researcher", researcher_node)
    graph.add_node("critic", critic_node)
    graph.add_node("reflector", reflector_node)
    graph.add_node("fact_checker", fact_checker_node)
    graph.add_node("writer", writer_node)

    # Define edges
    graph.add_edge(START, "planner")

    # Planner dispatches parallel researchers
    graph.add_conditional_edges(
        "planner",
        _dispatch_researchers,
        ["researcher"],
    )

    # Researchers converge to critic
    graph.add_edge("researcher", "critic")

    # Critic to reflector
    graph.add_edge("critic", "reflector")

    # Reflector decides: loop back to researcher or proceed to fact_checker
    graph.add_conditional_edges(
        "reflector",
        _reflect_router,
        {
            "researcher": "researcher",
            "fact_checker": "fact_checker",
        },
    )

    # Fact checker to writer
    graph.add_edge("fact_checker", "writer")

    # Writer to end
    graph.add_edge("writer", END)

    return graph.compile()


def _dispatch_researchers(state: ResearchState) -> List[Send]:
    """Dispatch researcher agents for each sub-question in parallel."""
    sends = []
    for sq in state.get("plan", []):
        payload = {
            "sub_question": sq,
            "local_model": state.get("local_model", "llama3.1:8b"),
            "sources_per_subquestion": _get_sources_per_depth(state.get("depth", "standard")),
            "preferred_domains": state.get("preferred_domains", []),
            "document_ids": state.get("document_ids", []),
        }
        sends.append(Send("researcher", payload))

    logger.info("dispatching_researchers", count=len(sends))
    return sends


def _reflect_router(state: ResearchState) -> str:
    """Route based on reflector decision."""
    critique = state.get("critique", {})
    needs_more = critique.get("needs_more_research", False)

    if needs_more:
        logger.info("reflector_decision_more_research_needed")
        return "researcher"
    else:
        logger.info("reflector_decision_proceed_to_fact_checker")
        return "fact_checker"


def _get_sources_per_depth(depth: str) -> int:
    """Get number of sources per sub-question based on depth."""
    presets = {
        "quick": 3,
        "standard": 5,
        "deep": 8,
    }
    return presets.get(depth, 5)


def initial_state(
    research_id: str,
    question: str,
    depth: str,
    preferred_domains: List[str],
    document_ids: List[str],
    model_provider: str,
    model_name: str,
) -> ResearchState:
    """Create initial research state."""
    from app.core.settings import get_settings

    settings = get_settings()
    depth_config = settings.RESEARCH_DEPTH_PRESETS.get(depth, settings.RESEARCH_DEPTH_PRESETS["standard"])

    return ResearchState(
        research_id=research_id,
        question=question,
        depth=depth,
        preferred_domains=preferred_domains,
        document_ids=document_ids,
        model_provider=model_provider,
        model_name=model_name,
        plan=[],
        max_revisions=depth_config["max_revisions"],
        max_steps=depth_config["max_steps"],
        revision_count=0,
        step_count=0,
        errors=[],
        sources=[],
        evidence=[],
        critique=None,
        pending_gaps=[],
        report=None,
        start_time=str(datetime.utcnow()),
        total_tokens=0,
        total_cost_usd=0.0,
    )