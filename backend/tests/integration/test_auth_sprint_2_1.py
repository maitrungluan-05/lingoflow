"""Sprint 2.1 authentication route integration tests."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.v1.domains.auth import router
from app.core.config import get_settings
from app.domains.auth.dependencies import (
    get_auth_service,
    get_password_reset_service,
    require_active_user,
)
from app.domains.auth.services import AuthResult


class RecordingAuthService:
    def __init__(self, user):
        self.user = user
        self.validated_csrf: tuple[str | None, str | None] | None = None
        self.logged_out = False

    async def register(self, payload, ip, user_agent):
        return AuthResult("access", 900, "refresh", "csrf", self.user)

    async def login(self, email, password, ip, user_agent):
        return AuthResult("access", 900, "refresh", "csrf", self.user)

    async def validate_csrf(self, raw_refresh_token, csrf_token):
        self.validated_csrf = (raw_refresh_token, csrf_token)

    async def refresh(self, raw_refresh_token):
        return AuthResult("access2", 900, "refresh2", "csrf2", self.user)

    async def logout(self, raw_refresh_token):
        self.logged_out = True


class RecordingPasswordService:
    def __init__(self):
        self.changed: tuple[UUID, str, str] | None = None

    async def change_password(self, user, current_password, new_password):
        self.changed = (user.id, current_password, new_password)

    async def reset(self, raw_token, new_password):
        return None

    async def request_reset(self, email):
        return None


@pytest.fixture
def route_user(user_id):
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=user_id,
        email="user@example.com",
        display_name="User",
        avatar_url=None,
        native_language="en",
        timezone="UTC",
        email_verified=True,
        is_active=True,
        roles=[SimpleNamespace(name="user")],
        profile=None,
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def auth_app(route_user):
    app = FastAPI()
    app.include_router(router, prefix="/auth")
    auth_service = RecordingAuthService(route_user)
    password_service = RecordingPasswordService()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_password_reset_service] = lambda: password_service
    app.dependency_overrides[require_active_user] = lambda: route_user
    return app, auth_service, password_service


@pytest.mark.asyncio
async def test_login_sets_refresh_and_csrf_cookies(auth_app):
    app, _, _ = auth_app
    settings = get_settings()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/auth/login",
            json={"email": "user@example.com", "password": "Str0ng!Pass"},
        )

    assert response.status_code == 200
    assert response.json()["access_token"] == "access"
    assert settings.refresh_token_cookie_name in response.cookies
    assert settings.csrf_cookie_name in response.cookies


@pytest.mark.asyncio
async def test_refresh_requires_and_forwards_csrf_header(auth_app):
    app, auth_service, _ = auth_app
    settings = get_settings()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        client.cookies.set(settings.refresh_token_cookie_name, "refresh")
        response = await client.post(
            "/auth/refresh",
            headers={settings.csrf_header_name: "csrf"},
        )

    assert response.status_code == 200
    assert response.json()["access_token"] == "access2"
    assert auth_service.validated_csrf == ("refresh", "csrf")
    assert response.cookies[settings.refresh_token_cookie_name] == "refresh2"
    assert response.cookies[settings.csrf_cookie_name] == "csrf2"


@pytest.mark.asyncio
async def test_logout_validates_csrf_and_clears_cookies(auth_app):
    app, auth_service, _ = auth_app
    settings = get_settings()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        client.cookies.set(settings.refresh_token_cookie_name, "refresh")
        response = await client.post(
            "/auth/logout",
            headers={settings.csrf_header_name: "csrf"},
        )

    assert response.status_code == 200
    assert auth_service.logged_out is True
    assert auth_service.validated_csrf == ("refresh", "csrf")


@pytest.mark.asyncio
async def test_change_password_endpoint_calls_password_service(auth_app, user_id):
    app, _, password_service = auth_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/auth/change-password",
            json={"current_password": "OldStr0ng!", "new_password": "NewStr0ng!"},
        )

    assert response.status_code == 200
    assert password_service.changed == (user_id, "OldStr0ng!", "NewStr0ng!")
