"""Database repositories for authentication and identity."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Select, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domains.auth.models import (
    EmailVerificationToken,
    LoginHistory,
    PasswordHistory,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
    UserProfile,
    UserSession,
)


def normalize_email(email: str) -> str:
    """Normalize an email address for unique lookup."""
    return email.strip().lower()


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        stmt = self._user_select().where(User.id == user_id, User.deleted_at.is_(None))
        return await self._session.scalar(stmt)

    async def get_by_email(self, email: str) -> User | None:
        stmt = self._user_select().where(
            User.email_normalized == normalize_email(email),
            User.deleted_at.is_(None),
        )
        return await self._session.scalar(stmt)

    async def create(self, user: User) -> User:
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user, attribute_names=["profile", "roles"])
        return user

    async def add_profile(self, profile: UserProfile) -> UserProfile:
        self._session.add(profile)
        await self._session.flush()
        return profile

    async def set_verified(self, user: User) -> None:
        user.email_verified_at = datetime.now(UTC)
        await self._session.flush()

    async def update_password(self, user: User, password_hash: str) -> None:
        user.password_hash = password_hash
        user.password_changed_at = datetime.now(UTC)
        user.credential_version += 1
        user.session_version += 1
        user.login_attempts = 0
        user.locked_until = None
        await self._session.flush()

    async def record_successful_login(self, user: User) -> None:
        user.login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.now(UTC)
        await self._session.flush()

    async def record_failed_login(self, user: User, locked_until: datetime | None) -> None:
        user.login_attempts += 1
        user.locked_until = locked_until
        await self._session.flush()

    @staticmethod
    def _user_select() -> Select[tuple[User]]:
        return select(User).options(selectinload(User.profile), selectinload(User.roles))


class RoleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_name(self, name: str) -> Role | None:
        return await self._session.scalar(select(Role).where(Role.name == name))


class UserSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, session_model: UserSession) -> UserSession:
        self._session.add(session_model)
        await self._session.flush()
        return session_model

    async def get_for_user(self, user_id: UUID, session_id: UUID) -> UserSession | None:
        return await self._session.scalar(
            select(UserSession).where(UserSession.id == session_id, UserSession.user_id == user_id)
        )

    async def list_for_user(self, user_id: UUID, limit: int, offset: int) -> list[UserSession]:
        result = await self._session.scalars(
            select(UserSession)
            .where(UserSession.user_id == user_id)
            .order_by(UserSession.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result)

    async def revoke(self, session_model: UserSession) -> None:
        session_model.revoked_at = datetime.now(UTC)
        await self._session.flush()

    async def revoke_all_for_user(self, user_id: UUID) -> None:
        await self._session.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )


class RefreshTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, token: RefreshToken) -> RefreshToken:
        self._session.add(token)
        await self._session.flush()
        return token

    async def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        return await self._session.scalar(
            select(RefreshToken)
            .options(
                selectinload(RefreshToken.session),
                selectinload(RefreshToken.user).selectinload(User.roles),
            )
            .where(RefreshToken.token_hash == token_hash)
        )

    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        return await self._session.scalar(
            select(RefreshToken)
            .options(
                selectinload(RefreshToken.session),
                selectinload(RefreshToken.user).selectinload(User.roles),
            )
            .where(RefreshToken.token_hash == token_hash)
            .with_for_update()
        )

    async def revoke(self, token: RefreshToken) -> None:
        token.revoked_at = datetime.now(UTC)
        await self._session.flush()

    async def mark_replaced(self, token: RefreshToken, replacement_id: UUID) -> None:
        now = datetime.now(UTC)
        token.revoked_at = now
        token.replaced_by_token_id = replacement_id
        await self._session.flush()

    async def mark_reuse_detected(self, token: RefreshToken) -> None:
        token.reuse_detected_at = datetime.now(UTC)
        await self._session.flush()

    async def revoke_all_for_session(self, session_id: UUID) -> None:
        await self._session.execute(
            update(RefreshToken)
            .where(RefreshToken.session_id == session_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )

    async def revoke_all_for_user(self, user_id: UUID) -> None:
        await self._session.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )


class LoginHistoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, history: LoginHistory) -> LoginHistory:
        self._session.add(history)
        await self._session.flush()
        return history

    async def list_for_user(self, user_id: UUID, limit: int, offset: int) -> list[LoginHistory]:
        result = await self._session.scalars(
            select(LoginHistory)
            .where(LoginHistory.user_id == user_id)
            .order_by(LoginHistory.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result)


class EmailVerificationTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, token: EmailVerificationToken) -> EmailVerificationToken:
        self._session.add(token)
        await self._session.flush()
        return token

    async def get_by_hash(self, token_hash: str) -> EmailVerificationToken | None:
        return await self._session.scalar(
            select(EmailVerificationToken).where(EmailVerificationToken.token_hash == token_hash)
        )

    async def consume(self, token: EmailVerificationToken) -> None:
        token.consumed_at = datetime.now(UTC)
        await self._session.flush()


class PasswordResetTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, token: PasswordResetToken) -> PasswordResetToken:
        self._session.add(token)
        await self._session.flush()
        return token

    async def get_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        return await self._session.scalar(
            select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
        )

    async def consume(self, token: PasswordResetToken) -> None:
        token.consumed_at = datetime.now(UTC)
        await self._session.flush()


class PasswordHistoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user_id: UUID, password_hash: str) -> PasswordHistory:
        history = PasswordHistory(user_id=user_id, password_hash=password_hash)
        self._session.add(history)
        await self._session.flush()
        return history

    async def list_recent_hashes(self, user_id: UUID, limit: int) -> list[str]:
        result = await self._session.scalars(
            select(PasswordHistory.password_hash)
            .where(PasswordHistory.user_id == user_id)
            .order_by(PasswordHistory.created_at.desc())
            .limit(limit)
        )
        return list(result)
