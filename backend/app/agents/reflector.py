"""
Reflector Agent - Deterministic loop control.

Decides whether to continue research or proceed to fact-checking/writing.
Pure Python - no LLM calls for guaranteed termination.
"""

from typing import Dict, Any, List

from app.orchestration.state import ResearchState
from app.core.logging import get_logger

logger = get_logger(__name__)


async def reflector_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Reflector node - deterministic loop/stop decision.

    Pure Python logic - no LLM calls.
    Guarantees loop termination regardless of model behavior.
    """
    critique = state.get("critique", {})
    revision_count = state.get("revision_count", 0)
    step_count = state.get("step_count", 0)
    max_revisions = state.get("max_revisions", 2)
    max_steps = state.get("max_steps", 10)

    # Check hard limits first
    if revision_count >= max_revisions:
        logger.info("reflector_stop_max_revisions", revision_count=revision_count, max=max_revisions)
        return {
            "pending_gaps": [],
            "step_count": step_count,
        }

    if step_count >= max_steps:
        logger.info("reflector_stop_max_steps", step_count=step_count, max=max_steps)
        return {
            "pending_gaps": [],
            "step_count": step_count,
        }

    # Check critic verdict
    sufficient = critique.get("sufficient", True)
    gaps = critique.get("gaps", [])

    if sufficient and not gaps:
        logger.info("reflector_stop_sufficient")
        return {
            "pending_gaps": [],
            "step_count": step_count,
        }

    # Not sufficient - continue with gaps
    logger.info("reflector_continue", gaps_count=len(gaps))

    # Convert gaps to sub-questions for next research round
    pending_gaps = []
    for i, gap in enumerate(gaps):
        pending_gaps.append({
            "id": f"gap_{uuid4()}",
            "question": gap,
            "priority": len(gaps) - i,
            "expected_sources": 3,
            "agent_type": "web_researcher",
        })

    return {
        "pending_gaps": pending_gaps,
        "step_count": step_count,
    }


def should_continue_research(state: Dict[str, Any]) -> bool:
    """Check if research should continue (for conditional edges)."""
    critique = state.get("critique", {})
    revision_count = state.get("revision_count", 0)
    step_count = state.get("step_count", 0)
    max_revisions = state.get("max_revisions", 2)
    max_steps = state.get("max_steps", 10)

    if revision_count >= max_revisions:
        return False
    if step_count >= max_steps:
        return False

    sufficient = critique.get("sufficient", True)
    gaps = critique.get("gaps", [])

    return not sufficient or len(gaps) > 0