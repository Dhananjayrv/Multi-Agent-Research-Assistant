"""
Main API router for the Multi-Agent Research Assistant.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from uuid import UUID
import json

from app.core.settings import get_settings
from app.core.logging import get_logger
from app.repositories.database import get_db
from app.repositories.research import ResearchRepository

logger = get_logger(__name__)
settings = get_settings()

router = APIRouter()


# Request/Response Models
class ResearchRequest(BaseModel):
    """Research request payload."""
    question: str = Field(..., min_length=10, max_length=5000, description="Research question")
    depth: str = Field(default="standard", pattern="^(quick|standard|deep)$")
    preferred_domains: Optional[List[str]] = Field(default_factory=list)
    document_ids: Optional[List[UUID]] = Field(default_factory=list)
    model_provider: Optional[str] = None
    model_name: Optional[str] = None


class ResearchResponse(BaseModel):
    """Research submission response."""
    research_id: UUID
    status: str
    message: str


class ResearchStatus(BaseModel):
    """Research session status."""
    research_id: UUID
    question: str
    depth: str
    status: str
    progress: float
    current_step: Optional[str] = None
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None
    error: Optional[str] = None


class ResearchPlan(BaseModel):
    """Research plan with sub-questions."""
    research_id: UUID
    sub_questions: List[Dict[str, Any]]
    estimated_sources: int
    estimated_duration_seconds: int


class SourceInfo(BaseModel):
    """Source information."""
    source_id: UUID
    url: Optional[str] = None
    title: str
    source_type: str  # web, arxiv, document
    credibility_score: float
    publication_date: Optional[str] = None
    domain: Optional[str] = None


class EvidenceInfo(BaseModel):
    """Evidence information."""
    evidence_id: UUID
    source_id: UUID
    claim: str
    excerpt: str
    offset_start: int
    offset_end: int
    content_hash: str
    verification_status: str  # verified, partial, unsupported, conflicting


class ResearchReport(BaseModel):
    """Complete research report."""
    research_id: UUID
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
    research_id: UUID
    status: str
    message: str


class DocumentUploadResponse(BaseModel):
    """Document upload response."""
    document_id: UUID
    filename: str
    status: str
    message: str


class DocumentInfo(BaseModel):
    """Document information."""
    document_id: UUID
    filename: str
    file_type: str
    size_bytes: int
    status: str
    chunks_count: int
    created_at: str


# Research Endpoints
@router.post("/research", response_model=ResearchResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_research(
    request: ResearchRequest,
    session=Depends(get_db),
):
    """Submit a new research question."""
    import uuid
    from datetime import datetime

    repo = ResearchRepository(session)
    
    # Create research session in database
    session_obj = await repo.create_session(
        question=request.question,
        depth=request.depth,
        preferred_domains=request.preferred_domains,
        model_provider=request.model_provider,
        model_name=request.model_name,
    )
    await session.commit()
    
    research_id = session_obj.id
    logger.info("research_submitted", research_id=str(research_id), question=request.question[:100])

    # Queue research task for background worker
    import redis.asyncio as redis
    import json
    from app.core.settings import get_settings
    
    settings = get_settings()
    redis_client = redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )
    try:
        task_data = {
            "research_id": str(research_id),
            "question": request.question,
            "depth": request.depth,
            "preferred_domains": request.preferred_domains,
            "document_ids": [str(d) for d in request.document_ids],
            "model_provider": request.model_provider,
            "model_name": request.model_name,
        }
        await redis_client.lpush("research_tasks", json.dumps(task_data))
        logger.info("research_queued", research_id=str(research_id))
    except Exception as e:
        logger.error("failed_to_queue_research", research_id=str(research_id), error=str(e))
    finally:
        await redis_client.aclose()

    return ResearchResponse(
        research_id=research_id,
        status="queued",
        message="Research request accepted and queued for processing",
    )


@router.get("/research", response_model=List[ResearchStatus])
async def list_research_sessions(limit: int = 50, offset: int = 0, session=Depends(get_db)):
    """List research sessions with pagination."""
    repo = ResearchRepository(session)
    sessions = await repo.list_sessions(limit=limit, offset=offset)
    return [
        ResearchStatus(
            research_id=s.id,
            question=s.question,
            depth=s.depth,
            status=s.status,
            progress=s.progress,
            current_step=s.current_step,
            created_at=s.created_at.isoformat() if s.created_at else "",
            updated_at=s.updated_at.isoformat() if s.updated_at else "",
            completed_at=s.completed_at.isoformat() if s.completed_at else None,
            error=s.error,
        )
        for s in sessions
    ]


@router.get("/research/{research_id}", response_model=ResearchStatus)
async def get_research_session(research_id: UUID, session=Depends(get_db)):
    """Get research session details."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")
    return ResearchStatus(
        research_id=session_obj.id,
        question=session_obj.question,
        depth=session_obj.depth,
        status=session_obj.status,
        progress=session_obj.progress,
        current_step=session_obj.current_step,
        created_at=session_obj.created_at.isoformat() if session_obj.created_at else "",
        updated_at=session_obj.updated_at.isoformat() if session_obj.updated_at else "",
        completed_at=session_obj.completed_at.isoformat() if session_obj.completed_at else None,
        error=session_obj.error,
    )


