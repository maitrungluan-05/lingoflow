"""
LingoFlow — Security Utilities

Handles password hashing, JWT token creation/validation, secure opaque token
creation, CSRF token helpers, and deterministic token hashing.
"""

from base64 import b64decode, b64encode
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import pbkdf2_hmac, sha256
from secrets import compare_digest, token_bytes, token_urlsafe
from typing import Any
from uuid import UUID, uuid4

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

_legacy_pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,
)

PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"
PASSWORD_HASH_ITERATIONS = 600_000
PASSWORD_SALT_BYTES = 16

ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"
OPAQUE_TOKEN_BYTES = 32
CSRF_TOKEN_BYTES = 32


@dataclass(frozen=True, slots=True)
class TokenData:
    """JWT plus metadata needed for persistence and API responses."""

    token: str
    jti: UUID
    subject: UUID
    token_type: str
    issued_at: datetime
    expires_at: datetime


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256."""
    salt = token_bytes(PASSWORD_SALT_BYTES)
    digest = pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    return "$".join(
        (
            PASSWORD_HASH_ALGORITHM,
            str(PASSWORD_HASH_ITERATIONS),
            b64encode(salt).decode("ascii"),
            b64encode(digest).decode("ascii"),
        )
    )


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against supported password hash formats."""
    if hashed_password.startswith(f"{PASSWORD_HASH_ALGORITHM}$"):
        try:
            _, iterations, salt, expected = hashed_password.split("$", 3)
            digest = pbkdf2_hmac(
                "sha256",
                plain_password.encode("utf-8"),
                b64decode(salt.encode("ascii")),
                int(iterations),
            )
            return compare_digest(b64encode(digest).decode("ascii"), expected)
        except (ValueError, TypeError):
            return False
    try:
        return _legacy_pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False


def hash_token(raw_token: str) -> str:
    """Return a deterministic SHA-256 hash for storing tokens."""
    return sha256(raw_token.encode("utf-8")).hexdigest()


def verify_token_hash(raw_token: str, token_hash: str) -> bool:
    """Constant-time comparison for a raw token and stored hash."""
    return compare_digest(hash_token(raw_token), token_hash)


def generate_opaque_token() -> str:
    """Generate a URL-safe random token for email verification/reset flows."""
    return token_urlsafe(OPAQUE_TOKEN_BYTES)


def generate_csrf_token() -> str:
    """Generate a URL-safe random CSRF token for double-submit protection."""
    return token_urlsafe(CSRF_TOKEN_BYTES)


def _create_token_data(
    subject: UUID,
    token_type: str,
    expires_delta: timedelta,
    session_id: UUID | None,
    credential_version: int,
    session_version: int,
    email_verified: bool,
    roles: list[str] | None = None,
) -> TokenData:
    settings = get_settings()
    now = datetime.now(UTC)
    expires_at = now + expires_delta
    jti = uuid4()
    payload: dict[str, Any] = {
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "sub": str(subject),
        "type": token_type,
        "jti": str(jti),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "credential_version": credential_version,
        "session_version": session_version,
        "email_verified": email_verified,
    }
    if session_id is not None:
        payload["sid"] = str(session_id)
    if roles is not None:
        payload["roles"] = roles

    encoded = jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
        headers={"kid": settings.jwt_key_id},
    )
    return TokenData(
        token=encoded,
        jti=jti,
        subject=subject,
        token_type=token_type,
        issued_at=now,
        expires_at=expires_at,
    )


def create_access_token_data(
    user_id: UUID,
    roles: list[str] | None = None,
    session_id: UUID | None = None,
    credential_version: int = 1,
    session_version: int = 1,
    email_verified: bool = False,
) -> TokenData:
    """Create a short-lived access token with hardened claims."""
    settings = get_settings()
    return _create_token_data(
        subject=user_id,
        token_type=ACCESS_TOKEN_TYPE,
        expires_delta=timedelta(minutes=settings.jwt_access_token_expire_minutes),
        session_id=session_id,
        credential_version=credential_version,
        session_version=session_version,
        email_verified=email_verified,
        roles=roles or [],
    )


def create_refresh_token_data(
    user_id: UUID,
    session_id: UUID,
    credential_version: int = 1,
    session_version: int = 1,
    email_verified: bool = False,
) -> TokenData:
    """Create a long-lived refresh token bound to a server-side session."""
    settings = get_settings()
    return _create_token_data(
        subject=user_id,
        token_type=REFRESH_TOKEN_TYPE,
        expires_delta=timedelta(days=settings.jwt_refresh_token_expire_days),
        session_id=session_id,
        credential_version=credential_version,
        session_version=session_version,
        email_verified=email_verified,
    )


def create_access_token(user_id: UUID, is_admin: bool = False) -> str:
    """Backward-compatible access-token helper."""
    roles = ["admin"] if is_admin else ["user"]
    return create_access_token_data(user_id, roles).token


def create_refresh_token(user_id: UUID) -> str:
    """Backward-compatible refresh-token helper for legacy callers."""
    return create_refresh_token_data(user_id, uuid4()).token


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT token's required claims, issuer, and audience."""
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
    )
    _validate_required_claims(payload)
    return payload


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode an access token and validate its type."""
    payload = decode_token(token)
    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise JWTError("Token type mismatch: expected access token")
    return payload


def decode_refresh_token(token: str) -> dict[str, Any]:
    """Decode a refresh token and validate its type."""
    payload = decode_token(token)
    if payload.get("type") != REFRESH_TOKEN_TYPE:
        raise JWTError("Token type mismatch: expected refresh token")
    if not payload.get("sid"):
        raise JWTError("Refresh token missing session id")
    return payload


def get_subject(payload: dict[str, Any]) -> UUID:
    """Extract and validate the UUID subject from a decoded JWT payload."""
    try:
        return UUID(str(payload["sub"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise JWTError("Invalid token subject") from exc


def get_jti(payload: dict[str, Any]) -> UUID:
    """Extract and validate the UUID JTI from a decoded JWT payload."""
    try:
        return UUID(str(payload["jti"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise JWTError("Invalid token jti") from exc


def get_session_id(payload: dict[str, Any]) -> UUID:
    """Extract and validate the UUID session id from a refresh/access payload."""
    try:
        return UUID(str(payload["sid"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise JWTError("Invalid token session id") from exc


def get_int_claim(payload: dict[str, Any], claim: str) -> int:
    """Extract and validate an integer claim."""
    try:
        return int(payload[claim])
    except (KeyError, TypeError, ValueError) as exc:
        raise JWTError(f"Invalid token {claim}") from exc


def _validate_required_claims(payload: dict[str, Any]) -> None:
    required = (
        "iss",
        "aud",
        "sub",
        "type",
        "jti",
        "iat",
        "exp",
        "credential_version",
        "session_version",
        "email_verified",
    )
    missing = [claim for claim in required if claim not in payload]
    if missing:
        raise JWTError(f"Token missing required claims: {', '.join(missing)}")
    get_subject(payload)
    get_jti(payload)
    get_int_claim(payload, "credential_version")
    get_int_claim(payload, "session_version")
