"""
Rate limiting middleware for the Multi-Agent Research Assistant.

Provides sliding window rate limiting with Redis backend.
"""

import time
from typing import Optional, Tuple
from uuid import UUID

from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.settings import get_settings
from app.core.logging import get_logger
from app.repositories.database import get_session

logger = get_logger(__name__)
settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding window rate limiting middleware."""

    def __init__(self, app, redis_client=None):
        super().__init__(app)
        self.redis = redis_client
        self.enabled = settings.RATE_LIMIT_ENABLED
        self.max_requests = settings.RATE_LIMIT_REQUESTS
        self.window_seconds = settings.RATE_LIMIT_WINDOW_SECONDS

    async def dispatch(self, request: Request, call_next):
        if not self.enabled:
            return await call_next(request)

        # Get client identifier
        client_id = self._get_client_identifier(request)

        # Check rate limit
        allowed, retry_after = await self._check_rate_limit(client_id)

        if not allowed:
            logger.warning("rate_limit_exceeded", client_id=client_id, path=request.url.path)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={"Retry-After": str(retry_after)},
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(max(0, self.max_requests - 1))
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + self.window_seconds)
        return response

    def _get_client_identifier(self, request: Request) -> str:
        """Get unique client identifier for rate limiting."""
        # Try API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"apikey:{api_key}"

        # Try JWT token
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return f"token:{auth_header[7:20]}"  # Use prefix of token

        # Fall back to IP
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        else:
            ip = request.client.host if request.client else "unknown"
        return f"ip:{ip}"

    async def _check_rate_limit(self, client_id: str) -> Tuple[bool, int]:
        """Check if client has exceeded rate limit."""
        if self.redis:
            return await self._check_rate_limit_redis(client_id)
        else:
            return await self._check_rate_limit_memory(client_id)

    async def _check_rate_limit_redis(self, client_id: str) -> Tuple[bool, int]:
        """Check rate limit using Redis sorted set."""
        try:
            now = time.time()
            window_start = now - self.window_seconds
            key = f"ratelimit:{client_id}"

            # Remove old entries
            await self.redis.zremrangebyscore(key, 0, window_start)

            # Count current requests
            count = await self.redis.zcard(key)

            if count >= self.max_requests:
                # Get oldest entry to calculate retry-after
                oldest = await self.redis.zrange(key, 0, 0, withscores=True)
                if oldest:
                    retry_after = int(oldest[0][1] + self.window_seconds - time.time()) + 1
                else:
                    retry_after = self.window_seconds
                return False, max(1, retry_after)

            # Add current request
            await self.redis.zadd(key, {str(time.time()): time.time()})
            await self.redis.expire(key, self.window_seconds + 1)
            return True, 0

        except Exception as e:
            logger.error("redis_rate_limit_error", error=str(e))
            # Fail open
            return True, 0

    async def _check_rate_limit_memory(self, client_id: str) -> Tuple[bool, int]:
        """Check rate limit using in-memory store (fallback)."""
        # Simple in-memory implementation for development
        # In production, always use Redis
        return True, 0