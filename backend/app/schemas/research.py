"""
Pydantic schemas for the Multi-Agent Research Assistant.

These schemas define the API contract for request/response validation
and serialization.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ResearchDepth(str, Enum):
    """Research depth presets."""
    QUICK = "quick"
    STANDARD = "standard"
    DEEP = "deep"


class ResearchStatus(str, Enum):
    """Research session status."""
    QUEUED = "queued"
    PLANNING = "planning"
    RESEARCHING = "researching"
    CRITIQUING = "critiquing"
    REFLECTING = "reflecting"
    WRITING = "writing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class SourceType(str, Enum):
    """Source type enumeration."""
    WEB = "web"
    ARXIV = "arxiv"
    DOCUMENT = "document"
    INTERNAL = "internal"


class VerificationStatus(str, Enum):
    """Claim verification status."""
    VERIFIED = "verified"
    PARTIALLY_SUPPORTED = "partially_supported"
    UNSUPPORTED = "unsupported"
    CONFLICTING = "conflicting"
    VERIFICATION_UNAVAILABLE = "verification_unavailable"


class AgentType(str, Enum):
    """Research agent types."""
    PLANNER = "planner"
    WEB_RESEARCHER = "web_researcher"
    DOCUMENT_RESEARCHER = "document_researcher"
    TECHNICAL_SPECIALIST = "technical_specialist"
    ACADEMIC_SPECIALIST = "academic_specialist"
    CRITIC = "critic"
    REFLECTOR = "reflector"
    FACT_CHECKER = "fact_checker"
    WRITER = "writer"


# Request Models
class ResearchRequest(BaseModel):
    """Research request payload."""
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "question": "How does retrieval augmented generation reduce hallucinations in language models?",
            "depth": "standard",
            "preferred_domains": ["arxiv.org", "openai.com"],
            "model_provider": "openai",
        }
    })

    question: str = Field(..., min_length=10, max_length=5000, description="Research question")
    depth: str = Field(default="standard", pattern="^(quick|standard|deep)$")
    preferred_domains: Optional[List[str]] = Field(default_factory=list)
    document_ids: Optional[List[str]] = Field(default_factory=list)
    model_provider: Optional[str] = Field(default=None)
    model_name: Optional[str] = Field(default=None)


class DocumentUploadRequest(BaseModel):
    """Document upload request."""
    filename: str
    file_type: str
    content: str  # Base64 encoded


# Response Models
class ResearchResponse(BaseModel):
    """Research submission response."""
    research_id: str
    status: str
    message: str


class ResearchStatus(BaseModel):
    """Research session status."""
    research_id: str
    question: str
    depth: str
    status: str
    progress: float
    current_step: Optional[str] = None
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None
    error: Optional[str] = None


class SubQuestion(BaseModel):
    """Sub-question in research plan."""
    id: str
    question: str
    priority: int
    expected_sources: int
    agent_type: str


class ResearchPlan(BaseModel):
    """Research plan with sub-questions."""
    research_id: str
    sub_questions: List[SubQuestion]
    estimated_sources: int
    estimated_duration_seconds: int
    max_revisions: int
    max_steps: int


class SourceInfo(BaseModel):
    """Source information."""
    source_id: str
    url: Optional[str] = None
    title: str
    source_type: str
    credibility_score: float
    authority_score: float
    relevance_score: float
    recency_score: float
    publication_date: Optional[str] = None
    domain: Optional[str] = None
    is_off_topic: bool = False


class EvidenceInfo(BaseModel):
    """Evidence information."""
    evidence_id: str
    source_id: str
    claim: str
    excerpt: str
    offset_start: int
    offset_end: int
    content_hash: str
    verification_status: str
    supporting_sources: List[str] = Field(default_factory=list)
    contradicting_sources: List[str] = Field(default_factory=list)


class Finding(BaseModel):
    """Research finding."""
    claim: str
    evidence_ids: List[str]
    confidence: float
    supporting_sources: List[str]


class ConflictingFinding(BaseModel):
    """Conflicting finding."""
    claim: str
    evidence_ids: List[str]
    conflicting_evidence_ids: List[str]
    description: str


class ResearchReport(BaseModel):
    """Complete research report."""
    research_id: str
    executive_summary: str
    methodology: str
    findings: List[Finding]
    conflicting_findings: List[ConflictingFinding]
    limitations: List[str]
    conclusions: List[str]
    recommendations: List[str]
    sources: List[Dict[str, Any]]
    generated_at: str


class SourceInfo(BaseModel):
    """Source information."""
    source_id: str
    url: Optional[str] = None
    title: str
    source_type: str
    credibility_score: float
    authority_score: float
    relevance_score: float
    recency_score: float
    publication_date: Optional[str] = None
    domain: Optional[str] = None
    is_off_topic: bool = False


class ResearchReport(BaseModel):
    """Complete research report."""
    research_id: str
    executive_summary: str
    methodology: str
    findings: List[Dict[str, Any]]
    conflicting_findings: List[Dict[str, Any]]
    limitations: List[str]
    conclusions: List[str]
    recommendations: List[str]
    sources: List[SourceInfo]
    generated_at: str


class CancelResponse(BaseModel):
    """Cancel response."""
    research_id: str
    status: str
    message: str


class ResearchEvent(BaseModel):
    """Research execution event."""
    event_id: str
    event_type: str
    agent_name: Optional[str] = None
    message: str
    metadata: Dict[str, Any] = {}
    timestamp: str
    duration_ms: Optional[int] = None


class ResearchEventsResponse(BaseModel):
    """Research events response."""
    research_id: str
    cursor: int
    events: List[ResearchEvent]
    has_more: bool


class DocumentUploadResponse(BaseModel):
    """Document upload response."""
    document_id: str
    filename: str
    status: str
    message: str


class DocumentInfo(BaseModel):
    """Document information."""
    document_id: str
    filename: str
    file_type: str
    size_bytes: int
    status: str
    chunks_count: int
    created_at: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str


class ReadyResponse(BaseModel):
    """Readiness check response."""
    status: str
    version: str
    dependencies: Dict[str, str] = {}


class ExportRequest(BaseModel):
    """Export request."""
    format: str = Field(default="markdown", pattern="^(markdown|html|json|pdf)$")


class ExportResponse(BaseModel):
    """Export response."""
    research_id: str
    format: str
    content: str


class ErrorResponse(BaseModel):
    """Error response."""
    error: str
    detail: str