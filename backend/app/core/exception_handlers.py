"""
LingoFlow — Global Exception Handlers

Converts domain exceptions into RFC 7807 Problem Details JSON responses.
Every exception raised anywhere in the application is caught here and
transformed into a structured, client-friendly error response.
"""

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import LingoFlowException

log = structlog.get_logger(__name__)


def _problem_detail(
    request: Request,
    status_code: int,
    error_code: str,
    title: str,
    detail: str,
    errors: list[dict] | None = None,
) -> JSONResponse:
    """Build an RFC 7807 compliant Problem Details response."""
    body: dict = {
        "type": f"https://api.lingoflow.app/errors/{error_code}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": str(request.url.path),
    }
    if errors:
        body["errors"] = errors

    # Attach request ID if available
    request_id = request.state.correlation_id if hasattr(request.state, "correlation_id") else None
    if request_id:
        body["request_id"] = request_id

    return JSONResponse(
        content=body,
        status_code=status_code,
        headers={"Content-Type": "application/problem+json"},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all global exception handlers on the FastAPI app."""

    @app.exception_handler(LingoFlowException)
    async def handle_lingoflow_exception(
        request: Request, exc: LingoFlowException
    ) -> JSONResponse:
        log.warning(
            "lingoflow.exception",
            error_code=exc.error_code,
            message=exc.message,
            path=request.url.path,
            method=request.method,
        )
        return _problem_detail(
            request=request,
            status_code=exc.http_status,
            error_code=exc.error_code,
            title=exc.__class__.__name__,
            detail=exc.message,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Transform FastAPI/Pydantic validation errors into our standard format."""
        errors = [
            {
                "field": ".".join(str(loc) for loc in err["loc"]),
                "message": err["msg"],
                "type": err["type"],
            }
            for err in exc.errors()
        ]
        log.info(
            "lingoflow.validation_error",
            path=request.url.path,
            error_count=len(errors),
        )
        return _problem_detail(
            request=request,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="validation_error",
            title="Validation Error",
            detail="One or more fields failed validation.",
            errors=errors,
        )

    @app.exception_handler(PydanticValidationError)
    async def handle_pydantic_validation_error(
        request: Request, exc: PydanticValidationError
    ) -> JSONResponse:
        errors = [
            {
                "field": ".".join(str(loc) for loc in err["loc"]),
                "message": err["msg"],
            }
            for err in exc.errors()
        ]
        return _problem_detail(
            request=request,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="validation_error",
            title="Validation Error",
            detail="Schema validation failed.",
            errors=errors,
        )

    @app.exception_handler(Exception)
    async def handle_unhandled_exception(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Catch-all for any unhandled exception. Never exposes internals."""
        log.error(
            "lingoflow.unhandled_exception",
            error=str(exc),
            error_type=type(exc).__name__,
            path=request.url.path,
            method=request.method,
            exc_info=True,
        )
        return _problem_detail(
            request=request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="internal_error",
            title="Internal Server Error",
            detail="An unexpected error occurred. Our team has been notified.",
        )
