"""
OpenTelemetry tracing setup for the Multi-Agent Research Assistant.

Provides distributed tracing for research workflows.
"""

from typing import Optional, Dict, Any
from contextlib import contextmanager
from functools import wraps

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.trace import SpanKind, Status, StatusCode

from app.core.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Global tracer provider
_tracer_provider: Optional[trace.TracerProvider] = None


def init_tracing() -> trace.TracerProvider:
    """Initialize OpenTelemetry tracing."""
    global _tracer_provider

    if _tracer_provider is not None:
        return _tracer_provider

    if not settings.OTEL_ENABLED:
        logger.info("tracing_disabled")
        return None

    # Create resource
    resource = Resource.create({
        SERVICE_NAME: settings.OTEL_SERVICE_NAME,
        "service.version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    })

    # Create tracer provider
    provider = TracerProvider(resource=resource)

    # Add OTLP exporter
    if settings.OTEL_EXPORTER_OTLP_ENDPOINT:
        otlp_exporter = OTLPSpanExporter(
            endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT,
            insecure=True,
        )
        provider.add_span_processor(BatchSpanProcessor(otlp_exporter))

    # Set as global tracer provider
    trace.set_tracer_provider(provider)
    _tracer_provider = provider

    # Auto-instrument libraries
    FastAPIInstrumentor.instrument()
    HTTPXClientInstrumentor.instrument()
    RedisInstrumentor.instrument()
    SQLAlchemyInstrumentor.instrument()

    logger.info("tracing_initialized", service=settings.OTEL_SERVICE_NAME)
    return provider


def get_tracer(name: str) -> trace.Tracer:
    """Get a tracer instance."""
    return trace.get_tracer(name)


@contextmanager
def trace_span(
    name: str,
    kind: SpanKind = SpanKind.INTERNAL,
    attributes: Optional[Dict[str, Any]] = None,
):
    """Context manager for creating spans."""
    tracer = get_tracer(__name__)
    with tracer.start_as_current_span(name, kind=kind, attributes=attributes) as span:
        try:
            yield span
            span.set_status(Status(StatusCode.OK))
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise


def trace_function(
    name: Optional[str] = None,
    kind: SpanKind = SpanKind.INTERNAL,
    attributes: Optional[Dict[str, Any]] = None,
):
    """Decorator for tracing functions."""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            span_name = name or f"{func.__module__}.{func.__name__}"
            with trace_span(span_name, kind, attributes) as span:
                return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            span_name = name or f"{func.__module__}.{func.__name__}"
            with trace_span(span_name, kind, attributes) as span:
                return func(*args, **kwargs)

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator


class ResearchTracer:
    """Helper for tracing research workflows."""

    def __init__(self, tracer_name: str = "mara.research"):
        self.tracer = get_tracer(tracer_name)

    @contextmanager
    def research_session(self, research_id: str, question: str):
        """Trace a complete research session."""
        with self.tracer.start_as_current_span(
            "research_session",
            kind=SpanKind.INTERNAL,
            attributes={
                "research_id": research_id,
                "question": question[:200],
            },
        ) as span:
            yield span

    @contextmanager
    def agent_execution(self, agent_name: str, task_id: str):
        """Trace an agent execution."""
        with self.tracer.start_as_current_span(
            f"agent.{agent_name}",
            kind=SpanKind.INTERNAL,
            attributes={
                "agent.name": agent_name,
                "task.id": task_id,
            },
        ) as span:
            yield span

    @contextmanager
    def tool_call(self, tool_name: str, tool_input: Dict[str, Any]):
        """Trace a tool call."""
        with self.tracer.start_as_current_span(
            f"tool.{tool_name}",
            kind=SpanKind.CLIENT,
            attributes={
                "tool.name": tool_name,
                "tool.input": str(tool_input)[:500],
            },
        ) as span:
            yield span

    @contextmanager
    def llm_call(
        self,
        model_provider: str,
        model_name: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ):
        """Trace an LLM call."""
        with self.tracer.start_as_current_span(
            "llm.call",
            kind=SpanKind.CLIENT,
            attributes={
                "llm.provider": model_provider,
                "llm.model": model_name,
                "llm.prompt_tokens": prompt_tokens,
                "llm.completion_tokens": completion_tokens,
                "llm.total_tokens": prompt_tokens + completion_tokens,
            },
        ) as span:
            yield span

    def record_research_metrics(
        self,
        research_id: str,
        sources_count: int,
        evidence_count: int,
        latency_seconds: float,
        tokens_used: int,
        cost_usd: float,
    ):
        """Record research completion metrics."""
        # In production, send to metrics backend
        logger.info(
            "research_metrics",
            research_id=research_id,
            sources_count=sources_count,
            evidence_count=evidence_count,
            latency_seconds=latency_seconds,
            tokens_used=tokens_used,
            cost_usd=cost_usd,
        )


# Global tracer instance
_research_tracer: Optional[ResearchTracer] = None


def get_research_tracer() -> ResearchTracer:
    """Get global research tracer."""
    global _research_tracer
    if _research_tracer is None:
        _research_tracer = ResearchTracer()
    return _research_tracer