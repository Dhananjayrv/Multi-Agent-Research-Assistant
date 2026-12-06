"""
Retrieval service for RAG (Retrieval-Augmented Generation).

Handles document search, retrieval, and context assembly.
"""

import uuid
from typing import List, Dict, Any, Optional
from uuid import UUID

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue, SearchParams

from app.core.settings import get_settings
from app.core.logging import get_logger
from app.retrieval.embeddings import get_embedding_model
from app.retrieval.vectorstore import get_vector_store

logger = get_logger(__name__)
settings = get_settings()


class RetrievalService:
    """RAG retrieval service for document search."""

    def __init__(self):
        self.vector_store = get_vector_store()
        self.embedding_model = get_embedding_model()

    async def search(
        self,
        query: str,
        limit: int = 10,
        score_threshold: float = 0.0,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant document chunks.

        Args:
            query: Search query text
            limit: Maximum number of results
            score_threshold: Minimum similarity score
            filter_dict: Optional filter conditions

        Returns:
            List of relevant document chunks with scores
        """
        logger.info("retrieval_search_started", query=query[:100], limit=limit)

        try:
            # Generate query embedding
            query_vector = await self._embed_query(query)

            # Build filter if provided
            query_filter = None
            if filter_dict:
                conditions = []
                for key, value in filter_dict.items():
                    conditions.append(
                        FieldCondition(key=key, match=MatchValue(value=value))
                    )
                if conditions:
                    query_filter = Filter(must=conditions)

            # Search vector store
            results = await self.vector_store.search(
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                filter_dict=filter_dict,
            )

            # Format results
            results_list = []
            for hit in results:
                results_list.append({
                    "chunk_id": hit["id"],
                    "score": hit["score"],
                    "text": hit["payload"].get("text", ""),
                    "document_id": hit["payload"].get("document_id"),
                    "chunk_index": hit["payload"].get("chunk_index"),
                    "page_number": hit["payload"].get("page_number"),
                    "section_title": hit["payload"].get("section_title"),
                    "metadata": hit["payload"].get("metadata", {}),
                })

            logger.info("retrieval_search_completed", results_count=len(results_list))
            return results_list

        except Exception as e:
            logger.error("retrieval_search_failed", error=str(e))
            return []

    async def _embed_query(self, query: str) -> List[float]:
        """Generate embedding for a query."""
        model = get_embedding_model()
        return model.embed_query(query)

    async def get_document_chunks(
        self,
        document_id: UUID,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Retrieve all chunks for a document."""
        try:
            filter_dict = {"document_id": str(document_id)}
            results = await self.vector_store.search(
                query_vector=[0.0] * settings.EMBEDDING_DIMENSION,  # Dummy vector
                limit=limit,
                filter_dict=filter_dict,
            )

            return [
                {
                    "chunk_id": hit["id"],
                    "text": hit["payload"].get("text", ""),
                    "chunk_index": hit["payload"].get("chunk_index"),
                    "page_number": hit["payload"].get("page_number"),
                    "section_title": hit["payload"].get("section_title"),
                    "metadata": hit["payload"].get("metadata", {}),
                }
                for hit in results
            ]
        except Exception as e:
            logger.error("get_document_chunks_failed", error=str(e))
            return []

    async def delete_document_chunks(self, document_id: UUID) -> bool:
        """Delete all chunks for a document."""
        try:
            # Get all chunk IDs for the document
            filter_dict = {"document_id": str(document_id)}
            results = await self.vector_store.search(
                query_vector=[0.0] * settings.EMBEDDING_DIMENSION,
                limit=10000,
                filter_dict=filter_dict,
            )

            chunk_ids = [hit["id"] for hit in results]
            if chunk_ids:
                await self.vector_store.delete_points(chunk_ids)

            logger.info("document_chunks_deleted", document_id=str(document_id), count=len(chunk_ids))
            return True
        except Exception as e:
            logger.error("document_deletion_failed", document_id=str(document_id), error=str(e))
            return False


# Global instance
_retrieval_service = None


def get_retrieval_service() -> RetrievalService:
    """Get or create retrieval service instance."""
    global _retrieval_service
    if _retrieval_service is None:
        _retrieval_service = RetrievalService()
    return _retrieval_service