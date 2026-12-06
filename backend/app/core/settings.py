"""
Application settings using Pydantic Settings.

All configuration is driven by environment variables with sensible defaults.
"""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "Multi-Agent Research Assistant"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = Field(default="development", description="development|staging|production")
    DEBUG: bool = Field(default=True, description="Enable debug mode")

    # API
    API_PREFIX: str = "/api/v1"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 1

    # Security
    SECRET_KEY: str = Field(
        default="dev-secret-key-change-in-production-min-32-chars",
        description="Secret key for JWT signing",
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    API_KEYS: List[str] = Field(
        default_factory=list,
        description="Comma-separated list of valid API keys",
    )

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 60
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # CORS
    CORS_ORIGINS: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:8000",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8000",
        ],
    )

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://mara:mara@localhost:5432/mara",
        description="PostgreSQL async connection string",
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30

    # Vector Store (Qdrant)
    QDRANT_URL: str = Field(
        default="http://localhost:6333",
        description="Qdrant vector store URL",
    )
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION_NAME: str = "documents"

    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string",
    )

    # LLM Providers
    DEFAULT_LLM_PROVIDER: str = Field(
        default="openai",
        description="openai|groq|ollama|anthropic",
    )

    # OpenAI
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_REASONING_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # Groq
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    GROQ_REASONING_MODEL: str = "llama-3.1-70b-versatile"

    # Anthropic
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"

    # Ollama (Local)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    # Search Providers
    TAVILY_API_KEY: Optional[str] = None
    DUCKDUCKGO_MAX_RESULTS: int = 10
    ARXIV_MAX_RESULTS: int = 10

    # Document Processing
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_FILE_TYPES: List[str] = Field(
        default_factory=lambda: [
            "pdf", "docx", "txt", "md", "csv", "xlsx",
        ]
    )
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200

    # Embedding
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    EMBEDDING_BATCH_SIZE: int = 32

    # Research Configuration
    RESEARCH_DEPTH_PRESETS: dict = Field(
        default_factory=lambda: {
            "quick": {
                "max_subquestions": 3,
                "sources_per_subquestion": 3,
                "max_revisions": 1,
                "max_steps": 5,
            },
            "standard": {
                "max_subquestions": 5,
                "sources_per_subquestion": 5,
                "max_revisions": 2,
                "max_steps": 10,
            },
            "deep": {
                "max_subquestions": 8,
                "sources_per_subquestion": 8,
                "max_revisions": 3,
                "max_steps": 20,
            },
        }
    )
    MIN_TRUST_SCORE: float = 3.0
    REASONING_TIMEOUT_SECONDS: int = 60
    OLLAMA_TIMEOUT_SECONDS: int = 90
    MAX_CONCURRENT_RESEARCHERS: int = 4

    # Timeouts
    HTTP_TIMEOUT_SECONDS: int = 30
    LLM_TIMEOUT_SECONDS: int = 60
    SEARCH_TIMEOUT_SECONDS: int = 30

    # File Upload
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 50

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # Observability
    OTEL_ENABLED: bool = False
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    OTEL_SERVICE_NAME: str = "mara-backend"
    LANGFUSE_PUBLIC_KEY: Optional[str] = None
    LANGFUSE_SECRET_KEY: Optional[str] = None
    LANGFUSE_HOST: str = "https://cloud.langfuse.com"

    # Monitoring
    PROMETHEUS_ENABLED: bool = True
    METRICS_PORT: int = 9090

    # Storage
    UPLOADS_DIR: str = "./uploads"
    EXPORTS_DIR: str = "./exports"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT.lower() == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()