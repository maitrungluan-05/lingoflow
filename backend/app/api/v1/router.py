"""
LingoFlow — V1 API Router

Aggregates all domain routers under the /api/v1 prefix.
Adding a new domain means: create its router, import here, done.
"""

from fastapi import APIRouter

from app.api.v1.domains import (
    admin,
    auth,
    conversations,
    health,
    progress,
    scenarios,
    users,
    vocabulary,
)

api_v1_router = APIRouter()

# ── Public Endpoints ──────────────────────────────────────────────────────────
api_v1_router.include_router(health.router, tags=["Health"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])

# ── Authenticated Endpoints ───────────────────────────────────────────────────
api_v1_router.include_router(users.router, prefix="/users", tags=["Users"])
api_v1_router.include_router(conversations.router, prefix="/conversations", tags=["Conversations"])
api_v1_router.include_router(scenarios.router, prefix="/scenarios", tags=["Scenarios"])
api_v1_router.include_router(vocabulary.router, prefix="/vocabulary", tags=["Vocabulary"])
api_v1_router.include_router(progress.router, prefix="/progress", tags=["Progress"])

# ── Admin Endpoints ───────────────────────────────────────────────────────────
api_v1_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
