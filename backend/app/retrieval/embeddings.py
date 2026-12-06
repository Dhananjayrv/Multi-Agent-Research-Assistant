"""
Embedding model utilities.
"""

from functools import lru_cache
from typing import List

from langchain_community.embeddings import HuggingFaceEmbeddings

from app.core.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


@lru_cache
def get_embedding_model() -> HuggingFaceEmbeddings:
    """Get cached embedding model."""
    logger.info("loading_embedding_model", model=settings.EMBEDDING_MODEL)

    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"batch_size": settings.EMBEDDING_BATCH_SIZE},
    )


async def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a list of texts."""
    model = get_embedding_model()
    return model.embed_documents(texts)


async def embed_query(text: str) -> List[float]:
    """Embed a single query."""
    model = get_embedding_model()
    return model.embed_query(text)