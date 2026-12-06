"""
LLM model factories for the Multi-Agent Research Assistant.

Provides factory functions for different model providers.
"""

from typing import Optional, Literal
from functools import lru_cache

from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama
from langchain_core.language_models.chat_models import BaseChatModel

from app.core.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


@lru_cache
def get_reasoning_llm(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.1,
    max_tokens: int = 4096,
    timeout: int = 60,
) -> BaseChatModel:
    """
    Get a reasoning LLM (for planning, critique, writing).

    Supports: OpenAI, Groq, Ollama, Anthropic
    """
    provider = provider or settings.DEFAULT_LLM_PROVIDER
    model = model or _get_default_reasoning_model(provider)

    logger.info("creating_reasoning_llm", provider=provider, model=model)

    if provider == "openai":
        return ChatOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=3,
        )

    elif provider == "groq":
        return ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=3,
        )

    elif provider == "anthropic":
        try:
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                api_key=settings.ANTHROPIC_API_KEY,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
                max_retries=3,
            )
        except ImportError:
            logger.warning("anthropic_not_installed_falling_back_to_openai")
            return ChatOpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
                model=settings.OPENAI_REASONING_MODEL,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
            )

    elif provider == "ollama":
        return ChatOllama(
            base_url=settings.OLLAMA_BASE_URL,
            model=model,
            temperature=temperature,
            num_predict=max_tokens,
            timeout=timeout,
        )

    else:
        logger.warning("unknown_provider_falling_back_to_openai", provider=provider)
        return ChatOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
            model=settings.OPENAI_REASONING_MODEL,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )


@lru_cache
def get_local_llm(
    model: str = "llama3.1:8b",
    temperature: float = 0.1,
    max_tokens: int = 2048,
    timeout: int = 90,
) -> BaseChatModel:
    """
    Get a local Ollama LLM for researcher summarization.

    Uses local Ollama instance for cost-effective summarization.
    """
    logger.info("creating_local_llm", model=model)

    return ChatOllama(
        base_url=settings.OLLAMA_BASE_URL,
        model=model,
        temperature=temperature,
        num_predict=max_tokens,
        timeout=timeout,
    )


def _get_default_reasoning_model(provider: str) -> str:
    """Get default reasoning model for provider."""
    defaults = {
        "openai": settings.OPENAI_REASONING_MODEL,
        "groq": settings.GROQ_REASONING_MODEL,
        "anthropic": settings.ANTHROPIC_MODEL,
        "ollama": settings.OLLAMA_MODEL,
    }
    return defaults.get(provider, settings.OPENAI_REASONING_MODEL)


async def get_embedding_model() -> BaseChatModel:
    """Get embedding model for document processing."""
    # Using sentence-transformers via langchain-community
    from langchain_community.embeddings import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"batch_size": settings.EMBEDDING_BATCH_SIZE},
    )