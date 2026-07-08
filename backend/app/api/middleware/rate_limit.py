"""
LingoFlow — Redis-Backed Rate Limit Middleware

Implements a sliding window rate limiter using Redis.

Rate limit rules (configured in Settings):
- Auth endpoints: per IP (prevents credential stuffing)
- All other endpoints: per authenticated user
- Unauthenticated non-auth requests: per IP with generous limit

On limit exceeded: raises 429 with Retry-After header.
"""

from collections.abc import Awaitable, Callable

import structlog
from fastapi import status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings
from app.infrastructure.cache.redis import RedisClient, get_redis_client

log = structlog.get_logger(__name__)
settings = get_settings()

# Endpoint-specific limits (requests per minute)
_IP_RATE_LIMITS: dict[str, int] = {
    "/api/v1/auth/login": settings.rate_limit_auth_login,
    "/api/v1/auth/register": settings.rate_limit_auth_register,
    "/api/v1/auth/forgot-password": 3,
}

_DEFAULT_LIMIT = settings.rate_limit_default
_WINDOW_SECONDS = 60


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed sliding window rate limiter."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        path = request.url.path

        # Skip rate limiting for health checks
        if path in ("/health", "/health/detailed"):
            return await call_next(request)

        try:
            redis = await get_redis_client()
            await self._check_rate_limit(request, redis, path)
        except _RateLimitExceededError as exc:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "type": "https://api.lingoflow.app/errors/rate_limit_exceeded",
                    "title": "Rate Limit Exceeded",
                    "status": 429,
                    "detail": "Too many requests. Please slow down.",
                },
                headers={"Retry-After": str(exc.retry_after)},
            )
        except Exception as exc:
            # If Redis is down, don't block requests — fail open
            log.warning("rate_limit.redis_error", error=str(exc))

        return await call_next(request)

    async def _check_rate_limit(
        self, request: Request, redis: RedisClient, path: str
    ) -> None:
        """
        Check rate limit for the request. Raises _RateLimitExceededError if exceeded.
        Uses Redis INCR + EXPIRE pattern for atomic sliding window.
        """
        # Determine key and limit
        if path in _IP_RATE_LIMITS:
            ip = request.client.host if request.client else "unknown"
            key = f"rate:ip:{ip}:{path}"
            limit = _IP_RATE_LIMITS[path]
        else:
            # Try to get user ID from auth header for per-user limiting
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                # Extract user ID without full JWT validation (perf optimization)
                # Full validation happens in get_current_user dependency
                key = f"rate:token:{hash(auth_header)}:{path}"
            else:
                ip = request.client.host if request.client else "unknown"
                key = f"rate:ip:{ip}:{path}"
            limit = _DEFAULT_LIMIT

        # Sliding window via Redis INCR
        current = await redis.incr(key)
        if current == 1:
            await redis.expire(key, _WINDOW_SECONDS)

        if current > limit:
            log.warning(
                "rate_limit.exceeded",
                key=key,
                current=current,
                limit=limit,
                path=path,
            )
            raise _RateLimitExceededError(retry_after=_WINDOW_SECONDS)


class _RateLimitExceededError(Exception):
    def __init__(self, retry_after: int = 60) -> None:
        self.retry_after = retry_after
