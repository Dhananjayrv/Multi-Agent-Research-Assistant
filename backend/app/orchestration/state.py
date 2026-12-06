"""
LangGraph state definitions for the Multi-Agent Research Assistant.

Defines the typed state schema for the research workflow.
"""

from typing import List, Dict, Any, Optional, Annotated
from uuid import UUID
from operator import add

from pydantic import BaseModel, Field
from typing_extensions import TypedDict


class Source(TypedDict):
    """Source information."""
    source_id: str
    url: Optional[str]
    title: str
    source_type: str
    credibility_score: float
    authority_score: float
    relevance_score: float
    recency_score: float
    publication_date: Optional[str]
    domain: Optional[str]
    content: Optional[str]
    content_hash: str
    is_off_topic: bool
    metadata: Dict[str, Any]


class Evidence(TypedDict):
    """Evidence information."""
    evidence_id: str
    source_id: str
    claim: str
    excerpt: str
    offset_start: int
    offset_end: int
    content_hash: str
    verification_status: str
    supporting_sources: List[str]
    contradicting_sources: List[str]
    verification_notes: Optional[str]


class SubQuestion(TypedDict):
    """Sub-question in research plan."""
    id: str
    question: str
    priority: int
    expected_sources: int
    agent_type: str


class Critique(TypedDict):
    """Critic agent output."""
    sufficient: bool
    conflicts: List[Dict[str, Any]]
    irrelevant_indices: List[int]
    gaps: List[str]
    revision_count: int
    step_count: int


class ResearchState(TypedDict):
    """
    Main research state for LangGraph.

    Uses Annotated with operator.add for parallel researcher outputs.
    """
    # Input
    research_id: str
    question: str
    depth: str
    preferred_domains: List[str]
    document_ids: List[str]
    model_provider: Optional[str]
    model_name: Optional[str]

    # Plan
    plan: List[SubQuestion]
    max_revisions: int
    max_steps: int

    # Execution state
    revision_count: int
    step_count: int
    errors: Annotated[List[str], add]

    # Research results (merged from parallel researchers)
    sources: Annotated[List[Source], add]
    evidence: Annotated[List[Evidence], add]

    # Critique
    critique: Optional[Critique]
    pending_gaps: List[str]

    # Report
    report: Optional[Dict[str, Any]]

    # Metadata
    revision_count: int
    step_count: int
    start_time: str
    total_tokens: int
    total_cost_usd: float


class PlannerOutput(BaseModel):
    """Planner agent output."""
    sub_questions: List[SubQuestion]
    estimated_sources: int
    estimated_duration_seconds: int
    max_revisions: int
    max_steps: int


class ResearcherPayload(BaseModel):
    """Payload sent to each researcher."""
    sub_question: SubQuestion
    local_model: str
    sources_per_subquestion: int
    preferred_domains: List[str]
    document_ids: List[str]


class ResearcherOutput(BaseModel):
    """Researcher agent output."""
    sub_question_id: str
    sources: List[Source]
    evidence: List[Evidence]
    step_count: int
    errors: List[str]


class CriticOutput(BaseModel):
    """Critic agent output."""
    sufficient: bool
    conflicts: List[Dict[str, Any]]
    irrelevant_indices: List[int]
    gaps: List[str]
    revision_count: int
    step_count: int


class ReflectorOutput(BaseModel):
    """Reflector agent output."""
    needs_more_research: bool
    pending_gaps: List[str]


class WriterOutput(BaseModel):
    """Writer agent output."""
    executive_summary: str
    methodology: str
    findings: List[Dict[str, Any]]
    conflicting_findings: List[Dict[str, Any]]
    limitations: List[str]
    conclusions: List[str]
    recommendations: List[str]
    source_references: List[Dict[str, Any]]
    markdown_content: str


def initial_state(
    research_id: str,
    question: str,
    depth: str,
    preferred_domains: list,
    document_ids: list,
    model_provider: str = None,
    model_name: str = None,
) -> ResearchState:
    """
    Create initial research state.
    
    Args:
        research_id: Unique research ID
        question: Research question
        depth: Research depth (quick, standard, deep)
        preferred_domains: List of preferred domains
        document_ids: List of document IDs
        model_provider: Optional model provider
        model_name: Optional model name
    
    Returns:
        Initial ResearchState
    """
    from datetime import datetime
    
    return ResearchState(
        # Input
        research_id=research_id,
        question=question,
        depth=depth,
        preferred_domains=preferred_domains,
        document_ids=document_ids,
        model_provider=model_provider,
        model_name=model_name,
        
        # Plan
        plan=[],
        max_revisions=3,
        max_steps=10,
        
        # Execution state
        revision_count=0,
        step_count=0,
        errors=[],
        
        # Research results
        sources=[],
        evidence=[],
        
        # Critique
        critique=None,
        pending_gaps=[],
        
        # Report
        report=None,
        
        # Metadata
        start_time=datetime.utcnow().isoformat(),
        total_tokens=0,
        total_cost_usd=0.0,
    )