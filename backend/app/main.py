"""
Multi-Agent Research Assistant - Main FastAPI Application.

This is the entry point for the MARA backend API.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.core.logging import setup_logging, get_logger
from app.core.settings import get_settings

# Initialize logging
setup_logging()
logger = get_logger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager for startup and shutdown."""
    logger.info("application_starting", version=settings.APP_VERSION, environment=settings.ENVIRONMENT)

    # Startup
    try:
        # Initialize database connections
        # await init_database()

        # Initialize vector store
        # await init_vector_store()

        # Initialize Redis
        # await init_redis()

        # Initialize LLM clients
        # await init_llm_clients()

        logger.info("application_started")
    except Exception as e:
        logger.error("application_startup_failed", error=str(e))
        raise

    yield

    # Shutdown
    logger.info("application_shutting_down")
    try:
        # Close database connections
        # await close_database()

        # Close vector store
        # await close_vector_store()

        # Close Redis
        # await close_redis()

        logger.info("application_shutdown_complete")
    except Exception as e:
        logger.error("application_shutdown_error", error=str(e))


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Multi-Agent Research Assistant API",
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
        openapi_url="/openapi.json" if settings.is_development else None,
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request ID middleware
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        import uuid
        from contextvars import ContextVar

        request_id_var: ContextVar[str] = ContextVar("request_id", default="")
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request_id_var.set(request_id)

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(
            "unhandled_exception",
            path=request.url.path,
            method=request.method,
            error=str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "detail": "An unexpected error occurred",
            },
        )

    # Health check endpoints (no auth required)
    @app.get("/health")
    async def health_check():
        """Basic health check endpoint."""
        return {"status": "healthy", "version": settings.APP_VERSION}

    @app.get("/ready")
    async def readiness_check():
        """Readiness check - verifies all dependencies are available."""
        # TODO: Check database, vector store, Redis connectivity
        return {"status": "ready", "version": settings.APP_VERSION}

    # Include API routes
    app.include_router(api_router, prefix=settings.API_PREFIX)

    return app


# Create the application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        workers=settings.API_WORKERS,
        reload=settings.is_development,
        log_level=settings.LOG_LEVEL.lower(),
    )