@router.post("/research/{research_id}/cancel", response_model=CancelResponse)
async def cancel_research(research_id: UUID, session=Depends(get_db)):
    """Cancel a running research session."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    if session_obj.status in ["completed", "failed", "cancelled"]:
        raise HTTPException(status_code=400, detail=f"Cannot cancel session in {session_obj.status} state")

    await repo.update_session(research_id, status="cancelled")
    await session.commit()

    logger.info("research_cancelled", research_id=str(research_id))

    return CancelResponse(
        research_id=research_id,
        status="cancelled",
        message="Research session cancelled successfully",
    )


@router.post("/research/{research_id}/resume", response_model=ResearchResponse)
async def resume_research(research_id: UUID, session=Depends(get_db)):
    """Resume an interrupted research session."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    if session_obj.status not in ["failed", "cancelled", "paused"]:
        raise HTTPException(status_code=400, detail=f"Cannot resume session in {session_obj.status} state")

    await repo.update_session(research_id, status="queued")
    await session.commit()

    logger.info("research_resumed", research_id=str(research_id))

    return ResearchResponse(
        research_id=research_id,
        status="queued",
        message="Research session queued for resumption",
    )


@router.get("/research/{research_id}/events")
async def get_research_events(research_id: UUID, cursor: int = 0, session=Depends(get_db)):
    """Get research execution events (SSE stream)."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    # TODO: Implement SSE streaming
    return {
        "research_id": research_id,
        "cursor": cursor,
        "events": [],
        "has_more": False,
    }


@router.get("/research/{research_id}/plan", response_model=ResearchPlan)
async def get_research_plan(research_id: UUID, session=Depends(get_db)):
    """Get the research plan."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    plan = await repo.get_plan(research_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Research plan not yet created")

    return ResearchPlan(
        research_id=plan.session_id,
        sub_questions=plan.sub_questions,
        estimated_sources=plan.estimated_sources,
        estimated_duration_seconds=plan.estimated_duration_seconds,
    )


@router.get("/research/{research_id}/sources", response_model=List[SourceInfo])
async def get_research_sources(research_id: UUID, session=Depends(get_db)):
    """Get all sources collected for the research."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    sources = await repo.get_sources(research_id)
    return [
        SourceInfo(
            source_id=s.id,
            url=s.url,
            title=s.title,
            source_type=s.source_type,
            credibility_score=s.credibility_score,
            publication_date=s.publication_date.isoformat() if s.publication_date else None,
            domain=s.domain,
        )
        for s in sources
    ]


@router.get("/research/{research_id}/evidence", response_model=List[EvidenceInfo])
async def get_research_evidence(research_id: UUID, session=Depends(get_db)):
    """Get all extracted evidence."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    evidence_list = await repo.get_evidence(research_id)
    return [
        EvidenceInfo(
            evidence_id=e.id,
            source_id=e.source_id,
            claim=e.claim,
            excerpt=e.excerpt,
            offset_start=e.offset_start,
            offset_end=e.offset_end,
            content_hash=e.content_hash,
            verification_status=e.verification_status,
        )
        for e in evidence_list
    ]


