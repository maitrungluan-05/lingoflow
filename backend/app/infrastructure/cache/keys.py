"""
LingoFlow — Redis Key Definitions

ALL Redis keys are defined here. No other file may construct a Redis key
using string formatting directly. This is the single source of truth for
the Redis key schema.

Format: {namespace}:{entity}:{identifier}[:{qualifier}]
"""

from uuid import UUID


class RedisKeys:
    """
    Namespace class for all Redis key patterns.
    
    Every method documents:
    - Purpose
    - TTL (informational — enforcement is in the service)
    - Value format
    """

    # ── Authentication ────────────────────────────────────────────────────────

    @staticmethod
    def refresh_token(user_id: UUID) -> str:
        """
        Purpose: Store refresh token hash for server-side invalidation
        TTL: 7 days (jwt_refresh_token_expire_days)
        Value: SHA-256 hash of the refresh token string
        """
        return f"auth:refresh:{user_id}"

    @staticmethod
    def login_attempts(email: str) -> str:
        """
        Purpose: Count failed login attempts for account lockout
        TTL: 15 minutes (account_lockout_minutes)
        Value: Integer counter
        """
        return f"auth:attempts:{email}"

    @staticmethod
    def account_lockout(email: str) -> str:
        """
        Purpose: Flag indicating account is locked
        TTL: 15 minutes
        Value: "1"
        """
        return f"auth:lockout:{email}"

    @staticmethod
    def idempotency_key(key: str) -> str:
        """
        Purpose: Store response for idempotent requests (turn submission)
        TTL: 24 hours
        Value: JSON-serialized response
        """
        return f"idempotency:{key}"

    # ── Conversation Sessions ─────────────────────────────────────────────────

    @staticmethod
    def session_context(session_id: UUID) -> str:
        """
        Purpose: Conversation history (short-term AI memory)
        TTL: 2 hours sliding
        Value: JSON list of turn dicts
        """
        return f"session:{session_id}:context"

    @staticmethod
    def session_meta(session_id: UUID) -> str:
        """
        Purpose: Session metadata (user_id, model, scenario, start_time)
        TTL: 2 hours sliding
        Value: JSON dict
        """
        return f"session:{session_id}:meta"

    # ── AI & Prompts ──────────────────────────────────────────────────────────

    @staticmethod
    def prompt_template(task_type: str, language: str) -> str:
        """
        Purpose: Cache active prompt template for a task+language combo
        TTL: 1 hour
        Value: JSON dict with template content + version
        """
        return f"prompt:{task_type}:{language}"

    @staticmethod
    def token_budget(user_id: UUID, date_str: str) -> str:
        """
        Purpose: Track daily token usage per user
        TTL: Until end of day
        Value: Integer (tokens used today)
        """
        return f"budget:{user_id}:{date_str}"

    # ── Voice Cache ───────────────────────────────────────────────────────────

    @staticmethod
    def voice_cache(content_hash: str) -> str:
        """
        Purpose: Cache TTS audio URL to avoid re-generation
        TTL: 24 hours
        Value: Supabase Storage URL string
        """
        return f"voice:{content_hash}"

    # ── User / Subscription ───────────────────────────────────────────────────

    @staticmethod
    def user_subscription(user_id: UUID) -> str:
        """
        Purpose: Cache subscription tier and status for hot-path checks
        TTL: 5 minutes
        Value: JSON dict {tier, status, daily_sessions_used}
        """
        return f"user:{user_id}:sub"

    @staticmethod
    def daily_session_count(user_id: UUID, date_str: str) -> str:
        """
        Purpose: Count sessions started today (for free tier enforcement)
        TTL: Until end of day
        Value: Integer counter
        """
        return f"user:{user_id}:sessions:{date_str}"

    # ── Rate Limiting ─────────────────────────────────────────────────────────

    @staticmethod
    def rate_limit_user(user_id: UUID, endpoint: str) -> str:
        """
        Purpose: Per-user per-endpoint rate limit counter
        TTL: 1 minute
        Value: Integer counter
        """
        return f"rate:user:{user_id}:{endpoint}"

    @staticmethod
    def rate_limit_ip(ip: str, endpoint: str) -> str:
        """
        Purpose: Per-IP per-endpoint rate limit counter (for auth endpoints)
        TTL: 1 minute
        Value: Integer counter
        """
        return f"rate:ip:{ip}:{endpoint}"

    # ── Analytics (ephemeral aggregates) ─────────────────────────────────────

    @staticmethod
    def daily_stats(user_id: UUID, date_str: str) -> str:
        """
        Purpose: Aggregate daily stats before DB write (batched)
        TTL: Until midnight + 1 hour
        Value: JSON dict
        """
        return f"stats:{user_id}:{date_str}"
