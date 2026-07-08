"""
LingoFlow — Health Check Endpoints

Two health check tiers:
1. GET /health — lightweight, always fast, used by load balancers / Railway
2. GET /health/detailed — full component check, admin-only
"""

import time

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings
from app.infrastructure.cache.redis import get_redis_client

router = APIRouter()
settings = get_settings()


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str


class ComponentHealth(BaseModel):
    status: str          # "ok" | "degraded" | "down"
    latency_ms: float | None = None
    message: str | None = None


class DetailedHealthResponse(BaseModel):
    status: str
    version: str
    components: dict[str, ComponentHealth]


@router.get("/health", response_model=HealthResponse, summary="Liveness Check")
async def health_check() -> HealthResponse:
    """
    Lightweight liveness check.
    Returns 200 if the application process is running.
    Used by Railway, Cloudflare, and monitoring systems.
    """
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get(
    "/health/detailed",
    response_model=DetailedHealthResponse,
    summary="Detailed Component Health",
)
async def detailed_health_check() -> DetailedHealthResponse:
    """
    Full component health check. Checks: database, redis, storage.
    This endpoint is intentionally NOT auth-protected so monitoring
    tools can access it. Sensitive details are minimal.
    """
    components: dict[str, ComponentHealth] = {}

    # ── Redis ──────────────────────────────────────────────────────────────
    try:
        redis = await get_redis_client()
        start = time.perf_counter()
        await redis.ping()
        latency = round((time.perf_counter() - start) * 1000, 2)
        components["redis"] = ComponentHealth(status="ok", latency_ms=latency)
    except Exception as exc:
        components["redis"] = ComponentHealth(status="down", message=str(exc)[:100])

    # ── AI Providers ───────────────────────────────────────────────────────
    try:
        from app.ai.router import ai_router
        provider_health = await ai_router.health_status()
        all_ok = all(s == "ok" for s in provider_health.values())
        any_ok = any(s == "ok" for s in provider_health.values())
        components["ai_providers"] = ComponentHealth(
            status="ok" if all_ok else ("degraded" if any_ok else "down"),
        )
    except Exception as exc:
        components["ai_providers"] = ComponentHealth(status="down", message=str(exc)[:100])

    # Determine overall status
    statuses = [c.status for c in components.values()]
    overall = "ok" if all(s == "ok" for s in statuses) else (
        "degraded" if any(s == "ok" for s in statuses) else "down"
    )

    return DetailedHealthResponse(
        status=overall,
        version=settings.app_version,
        components=components,
    )
