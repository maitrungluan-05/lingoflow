"""Business services for authentication and identity."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from jose import JWTError

from app.core.config import Settings
from app.core.exceptions import (
    AccountInactiveError,
    AccountLockedError,
    AuthorizationError,
    EmailAlreadyExistsError,
    EmailAlreadyVerifiedError,
    InvalidCredentialsError,
    InvalidTokenError,
    PasswordResetInvalidError,
    RefreshTokenReuseDetectedError,
    ResetTokenExpiredError,
    SessionRevokedError,
    UserNotFoundError,
    VerificationTokenExpiredError,
    VerificationTokenInvalidError,
)
from app.core.security import (
    create_access_token_data,
    create_refresh_token_data,
    decode_refresh_token,
    generate_csrf_token,
    generate_opaque_token,
    get_int_claim,
    get_session_id,
    get_subject,
    hash_password,
    hash_token,
    verify_password,
    verify_token_hash,
)
from app.domains.auth.email_provider import EmailProvider
from app.domains.auth.models import (
    EmailVerificationToken,
    LoginHistory,
    PasswordResetToken,
    RefreshToken,
    User,
    UserProfile,
    UserSession,
)
from app.domains.auth.password_policy import PasswordPolicy
from app.domains.auth.repositories import (
    EmailVerificationTokenRepository,
    LoginHistoryRepository,
    PasswordHistoryRepository,
    PasswordResetTokenRepository,
    RefreshTokenRepository,
    RoleRepository,
    UserRepository,
    UserSessionRepository,
    normalize_email,
)
from app.domains.auth.schemas import RegisterRequest, UpdateProfileRequest


@dataclass(frozen=True, slots=True)
class AuthResult:
    access_token: str
    access_expires_in: int
    refresh_token: str
    csrf_token: str
    user: User


class AuthService:
    def __init__(
        self,
        settings: Settings,
        users: UserRepository,
        roles: RoleRepository,
        sessions: UserSessionRepository,
        refresh_tokens: RefreshTokenRepository,
        login_history: LoginHistoryRepository,
        email_tokens: EmailVerificationTokenRepository,
        password_history: PasswordHistoryRepository,
        email_provider: EmailProvider,
    ) -> None:
        self._settings = settings
        self._users = users
        self._roles = roles
        self._sessions = sessions
        self._refresh_tokens = refresh_tokens
        self._login_history = login_history
        self._email_tokens = email_tokens
        self._password_history = password_history
        self._email_provider = email_provider
        self._password_policy = PasswordPolicy.from_settings(settings)

    async def register(
        self, request: RegisterRequest, ip: str | None, user_agent: str | None
    ) -> AuthResult:
        if await self._users.get_by_email(str(request.email)):
            raise EmailAlreadyExistsError()

        self._password_policy.validate(request.password)
        password_hash = hash_password(request.password)
        user = User(
            email=str(request.email),
            email_normalized=normalize_email(str(request.email)),
            password_hash=password_hash,
            display_name=request.display_name.strip(),
            native_language=request.native_language,
            timezone=request.timezone,
        )
        role = await self._roles.get_by_name("user")
        if role is not None:
            user.roles.append(role)
        await self._users.create(user)
        await self._password_history.add(user.id, password_hash)
        await self._users.add_profile(UserProfile(user_id=user.id, interface_language="en"))
        await self._send_verification(user)
        return await self._issue_session(user, ip, user_agent)

    async def login(
        self, email: str, password: str, ip: str | None, user_agent: str | None
    ) -> AuthResult:
        normalized = normalize_email(email)
        user = await self._users.get_by_email(email)
        if user is None:
            await self._record_login(None, normalized, False, "unknown_email", ip, user_agent)
            raise InvalidCredentialsError()
        if user.is_locked:
            await self._record_login(user, normalized, False, "account_locked", ip, user_agent)
            raise AccountLockedError()
        if not user.is_active:
            await self._record_login(user, normalized, False, "inactive", ip, user_agent)
            raise AccountInactiveError()
        if not verify_password(password, user.password_hash):
            locked_until = self._lockout_deadline(user.login_attempts + 1)
            await self._users.record_failed_login(user, locked_until)
            await self._record_login(user, normalized, False, "invalid_password", ip, user_agent)
            raise InvalidCredentialsError()

        await self._users.record_successful_login(user)
        await self._record_login(user, normalized, True, None, ip, user_agent)
        return await self._issue_session(user, ip, user_agent)

    async def refresh(self, raw_refresh_token: str) -> AuthResult:
        try:
            payload = decode_refresh_token(raw_refresh_token)
            session_id = get_session_id(payload)
            user_id = get_subject(payload)
            credential_version = get_int_claim(payload, "credential_version")
            session_version = get_int_claim(payload, "session_version")
        except JWTError as exc:
            raise InvalidTokenError() from exc

        token = await self._refresh_tokens.get_by_hash_for_update(hash_token(raw_refresh_token))
        if token is None or not verify_token_hash(raw_refresh_token, token.token_hash):
            raise InvalidTokenError()
        if token.revoked_at is not None or token.replaced_by_token_id is not None:
            await self._refresh_tokens.mark_reuse_detected(token)
            await self._refresh_tokens.revoke_all_for_session(token.session_id)
            await self._sessions.revoke(token.session)
            raise RefreshTokenReuseDetectedError()
        if token.expires_at <= datetime.now(UTC):
            raise InvalidTokenError("Refresh token has expired.")
        if token.session_id != session_id or token.user_id != user_id:
            raise InvalidTokenError()
        if token.session.revoked_at is not None:
            raise SessionRevokedError()
        if token.user.credential_version != credential_version:
            raise InvalidTokenError("Refresh token credential version is stale.")
        if token.session.session_version != session_version:
            raise InvalidTokenError("Refresh token session version is stale.")

        replacement = create_refresh_token_data(
            token.user_id,
            token.session_id,
            token.user.credential_version,
            token.session.session_version,
            token.user.email_verified,
        )
        replacement_model = RefreshToken(
            user_id=token.user_id,
            session_id=token.session_id,
            jti=replacement.jti,
            token_hash=hash_token(replacement.token),
            parent_token_id=token.id,
            expires_at=replacement.expires_at,
        )
        await self._refresh_tokens.create(replacement_model)
        await self._refresh_tokens.mark_replaced(token, replacement_model.id)
        csrf_token = generate_csrf_token()
        token.session.csrf_token_hash = hash_token(csrf_token)
        token.session.last_seen_at = datetime.now(UTC)
        access = create_access_token_data(
            token.user_id,
            [role.name for role in token.user.roles],
            token.session_id,
            token.user.credential_version,
            token.session.session_version,
            token.user.email_verified,
        )
        return AuthResult(
            access.token,
            self._settings.jwt_access_token_expire_minutes * 60,
            replacement.token,
            csrf_token,
            token.user,
        )

    async def logout(self, raw_refresh_token: str | None) -> None:
        if not raw_refresh_token:
            return
        token = await self._refresh_tokens.get_by_hash(hash_token(raw_refresh_token))
        if token is None:
            return
        await self._refresh_tokens.revoke_all_for_session(token.session_id)
        await self._sessions.revoke(token.session)

    async def validate_csrf(self, raw_refresh_token: str | None, csrf_token: str | None) -> None:
        if not raw_refresh_token or not csrf_token:
            raise InvalidTokenError("CSRF token is required.")
        token = await self._refresh_tokens.get_by_hash(hash_token(raw_refresh_token))
        if token is None or token.session.csrf_token_hash is None:
            raise InvalidTokenError("CSRF token is invalid.")
        if not verify_token_hash(csrf_token, token.session.csrf_token_hash):
            raise InvalidTokenError("CSRF token is invalid.")

    async def logout_all(self, user_id: UUID) -> None:
        await self._refresh_tokens.revoke_all_for_user(user_id)
        await self._sessions.revoke_all_for_user(user_id)

    async def resend_verification(self, email: str) -> None:
        user = await self._users.get_by_email(email)
        if user is None:
            return
        if user.email_verified:
            raise EmailAlreadyVerifiedError()
        await self._send_verification(user)

    async def _issue_session(
        self, user: User, ip: str | None, user_agent: str | None
    ) -> AuthResult:
        expires_at = datetime.now(UTC) + timedelta(
            days=self._settings.jwt_refresh_token_expire_days
        )
        session = await self._sessions.create(
            UserSession(
                user_id=user.id,
                ip_address=ip,
                user_agent=user_agent,
                device_label=_device_label(user_agent),
                expires_at=expires_at,
            )
        )
        csrf_token = generate_csrf_token()
        session.csrf_token_hash = hash_token(csrf_token)
        refresh = create_refresh_token_data(
            user.id,
            session.id,
            user.credential_version,
            session.session_version,
            user.email_verified,
        )
        await self._refresh_tokens.create(
            RefreshToken(
                user_id=user.id,
                session_id=session.id,
                jti=refresh.jti,
                token_hash=hash_token(refresh.token),
                expires_at=refresh.expires_at,
            )
        )
        access = create_access_token_data(
            user.id,
            [role.name for role in user.roles],
            session.id,
            user.credential_version,
            session.session_version,
            user.email_verified,
        )
        return AuthResult(
            access.token,
            self._settings.jwt_access_token_expire_minutes * 60,
            refresh.token,
            csrf_token,
            user,
        )

    async def _send_verification(self, user: User) -> None:
        raw = generate_opaque_token()
        await self._email_tokens.create(
            EmailVerificationToken(
                user_id=user.id,
                token_hash=hash_token(raw),
                expires_at=datetime.now(UTC)
                + timedelta(hours=self._settings.email_verification_token_expire_hours),
            )
        )
        await self._email_provider.send_verification_email(user.email, user.display_name, raw)

    async def _record_login(
        self,
        user: User | None,
        email_normalized: str,
        success: bool,
        failure_reason: str | None,
        ip: str | None,
        user_agent: str | None,
    ) -> None:
        await self._login_history.create(
            LoginHistory(
                user_id=user.id if user else None,
                email_normalized=email_normalized,
                success=success,
                failure_reason=failure_reason,
                ip_address=ip,
                user_agent=user_agent,
            )
        )

    def _lockout_deadline(self, failed_attempts: int) -> datetime | None:
        if failed_attempts < self._settings.max_login_attempts:
            return None
        return datetime.now(UTC) + timedelta(minutes=self._settings.account_lockout_minutes)


class EmailVerificationService:
    def __init__(self, users: UserRepository, tokens: EmailVerificationTokenRepository) -> None:
        self._users = users
        self._tokens = tokens

    async def verify(self, raw_token: str) -> None:
        token = await self._tokens.get_by_hash(hash_token(raw_token))
        if token is None or token.consumed_at is not None:
            raise VerificationTokenInvalidError()
        if token.expires_at <= datetime.now(UTC):
            raise VerificationTokenExpiredError()
        user = await self._users.get_by_id(token.user_id)
        if user is None:
            raise UserNotFoundError()
        await self._users.set_verified(user)
        await self._tokens.consume(token)


class PasswordResetService:
    def __init__(
        self,
        settings: Settings,
        users: UserRepository,
        tokens: PasswordResetTokenRepository,
        sessions: UserSessionRepository,
        refresh_tokens: RefreshTokenRepository,
        password_history: PasswordHistoryRepository,
        email_provider: EmailProvider,
    ) -> None:
        self._settings = settings
        self._users = users
        self._tokens = tokens
        self._sessions = sessions
        self._refresh_tokens = refresh_tokens
        self._password_history = password_history
        self._email_provider = email_provider
        self._password_policy = PasswordPolicy.from_settings(settings)

    async def request_reset(self, email: str) -> None:
        user = await self._users.get_by_email(email)
        if user is None:
            return
        raw = generate_opaque_token()
        await self._tokens.create(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw),
                expires_at=datetime.now(UTC)
                + timedelta(minutes=self._settings.password_reset_token_expire_minutes),
            )
        )
        await self._email_provider.send_password_reset_email(user.email, user.display_name, raw)

    async def reset(self, raw_token: str, new_password: str) -> None:
        token = await self._tokens.get_by_hash(hash_token(raw_token))
        if token is None or token.consumed_at is not None:
            raise PasswordResetInvalidError()
        if token.expires_at <= datetime.now(UTC):
            raise ResetTokenExpiredError()
        user = await self._users.get_by_id(token.user_id)
        if user is None:
            raise UserNotFoundError()
        recent_hashes = await self._password_history.list_recent_hashes(
            user.id, self._settings.password_history_limit
        )
        self._password_policy.validate(new_password)
        self._password_policy.ensure_not_reused(new_password, recent_hashes)
        new_hash = hash_password(new_password)
        await self._users.update_password(user, new_hash)
        await self._password_history.add(user.id, new_hash)
        await self._tokens.consume(token)
        await self._refresh_tokens.revoke_all_for_user(user.id)
        await self._sessions.revoke_all_for_user(user.id)

    async def change_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
    ) -> None:
        if not verify_password(current_password, user.password_hash):
            raise InvalidCredentialsError()
        recent_hashes = await self._password_history.list_recent_hashes(
            user.id, self._settings.password_history_limit
        )
        self._password_policy.validate(new_password)
        self._password_policy.ensure_not_reused(new_password, recent_hashes)
        new_hash = hash_password(new_password)
        await self._users.update_password(user, new_hash)
        await self._password_history.add(user.id, new_hash)
        await self._refresh_tokens.revoke_all_for_user(user.id)
        await self._sessions.revoke_all_for_user(user.id)


class IdentityService:
    def __init__(
        self,
        users: UserRepository,
        sessions: UserSessionRepository,
        login_history: LoginHistoryRepository,
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._login_history = login_history

    async def get_user(self, user_id: UUID) -> User:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        return user

    async def update_profile(self, user: User, request: UpdateProfileRequest) -> User:
        data = request.model_dump(exclude_unset=True)
        for field in ("display_name", "avatar_url", "native_language", "timezone"):
            if field in data:
                setattr(user, field, data[field])
        if user.profile is not None:
            for field in ("bio", "learning_goal", "interface_language"):
                if field in data:
                    setattr(user.profile, field, data[field])
        return user

    async def list_sessions(self, user_id: UUID, limit: int, offset: int) -> list[UserSession]:
        return await self._sessions.list_for_user(user_id, limit, offset)

    async def revoke_session(self, user_id: UUID, session_id: UUID) -> None:
        session = await self._sessions.get_for_user(user_id, session_id)
        if session is None:
            raise SessionRevokedError()
        await self._sessions.revoke(session)

    async def list_login_history(
        self, user_id: UUID, limit: int, offset: int
    ) -> list[LoginHistory]:
        return await self._login_history.list_for_user(user_id, limit, offset)


class AuthorizationService:
    @staticmethod
    def require_role(user: User, role_name: str) -> None:
        if role_name not in {role.name for role in user.roles}:
            raise AuthorizationError()


def _device_label(user_agent: str | None) -> str | None:
    if not user_agent:
        return None
    return user_agent[:120]
