"""
Research service for orchestrating research workflows.

Coordinates the LangGraph orchestration, manages background tasks,
and handles research session lifecycle.
"""

import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.settings import get_settings
from app.repositories.database import get_session
from app.repositories.research import ResearchRepository
from app.orchestration.graph import build_graph
from app.orchestration.state import ResearchState, initial_state

logger = get_logger(__name__)
settings = get_settings()


class ResearchService:
    """Service for managing research sessions and orchestration."""

    def __init__(self):
        self._active_tasks: Dict[UUID, Any] = {}

    async def create_research(
        self,
        question: str,
        depth: str,
        preferred_domains: list,
        document_ids: list,
        model_provider: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> UUID:
        """Create a new research session and trigger background processing."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            research_session = await repo.create_session(
                question=question,
                depth=depth,
                preferred_domains=preferred_domains,
                model_provider=model_provider,
                model_name=model_name,
            )
            await session.commit()
            research_id = research_session.id

        logger.info("research_created", research_id=str(research_id))

        # TODO: Trigger background research task
        # await self._trigger_research_task(research_id)

        return research_id

    async def get_research(self, research_id: UUID) -> Optional[Dict[str, Any]]:
        """Get research session details."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            research = await repo.get_session_with_details(research_id)
            if not research:
                return None

            return {
                "research_id": str(research.id),
                "question": research.question,
                "depth": research.depth,
                "status": research.status,
                "progress": research.progress,
                "current_step": research.current_step,
                "created_at": research.created_at.isoformat(),
                "updated_at": research.updated_at.isoformat(),
                "completed_at": research.completed_at.isoformat() if research.completed_at else None,
                "error": research.error,
            }

    async def cancel_research(self, research_id: UUID) -> bool:
        """Cancel a running research session."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            research = await repo.get_session(research_id)
            if not research:
                return False

            if research.status in ["completed", "failed", "cancelled"]:
                return False

            research.status = "cancelled"
            research.updated_at = datetime.utcnow()
            await session.commit()

            logger.info("research_cancelled", research_id=str(research_id))
            return True

    async def list_research(self, limit: int = 50, offset: int = 0) -> list:
        """List research sessions."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            sessions = await repo.list_sessions(limit=limit, offset=offset)
            return [
                {
                    "research_id": str(s.id),
                    "question": s.question,
                    "depth": s.depth,
                    "status": s.status,
                    "progress": s.progress,
                    "created_at": s.created_at.isoformat(),
                    "updated_at": s.updated_at.isoformat(),
                }
                for s in sessions
            ]

    async def cancel_research(self, research_id: UUID) -> bool:
        """Cancel a running research session."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            research = await repo.get_session(research_id)
            if not research:
                return False

            if research.status in ["completed", "failed", "cancelled"]:
                return False

            research.status = "cancelled"
            research.updated_at = datetime.utcnow()
            await session.commit()

            logger.info("research_cancelled", research_id=str(research_id))
            return True

    async def resume_research(self, research_id: UUID) -> bool:
        """Resume an interrupted research session."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            research = await repo.get_session(research_id)
            if not research:
                return False

            if research.status not in ["failed", "cancelled", "paused"]:
                return False

            research.status = "queued"
            research.updated_at = datetime.utcnow()
            await session.commit()

            logger.info("research_resumed", research_id=str(research_id))
            return True

    async def get_research_status(self, research_id: UUID) -> Optional[Dict[str, Any]]:
        """Get detailed research status."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            research = await repo.get_session_with_details(research_id)
            if not research:
                return None

            return {
                "research_id": str(research.id),
                "question": research.question,
                "depth": research.depth,
                "status": research.status,
                "progress": research.progress,
                "current_step": research.current_step,
                "created_at": research.created_at.isoformat(),
                "updated_at": research.updated_at.isoformat(),
                "completed_at": research.completed_at.isoformat() if research.completed_at else None,
                "error": research.error,
            }