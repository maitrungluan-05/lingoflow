"""
LingoFlow — Application Configuration

All configuration is loaded from environment variables via Pydantic Settings.
This module validates ALL required settings at startup — if a required env var
is missing or malformed, the application will refuse to start immediately.

Never import settings directly. Always use `get_settings()` which is cached
via `@lru_cache` to avoid repeated env reads.
"""

from functools import lru_cache
from typing import TYPE_CHECKING, Literal

from pydantic import (
    PostgresDsn,
    RedisDsn,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Unified application settings.
    All fields are type-validated at startup. Sensitive fields use SecretStr
    to prevent accidental logging.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    if TYPE_CHECKING:
        def __init__(self) -> None: ...

    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "LingoFlow API"
    app_version: str = "1.0.0"
    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    debug: bool = False

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: PostgresDsn
    database_pool_size: int = 10
    database_max_overflow: int = 20
    database_pool_timeout: int = 30

    # ── Redis ────────────────────────────────────────────────────────────────
    redis_url: RedisDsn

    # ── Security ─────────────────────────────────────────────────────────────
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7
    jwt_issuer: str = "lingoflow-api"
    jwt_audience: str = "lingoflow-clients"
    jwt_key_id: str = "default"
    email_verification_token_expire_hours: int = 24
    password_reset_token_expire_minutes: int = 30
    refresh_token_cookie_name: str = "lingoflow_refresh_token"
    refresh_token_cookie_secure: bool = False
    refresh_token_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    refresh_token_cookie_path: str = "/api/v1/auth"
    csrf_cookie_name: str = "lingoflow_csrf_token"
    csrf_header_name: str = "X-CSRF-Token"
    csrf_cookie_secure: bool = False
    csrf_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    csrf_cookie_path: str = "/api/v1/auth"
    password_min_length: int = 8
    password_history_limit: int = 5
    max_active_sessions_per_user: int = 10
    frontend_verify_email_url: str = "http://localhost:5173/verify-email"
    frontend_reset_password_url: str = "http://localhost:5173/reset-password"

    # ── CORS ─────────────────────────────────────────────────────────────────
    cors_allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:4173",
    ]

    # ── AI Providers (all pluggable via env) ─────────────────────────────────
    # Primary model endpoints — set these when you have your provider details
    ai_primary_base_url: str = ""
    ai_primary_api_key: SecretStr = SecretStr("")
    ai_model_grammar: str = "gpt-oss-120b"  # Grammar correction
    ai_model_vocabulary: str = "gpt-oss-20b"  # Vocabulary builder
    ai_model_roleplay: str = "llama-3.3-70b"  # Roleplay scenarios
    ai_model_summary: str = "compound-mini"  # Session summaries
    ai_model_chinese: str = "qwen3-72b"  # Chinese conversations

    # Per-provider overrides (optional — falls back to primary if not set)
    ai_qwen_base_url: str = ""
    ai_qwen_api_key: SecretStr = SecretStr("")
    ai_llama_base_url: str = ""
    ai_llama_api_key: SecretStr = SecretStr("")

    # ── Voice / STT / TTS ────────────────────────────────────────────────────
    stt_provider: Literal["whisper", "assemblyai", "google", "stub"] = "stub"
    stt_api_key: SecretStr = SecretStr("")
    stt_base_url: str = ""

    tts_provider: Literal["elevenlabs", "openai", "google", "azure", "stub"] = "stub"
    tts_api_key: SecretStr = SecretStr("")
    tts_voice_id: str = "default"
    tts_base_url: str = ""

    # ── Email (Resend) ────────────────────────────────────────────────────────
    resend_api_key: SecretStr = SecretStr("")
    email_from_address: str = "noreply@lingoflow.app"
    email_from_name: str = "LingoFlow"

    # ── Supabase Storage ─────────────────────────────────────────────────────
    supabase_url: str = ""
    supabase_service_key: SecretStr = SecretStr("")
    supabase_bucket_avatars: str = "avatars"
    supabase_bucket_voice: str = "voice-cache"
    supabase_bucket_exports: str = "session-exports"

    # ── Rate Limiting (requests per minute) ──────────────────────────────────
    rate_limit_auth_login: int = 10
    rate_limit_auth_register: int = 5
    rate_limit_turn_free: int = 10
    rate_limit_turn_pro: int = 60
    rate_limit_default: int = 200

    # ── Token Budget (tokens per day) ────────────────────────────────────────
    token_budget_free_daily: int = 10_000
    token_budget_pro_daily: int = 200_000

    # ── Account Security ─────────────────────────────────────────────────────
    max_login_attempts: int = 5
    account_lockout_minutes: int = 15

    # ── Pagination ───────────────────────────────────────────────────────────
    default_page_size: int = 20
    max_page_size: int = 100

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret_strength(cls, v: SecretStr) -> SecretStr:
        secret = v.get_secret_value()
        if secret and len(secret) < 32:
            raise ValueError(
                "JWT secret must be at least 32 characters long. "
                'Generate one with: python -c "import secrets; print(secrets.token_hex(32))"'
            )
        return v

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.environment == "production":
            if not self.resend_api_key.get_secret_value():
                raise ValueError("RESEND_API_KEY is required in production")
            if not self.supabase_url:
                raise ValueError("SUPABASE_URL is required in production")
            if not self.supabase_service_key.get_secret_value():
                raise ValueError("SUPABASE_SERVICE_KEY is required in production")
            if self.debug:
                raise ValueError("DEBUG must be False in production")
            if not self.refresh_token_cookie_secure:
                raise ValueError("REFRESH_TOKEN_COOKIE_SECURE must be true in production")
            if not self.csrf_cookie_secure:
                raise ValueError("CSRF_COOKIE_SECURE must be true in production")
            if any(
                "localhost" in origin or "127.0.0.1" in origin
                for origin in self.cors_allowed_origins
            ):
                raise ValueError("Localhost CORS origins are not allowed in production")
            if not self.jwt_issuer:
                raise ValueError("JWT_ISSUER is required in production")
            if not self.jwt_audience:
                raise ValueError("JWT_AUDIENCE is required in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """
    Returns the cached settings singleton.
    Use this everywhere instead of importing Settings directly.
    """
    return Settings()
