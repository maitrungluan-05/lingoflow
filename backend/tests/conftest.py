"""Shared pytest fixtures for backend tests."""

import os
from uuid import UUID

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET", "test-secret-with-at-least-32-characters-long")

import pytest


@pytest.fixture
def user_id() -> UUID:
    return UUID("11111111-1111-4111-8111-111111111111")


@pytest.fixture
def session_id() -> UUID:
    return UUID("22222222-2222-4222-8222-222222222222")
