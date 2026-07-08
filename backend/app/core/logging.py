"""
LingoFlow — Structured Logging Configuration

Uses structlog for JSON-formatted, contextual logging. Every log entry
includes: timestamp, level, service name, request correlation ID (when
available), and the calling module.

NEVER log: passwords, tokens, PII, conversation content, audio data.
"""

import logging
import sys

import structlog
from structlog.typing import EventDict, WrappedLogger

# Fields that must NEVER appear in logs — even if accidentally passed
_SENSITIVE_FIELDS = frozenset({
    "password",
    "password_hash",
    "token",
    "access_token",
    "refresh_token",
    "token_hash",
    "api_key",
    "secret",
    "jwt_secret",
    "content",          # conversation content is PII
    "audio_base64",     # raw audio is never logged
    "supabase_service_key",
    "resend_api_key",
    "stt_api_key",
    "tts_api_key",
})


def _drop_sensitive_fields(
    logger: WrappedLogger, method: str, event_dict: EventDict
) -> EventDict:
    """Processor that removes sensitive fields before any log is emitted."""
    return {
        k: "[REDACTED]" if k in _SENSITIVE_FIELDS else v
        for k, v in event_dict.items()
    }


def configure_logging(log_level: str = "INFO") -> None:
    """
    Configure structlog for the application.
    Call once at application startup.
    """
    # Configure standard library logging to use structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper(), logging.INFO),
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _drop_sensitive_fields,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.ExceptionRenderer(),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper(), logging.INFO)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
