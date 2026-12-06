"""
Research repository for database operations.

Provides data access layer for research sessions and related entities.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.research import (
    ResearchSession,
    ResearchPlan,
    ResearchTask,
    Source,
    Evidence,
    Report,
    ExecutionEvent,
    Document,
    DocumentChunk,
)
from app.schemas.research import ResearchStatus, SourceType, VerificationStatus


class ResearchRepository:
    """Repository for research session operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_session(
        self,
        question: str,
        depth: str,
        preferred_domains: List[str],
        model_provider: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> ResearchSession:
        """Create a new research session."""
        from app.models.research import ResearchDepth
        # Convert string to enum value (lowercase string)
        depth_value = depth.lower()
        session = ResearchSession(
            question=question,
            depth=depth_value,
            preferred_domains=preferred_domains,
            model_provider=model_provider,
            model_name=model_name,
        )
        self.session.add(session)
        await self.session.flush()
        return session

    async def get_session(self, session_id: UUID) -> Optional[ResearchSession]:
        """Get a research session by ID."""
        stmt = select(ResearchSession).where(ResearchSession.id == session_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_session_with_details(self, session_id: UUID) -> Optional[ResearchSession]:
        """Get a research session with all related data."""
        stmt = (
            select(ResearchSession)
            .where(ResearchSession.id == session_id)
            .options(
                selectinload(ResearchSession.plan),
                selectinload(ResearchSession.tasks).selectinload(ResearchTask.sources),
                selectinload(ResearchSession.sources).selectinload(Source.evidence),
                selectinload(ResearchSession.evidence),
                selectinload(ResearchSession.report),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_session(
        self,
        session_id: UUID,
        **kwargs,
    ) -> Optional[ResearchSession]:
        """Update a research session."""
        session = await self.get_session(session_id)
        if not session:
            return None

        for key, value in kwargs.items():
            if hasattr(session, key):
                setattr(session, key, value)

        session.updated_at = datetime.utcnow()
        await self.session.flush()
        return session

    async def list_sessions(
        self,
        limit: int = 50,
        offset: int = 0,
        status: Optional[str] = None,
    ) -> List[ResearchSession]:
        """List research sessions with pagination."""
        stmt = select(ResearchSession).order_by(desc(ResearchSession.created_at))
        if status:
            stmt = stmt.where(ResearchSession.status == status)
        stmt = stmt.limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_sessions(self, status: Optional[str] = None) -> int:
        """Count total research sessions."""
        stmt = select(func.count(ResearchSession.id))
        if status:
            stmt = stmt.where(ResearchSession.status == status)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def create_plan(self, plan_data: Dict[str, Any]) -> ResearchPlan:
        """Create a research plan."""
        plan = ResearchPlan(**plan_data)
        self.session.add(plan)
        await self.session.flush()
        return plan

    async def get_plan(self, session_id: UUID) -> Optional[ResearchPlan]:
        """Get research plan for a session."""
        stmt = select(ResearchPlan).where(ResearchPlan.session_id == session_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_task(self, task_data: Dict[str, Any]) -> ResearchTask:
        """Create a research task."""
        task = ResearchTask(**task_data)
        self.session.add(task)
        await self.session.flush()
        return task

    async def get_tasks(self, session_id: UUID) -> List[ResearchTask]:
        """Get all tasks for a session."""
        stmt = (
            select(ResearchTask)
            .where(ResearchTask.session_id == session_id)
            .order_by(ResearchTask.priority.desc(), ResearchTask.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_task(
        self,
        task_id: UUID,
        **kwargs,
    ) -> Optional[ResearchTask]:
        """Update a research task."""
        stmt = select(ResearchTask).where(ResearchTask.id == task_id)
        result = await self.session.execute(stmt)
        task = result.scalar_one_or_none()
        if not task:
            return None

        for key, value in kwargs.items():
            if hasattr(task, key):
                setattr(task, key, value)

        task.updated_at = datetime.utcnow()
        await self.session.flush()
        return task

    async def create_source(self, source_data: Dict[str, Any]) -> Source:
        """Create a source."""
        source = Source(**source_data)
        self.session.add(source)
        await self.session.flush()
        return source

    async def get_sources(self, session_id: UUID) -> List[Source]:
        """Get all sources for a session."""
        stmt = (
            select(Source)
            .where(Source.session_id == session_id)
            .order_by(desc(Source.credibility_score))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_evidence(self, evidence_data: Dict[str, Any]) -> Evidence:
        """Create evidence."""
        evidence = Evidence(**evidence_data)
        self.session.add(evidence)
        await self.session.flush()
        return evidence

    async def get_evidence(self, session_id: UUID) -> List[Evidence]:
        """Get all evidence for a session."""
        stmt = (
            select(Evidence)
            .where(Evidence.session_id == session_id)
            .options(selectinload(Evidence.source))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_report(self, report_data: Dict[str, Any]) -> Report:
        """Create a report."""
        report = Report(**report_data)
        self.session.add(report)
        await self.session.flush()
        return report

    async def get_report(self, session_id: UUID) -> Optional[Report]:
        """Get report for a session."""
        stmt = select(Report).where(Report.session_id == session_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def add_event(self, event_data: Dict[str, Any]) -> ExecutionEvent:
        """Add an execution event."""
        event = ExecutionEvent(**event_data)
        self.session.add(event)
        await self.session.flush()
        return event

    async def get_events(
        self,
        session_id: UUID,
        cursor: int = 0,
        limit: int = 100,
    ) -> List[ExecutionEvent]:
        """Get execution events for a session."""
        stmt = (
            select(ExecutionEvent)
            .where(ExecutionEvent.session_id == session_id)
            .where(ExecutionEvent.id > cursor)
            .order_by(ExecutionEvent.created_at)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_document(self, document_data: Dict[str, Any]) -> Document:
        """Create a document record."""
        document = Document(**document_data)
        self.session.add(document)
        await self.session.flush()
        return document

    async def get_document(self, document_id: UUID) -> Optional[Document]:
        """Get a document by ID."""
        stmt = select(Document).where(Document.id == document_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_documents(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Document]:
        """List documents."""
        stmt = (
            select(Document)
            .order_by(desc(Document.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def delete_document(self, document_id: UUID) -> bool:
        """Delete a document."""
        document = await self.get_document(document_id)
        if not document:
            return False
        await self.session.delete(document)
        await self.session.flush()
        return True

    async def create_document_chunk(self, chunk_data: Dict[str, Any]) -> DocumentChunk:
        """Create a document chunk."""
        chunk = DocumentChunk(**chunk_data)
        self.session.add(chunk)
        await self.session.flush()
        return chunk

    async def get_document_chunks(self, document_id: UUID) -> List[DocumentChunk]:
        """Get all chunks for a document."""
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())