# ruff: noqa: B008
"""User identity endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.domains.auth.dependencies import get_identity_service, require_active_user
from app.domains.auth.models import LoginHistory, User, UserSession
from app.domains.auth.schemas import (
    LoginHistoryResponse,
    MessageResponse,
    SessionResponse,
    UpdateProfileRequest,
    UserProfileResponse,
    UserResponse,
)
from app.domains.auth.services import IdentityService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(require_active_user)) -> UserResponse:
    return _user_response(current_user)


@router.patch("/me", response_model=UserResponse)
async def update_profile(
    payload: UpdateProfileRequest,
    current_user: User = Depends(require_active_user),
    service: IdentityService = Depends(get_identity_service),
) -> UserResponse:
    user = await service.update_profile(current_user, payload)
    return _user_response(user)


@router.get("/me/sessions", response_model=list[SessionResponse])
async def list_sessions(
    current_user: User = Depends(require_active_user),
    service: IdentityService = Depends(get_identity_service),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[SessionResponse]:
    sessions = await service.list_sessions(current_user.id, limit, offset)
    return [_session_response(session) for session in sessions]


@router.delete("/me/sessions/{session_id}", response_model=MessageResponse)
async def revoke_session(
    session_id: UUID,
    current_user: User = Depends(require_active_user),
    service: IdentityService = Depends(get_identity_service),
) -> MessageResponse:
    await service.revoke_session(current_user.id, session_id)
    return MessageResponse(message="Session revoked successfully.")


@router.get("/me/login-history", response_model=list[LoginHistoryResponse])
async def list_login_history(
    current_user: User = Depends(require_active_user),
    service: IdentityService = Depends(get_identity_service),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[LoginHistoryResponse]:
    history = await service.list_login_history(current_user.id, limit, offset)
    return [_login_history_response(item) for item in history]


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        native_language=user.native_language,
        timezone=user.timezone,
        email_verified=user.email_verified,
        is_active=user.is_active,
        roles=[role.name for role in user.roles],
        profile=UserProfileResponse.model_validate(user.profile) if user.profile else None,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _session_response(session: UserSession) -> SessionResponse:
    return SessionResponse(
        id=session.id,
        ip_address=str(session.ip_address) if session.ip_address else None,
        user_agent=session.user_agent,
        device_label=session.device_label,
        created_at=session.created_at,
        last_seen_at=session.last_seen_at,
        expires_at=session.expires_at,
        revoked_at=session.revoked_at,
    )


def _login_history_response(history: LoginHistory) -> LoginHistoryResponse:
    return LoginHistoryResponse(
        id=history.id,
        success=history.success,
        failure_reason=history.failure_reason,
        ip_address=str(history.ip_address) if history.ip_address else None,
        user_agent=history.user_agent,
        created_at=history.created_at,
    )
