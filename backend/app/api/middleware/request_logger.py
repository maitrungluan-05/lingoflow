"""
LingoFlow — Request Logger Middleware

Logs every HTTP request with timing information. Uses structlog for
structured JSON output.

Logged fields: method, path, status_code, duration_ms, user_agent, ip
Never logged: request bodies, authorization headers, cookies
"""

import time
from collections.abc import Awaitable, Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

log = structlog.get_logger(__name__)


class RequestLoggerMiddleware(BaseHTTPMiddleware):
    """Structured request/response logging middleware."""

    # Paths to skip logging (health checks generate too much noise)
    _SKIP_PATHS = frozenset({"/health", "/health/detailed", "/favicon.ico"})

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.url.path in self._SKIP_PATHS:
            return await call_next(request)

        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        # Determine log level based on status code
        status = response.status_code
        if status >= 500:
            log_fn = log.error
        elif status >= 400:
            log_fn = log.warning
        else:
            log_fn = log.info

        log_fn(
            "http.request",
            method=request.method,
            path=request.url.path,
            query=str(request.url.query) if request.url.query else None,
            status_code=status,
            duration_ms=duration_ms,
            ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )

        return response
