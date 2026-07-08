"""
LingoFlow — Correlation ID Middleware

Attaches a unique request ID to every request. The ID is:
1. Read from `X-Request-ID` header if provided by the client/CDN
2. Generated as a UUID if not present

The ID is:
- Stored in `request.state.correlation_id`
- Added to all structlog log entries via contextvars
- Returned in the `X-Request-ID` response header

This must be the OUTERMOST middleware (added last in main.py) so all
subsequent middleware and handlers have access to the correlation ID.
"""

import uuid
from collections.abc import Awaitable, Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Attaches a correlation ID to every request for distributed tracing."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        correlation_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id

        # Bind to structlog context so all log entries in this request include it
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=correlation_id,
            method=request.method,
            path=request.url.path,
        )

        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = correlation_id
        return response
