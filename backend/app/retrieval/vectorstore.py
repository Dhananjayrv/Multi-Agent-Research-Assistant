"""
Vector store abstraction for document embeddings.

Supports Qdrant as primary backend with local fallback.
"""

from typing import List, Dict, Any, Optional
from uuid import UUID
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    SearchParams,
)

from app.core.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class VectorStore:
    """Vector store abstraction for document embeddings."""

    def __init__(self, client: Optional[QdrantClient] = None):
        self.client = client or QdrantClient(url=settings.QDRANT_URL)
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.vector_size = settings.EMBEDDING_DIMENSION

    async def initialize(self) -> None:
        """Initialize collection if not exists."""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]

            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info("qdrant_collection_created", collection=self.collection_name)
        except Exception as e:
            logger.error("qdrant_init_failed", error=str(e))
            raise

    async def upsert_points(
        self,
        points: List[Dict[str, Any]],
    ) -> List[str]:
        """Upsert points into collection."""
        point_structs = []
        ids = []

        for point in points:
            point_id = str(point.get("id", uuid.uuid4()))
            ids.append(point_id)

            point_structs.append(PointStruct(
                id=point_id,
                vector=point["vector"],
                payload=point.get("payload", {}),
            ))

        try:
            self.client.upsert(
                collection_name=self.collection_name,
                points=point_structs,
            )
            logger.info("points_upserted", count=len(points))
            return ids
        except Exception as e:
            logger.error("points_upsert_failed", error=str(e))
            raise

    async def search(
        self,
        query_vector: List[float],
        limit: int = 10,
        score_threshold: float = 0.0,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Search for similar vectors."""
        try:
            query_filter = None
            if filter_dict:
                conditions = []
                for key, value in filter_dict.items():
                    conditions.append(
                        FieldCondition(key=key, match=MatchValue(value=value))
                    )
                if conditions:
                    query_filter = Filter(must=conditions)

            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=query_filter,
                search_params=SearchParams(hnsw_ef=128),
            )

            results_list = []
            for hit in results:
                results_list.append({
                    "id": hit.id,
                    "score": hit.score,
                    "payload": hit.payload,
                })

            logger.info("vector_search_completed", results_count=len(results_list))
            return results_list

        except Exception as e:
            logger.error("vector_search_failed", error=str(e))
            return []

    async def delete_points(self, ids: List[str]) -> bool:
        """Delete points by IDs."""
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=ids,
            )
            logger.info("points_deleted", count=len(ids))
            return True
        except Exception as e:
            logger.error("points_delete_failed", error=str(e))
            return False

    async def get_collection_info(self) -> Dict[str, Any]:
        """Get collection information."""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": info.config.name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count,
                "status": info.status,
            }
        except Exception as e:
            logger.error("collection_info_failed", error=str(e))
            return {}


# Global instance
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """Get or create vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store