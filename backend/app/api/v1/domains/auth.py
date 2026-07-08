# ruff: noqa: B008
"""Authentication endpoints."""

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.config import Settings, get_settings
from app.domains.auth.dependencies import (
    get_auth_service,
    get_client_ip,
    get_email_verification_service,
    get_password_reset_service,
    require_active_user,
)
from app.domains.auth.models import User
from app.domains.auth.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserProfileResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.domains.auth.services import (
    AuthResult,
    AuthService,
    EmailVerificationService,
    PasswordResetService,
)

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    result = await service.register(
        payload, get_client_ip(request), request.headers.get("user-agent")
    )
    _set_refresh_cookie(response, settings, result.refresh_token)
    _set_csrf_cookie(response, settings, result.csrf_token)
    return _token_response(result)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    result = await service.login(
        str(payload.email),
        payload.password,
        get_client_ip(request),
        request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, settings, result.refresh_token)
    _set_csrf_cookie(response, settings, result.csrf_token)
    return _token_response(result)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    raw = request.cookies.get(settings.refresh_token_cookie_name)
    await service.validate_csrf(raw, request.headers.get(settings.csrf_header_name))
    result = await service.refresh(raw or "")
    _set_refresh_cookie(response, settings, result.refresh_token)
    _set_csrf_cookie(response, settings, result.csrf_token)
    return _token_response(result)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    raw = request.cookies.get(settings.refresh_token_cookie_name)
    if raw:
        await service.validate_csrf(raw, request.headers.get(settings.csrf_header_name))
    await service.logout(raw)
    _clear_refresh_cookie(response, settings)
    _clear_csrf_cookie(response, settings)
    return MessageResponse(message="Logged out successfully.")


@router.post("/logout-all", response_model=MessageResponse)
async def logout_all(
    current_user: User = Depends(require_active_user),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    await service.logout_all(current_user.id)
    return MessageResponse(message="All sessions have been logged out.")


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    payload: VerifyEmailRequest,
    service: EmailVerificationService = Depends(get_email_verification_service),
) -> MessageResponse:
    await service.verify(payload.token)
    return MessageResponse(message="Email verified successfully.")


@router.post("/resend-verification", response_model=MessageResponse)
async def resend_verification(
    payload: ResendVerificationRequest,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    await service.resend_verification(str(payload.email))
    return MessageResponse(message="If the account exists, a verification email has been sent.")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    service: PasswordResetService = Depends(get_password_reset_service),
) -> MessageResponse:
    await service.request_reset(str(payload.email))
    return MessageResponse(message="If the account exists, a password reset email has been sent.")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    service: PasswordResetService = Depends(get_password_reset_service),
) -> MessageResponse:
    await service.reset(payload.token, payload.new_password)
    return MessageResponse(message="Password reset successfully.")


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(require_active_user),
    service: PasswordResetService = Depends(get_password_reset_service),
) -> MessageResponse:
    await service.change_password(current_user, payload.current_password, payload.new_password)
    return MessageResponse(message="Password changed successfully.")


def _set_refresh_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        key=settings.refresh_token_cookie_name,
        value=token,
        max_age=settings.jwt_refresh_token_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.refresh_token_cookie_secure,
        samesite=settings.refresh_token_cookie_samesite,
        path=settings.refresh_token_cookie_path,
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.refresh_token_cookie_name,
        path=settings.refresh_token_cookie_path,
        secure=settings.refresh_token_cookie_secure,
        samesite=settings.refresh_token_cookie_samesite,
    )


def _set_csrf_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        max_age=settings.jwt_refresh_token_expire_days * 24 * 60 * 60,
        httponly=False,
        secure=settings.csrf_cookie_secure,
        samesite=settings.csrf_cookie_samesite,
        path=settings.csrf_cookie_path,
    )


def _clear_csrf_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.csrf_cookie_name,
        path=settings.csrf_cookie_path,
        secure=settings.csrf_cookie_secure,
        samesite=settings.csrf_cookie_samesite,
    )


def _token_response(result: AuthResult) -> TokenResponse:
    return TokenResponse(
        access_token=result.access_token,
        expires_in=result.access_expires_in,
        user=_user_response(result.user),
    )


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
