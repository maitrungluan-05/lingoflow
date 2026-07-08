"""
LingoFlow Backend — Application Entry Point

This module is the FastAPI application factory. It assembles all middleware,
routers, event handlers, and startup/shutdown hooks. Nothing is imported
directly at module level that would cause side effects.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware.correlation_id import CorrelationIdMiddleware
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.request_logger import RequestLoggerMiddleware
from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import configure_logging
from app.infrastructure.cache.redis import close_redis_pool, get_redis_pool
from app.infrastructure.database.session import engine

log = structlog.get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """
    Application lifespan manager.
    Handles startup (connect to services, validate config) and
    shutdown (gracefully close all connections).
    """
    # --- Startup ---
    configure_logging(settings.log_level)
    log.info("lingoflow.startup", environment=settings.environment, version=settings.app_version)

    await get_redis_pool()
    log.info("lingoflow.redis.connected")

    log.info("lingoflow.startup.complete")
    yield

    # --- Shutdown ---
    log.info("lingoflow.shutdown")
    await close_redis_pool()
    await engine.dispose()
    log.info("lingoflow.shutdown.complete")


def create_application() -> FastAPI:
    """
    FastAPI application factory.
    All configuration is injected; nothing is hardcoded.
    """
    app = FastAPI(
        title="LingoFlow API",
        description="AI Language Learning Platform — Production API",
        version=settings.app_version,
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url="/redoc" if settings.environment != "production" else None,
        openapi_url="/openapi.json" if settings.environment != "production" else None,
        lifespan=lifespan,
    )

    # ── Middleware (order matters: first added = outermost wrapper) ──────────
    # Correlation ID must be outermost so all subsequent middleware can use it
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(RequestLoggerMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Total-Count"],
    )

    # ── Exception Handlers ───────────────────────────────────────────────────
    register_exception_handlers(app)

    # ── Routers ──────────────────────────────────────────────────────────────
    app.include_router(api_v1_router, prefix="/api/v1")

    return app


app = create_application()