@router.get("/research/{research_id}/report", response_model=ResearchReport)
async def get_research_report(research_id: UUID, session=Depends(get_db)):
    """Get the generated research report."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    report = await repo.get_report(research_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not yet generated")

    sources = await repo.get_sources(research_id)
    return ResearchReport(
        research_id=report.session_id,
        executive_summary=report.executive_summary,
        methodology=report.methodology,
        findings=report.findings,
        conflicting_findings=report.conflicting_findings,
        limitations=report.limitations,
        conclusions=report.conclusions,
        recommendations=report.recommendations,
        sources=[
            SourceInfo(
                source_id=s.id,
                url=s.url,
                title=s.title,
                source_type=s.source_type,
                credibility_score=s.credibility_score,
                publication_date=s.publication_date.isoformat() if s.publication_date else None,
                domain=s.domain,
            )
            for s in sources
        ],
        generated_at=report.generated_at.isoformat() if report.generated_at else "",
    )


@router.get("/research/{research_id}/traces")
async def get_research_traces(research_id: UUID, session=Depends(get_db)):
    """Get execution traces for debugging."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    # TODO: Implement execution traces from database
    return []


@router.get("/research/{research_id}/export")
async def export_research_report(research_id: UUID, format: str = "markdown", session=Depends(get_db)):
    """Export research report in specified format."""
    repo = ResearchRepository(session)
    session_obj = await repo.get_session(research_id)
    if not session_obj:
        raise HTTPException(status_code=404, detail="Research session not found")

    report = await repo.get_report(research_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not yet generated")

    # TODO: Implement export in different formats
    return {
        "research_id": research_id,
        "format": format,
        "content": "TODO: Implement export",
    }


# Document Endpoints
@router.post("/documents/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(file: bytes = None, session=Depends(get_db)):  # TODO: Use UploadFile
    """Upload a document for research."""
    import uuid
    from datetime import datetime

    repo = ResearchRepository(session)

    # TODO: Implement file upload handling
    document_id = uuid.uuid4()
    now = datetime.utcnow()

    document = await repo.create_document({
        "id": document_id,
        "filename": "TODO",
        "file_type": "TODO",
        "size_bytes": 0,
        "status": "processing",
        "chunks_count": 0,
        "created_at": now,
    })
    await session.commit()

    return DocumentUploadResponse(
        document_id=document.id,
        filename=document.filename,
        status=document.status,
        message="Document uploaded and queued for processing",
    )


@router.get("/documents", response_model=List[DocumentInfo])
async def list_documents(limit: int = 50, offset: int = 0, session=Depends(get_db)):
    """List uploaded documents."""
    repo = ResearchRepository(session)
    documents = await repo.list_documents(limit=limit, offset=offset)
    return [
        DocumentInfo(
            document_id=d.id,
            filename=d.filename,
            file_type=d.file_type,
            size_bytes=d.size_bytes,
            status=d.status,
            chunks_count=d.chunks_count,
            created_at=d.created_at.isoformat() if d.created_at else "",
        )
        for d in documents
    ]


@router.delete("/documents/{document_id}")
async def delete_document(document_id: UUID, session=Depends(get_db)):
    """Delete a document."""
    repo = ResearchRepository(session)
    deleted = await repo.delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    await session.commit()
    return {"message": "Document deleted successfully"}


# Health Endpoints
@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@router.get("/ready")
async def readiness_check():
    """Readiness check."""
    return {"status": "ready"}