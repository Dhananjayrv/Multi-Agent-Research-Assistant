"""
Background worker for processing research tasks.

Listens to Redis queue and executes research workflows.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Optional

import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.settings import get_settings
from app.repositories.database import get_session
from app.repositories.research import ResearchRepository
from app.services.research import ResearchService
from app.orchestration.graph import build_graph
from app.orchestration.state import ResearchState, initial_state

logger = get_logger(__name__)
settings = get_settings()


class ResearchWorker:
    """Background worker for processing research tasks."""

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.queue_name = "research_tasks"
        self.running = False

    async def start(self):
        """Start the worker."""
        self.running = True
        logger.info("research_worker_started")
        await self.process_queue()

    async def stop(self):
        """Stop the worker."""
        self.running = False
        logger.info("research_worker_stopped")

    async def process_queue(self):
        """Process research tasks from the queue."""
        while self.running:
            try:
                # Pop task from queue
                task_data = await self.redis.blpop(self.queue_name, timeout=5)
                if not task_data:
                    continue

                _, task_json = task_data
                task = json.loads(task_json)
                research_id = uuid.UUID(task["research_id"])

                logger.info("processing_research_task", research_id=str(research_id))
                await self.process_research(research_id, task)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("worker_error", error=str(e))
                await asyncio.sleep(5)  # Back off on error

    async def process_research(self, research_id: uuid.UUID, task: dict):
        """Process a single research task."""
        async with get_session() as session:
            repo = ResearchRepository(session)
            
            # Get research session
            research = await repo.get_session(research_id)
            if not research:
                logger.error("research_not_found", research_id=str(research_id))
                return

            # Update status to planning
            await repo.update_session(research_id, status="planning")
            await session.commit()

            try:
                # Initialize research state
                state = initial_state(
                    research_id=str(research_id),
                    question=research.question,
                    depth=research.depth,
                    preferred_domains=research.preferred_domains,
                    document_ids=task.get("document_ids", []),
                    model_provider=research.model_provider,
                    model_name=research.model_name,
                )

                # Build and run graph
                graph = build_graph()
                
                # Execute the graph
                async for event in graph.astream(state):
                    # Process events and update state
                    pass

                # Final state will have the report
                # Update database with results
                await repo.update_session(research_id, status="completed", progress=1.0)
                await session.commit()

                logger.info("research_completed", research_id=str(research_id))

            except Exception as e:
                logger.error("research_failed", research_id=str(research_id), error=str(e))
                await repo.update_session(research_id, status="failed", error=str(e))
                await session.commit()


async def main():
    """Main entry point for the worker."""
    settings = get_settings()
    
    redis_client = redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )

    worker = ResearchWorker(redis_client)
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        await worker.stop()
    finally:
        await redis_client.close()


if __name__ == "__main__":
    asyncio.run(main())