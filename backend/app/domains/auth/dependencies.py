# ruff: noqa: B008
"""FastAPI dependencies for authentication and identity."""

from collections.abc import Awaitable, Callable

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    AccountInactiveError,
    AuthenticationError,
    EmailNotVerifiedError,
    RoleRequiredError,
)
from app.core.security import decode_access_token, get_int_claim, get_session_id, get_subject
from app.domains.auth.email_provider import EmailProvider, NoopEmailProvider
from app.domains.auth.models import User
from app.domains.auth.repositories import (
    EmailVerificationTokenRepository,
    LoginHistoryRepository,
    PasswordHistoryRepository,
    PasswordResetTokenRepository,
    RefreshTokenRepository,
    RoleRepository,
    UserRepository,
    UserSessionRepository,
)
from app.domains.auth.services import (
    AuthService,
    EmailVerificationService,
    IdentityService,
    PasswordResetService,
)
from app.infrastructure.database.session import get_db_session

bearer_scheme = HTTPBearer(auto_error=False)


def get_email_provider() -> EmailProvider:
    return NoopEmailProvider()


def get_user_repository(db: AsyncSession = Depends(get_db_session)) -> UserRepository:
    return UserRepository(db)


def get_role_repository(db: AsyncSession = Depends(get_db_session)) -> RoleRepository:
    return RoleRepository(db)


def get_session_repository(db: AsyncSession = Depends(get_db_session)) -> UserSessionRepository:
    return UserSessionRepository(db)


def get_refresh_token_repository(
    db: AsyncSession = Depends(get_db_session),
) -> RefreshTokenRepository:
    return RefreshTokenRepository(db)


def get_login_history_repository(
    db: AsyncSession = Depends(get_db_session),
) -> LoginHistoryRepository:
    return LoginHistoryRepository(db)


def get_email_token_repository(
    db: AsyncSession = Depends(get_db_session),
) -> EmailVerificationTokenRepository:
    return EmailVerificationTokenRepository(db)


def get_password_reset_token_repository(
    db: AsyncSession = Depends(get_db_session),
) -> PasswordResetTokenRepository:
    return PasswordResetTokenRepository(db)


def get_password_history_repository(
    db: AsyncSession = Depends(get_db_session),
) -> PasswordHistoryRepository:
    return PasswordHistoryRepository(db)


def get_auth_service(
    settings: Settings = Depends(get_settings),
    users: UserRepository = Depends(get_user_repository),
    roles: RoleRepository = Depends(get_role_repository),
    sessions: UserSessionRepository = Depends(get_session_repository),
    refresh_tokens: RefreshTokenRepository = Depends(get_refresh_token_repository),
    login_history: LoginHistoryRepository = Depends(get_login_history_repository),
    email_tokens: EmailVerificationTokenRepository = Depends(get_email_token_repository),
    password_history: PasswordHistoryRepository = Depends(get_password_history_repository),
    email_provider: EmailProvider = Depends(get_email_provider),
) -> AuthService:
    return AuthService(
        settings,
        users,
        roles,
        sessions,
        refresh_tokens,
        login_history,
        email_tokens,
        password_history,
        email_provider,
    )


def get_email_verification_service(
    users: UserRepository = Depends(get_user_repository),
    tokens: EmailVerificationTokenRepository = Depends(get_email_token_repository),
) -> EmailVerificationService:
    return EmailVerificationService(users, tokens)


def get_password_reset_service(
    settings: Settings = Depends(get_settings),
    users: UserRepository = Depends(get_user_repository),
    tokens: PasswordResetTokenRepository = Depends(get_password_reset_token_repository),
    sessions: UserSessionRepository = Depends(get_session_repository),
    refresh_tokens: RefreshTokenRepository = Depends(get_refresh_token_repository),
    password_history: PasswordHistoryRepository = Depends(get_password_history_repository),
    email_provider: EmailProvider = Depends(get_email_provider),
) -> PasswordResetService:
    return PasswordResetService(
        settings, users, tokens, sessions, refresh_tokens, password_history, email_provider
    )


def get_identity_service(
    users: UserRepository = Depends(get_user_repository),
    sessions: UserSessionRepository = Depends(get_session_repository),
    login_history: LoginHistoryRepository = Depends(get_login_history_repository),
) -> IdentityService:
    return IdentityService(users, sessions, login_history)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    identity: IdentityService = Depends(get_identity_service),
    sessions: UserSessionRepository = Depends(get_session_repository),
) -> User:
    if credentials is None:
        raise AuthenticationError()
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = get_subject(payload)
        session_id = get_session_id(payload)
        credential_version = get_int_claim(payload, "credential_version")
        session_version = get_int_claim(payload, "session_version")
    except JWTError as exc:
        raise AuthenticationError("Invalid authentication token.") from exc
    user = await identity.get_user(user_id)
    session = await sessions.get_for_user(user.id, session_id)
    if session is None or session.revoked_at is not None:
        raise AuthenticationError("Session is no longer active.")
    if user.credential_version != credential_version:
        raise AuthenticationError("Authentication token is stale.")
    if session.session_version != session_version:
        raise AuthenticationError("Authentication token session is stale.")
    return user


async def require_active_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_active:
        raise AccountInactiveError()
    return user


async def require_verified_user(user: User = Depends(require_active_user)) -> User:
    if not user.email_verified:
        raise EmailNotVerifiedError()
    return user


def require_role(role_name: str) -> Callable[[User], Awaitable[User]]:
    async def dependency(user: User = Depends(require_active_user)) -> User:
        if role_name not in {role.name for role in user.roles}:
            raise RoleRequiredError()
        return user

    return dependency


def get_client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",", 1)[0].strip()
    return request.client.host if request.client else None
