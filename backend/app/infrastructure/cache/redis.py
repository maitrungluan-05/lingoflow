"""
LingoFlow — Redis Connection Pool

Provides a shared async Redis connection pool. The pool is initialized
once at application startup and closed at shutdown.

All Redis key patterns are defined in keys.py — never hardcode Redis keys
in business logic.
"""


from collections.abc import AsyncGenerator

import structlog
from redis.asyncio import ConnectionPool, Redis
from redis.asyncio.client import Redis as AsyncRedis

from app.core.config import get_settings

log = structlog.get_logger(__name__)
settings = get_settings()

# Module-level pool — initialized once at startup
_pool: ConnectionPool | None = None
_client: AsyncRedis | None = None


async def get_redis_pool() -> ConnectionPool:
    """Initialize and return the Redis connection pool."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool.from_url(
            str(settings.redis_url),
            max_connections=20,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True,
        )
        log.info("lingoflow.redis.pool_created", max_connections=20)
    return _pool


async def close_redis_pool() -> None:
    """Close the Redis connection pool at shutdown."""
    global _pool, _client
    if _pool is not None:
        await _pool.disconnect()
        _pool = None
        _client = None
        log.info("lingoflow.redis.pool_closed")


async def get_redis() -> AsyncGenerator[AsyncRedis]:
    """
    FastAPI dependency that provides a Redis client per request.
    
    Usage:
        async def my_endpoint(redis: Redis = Depends(get_redis)):
            await redis.set("key", "value")
    """
    pool = await get_redis_pool()
    client = Redis(connection_pool=pool)
    try:
        yield client
    finally:
        await client.aclose()


# Type alias for injection hints
RedisClient = AsyncRedis


# ── Standalone Redis helper (for use outside request context) ─────────────────

async def get_redis_client() -> AsyncRedis:
    """
    Get a Redis client outside of the FastAPI request cycle.
    Used in ARQ workers and startup code.
    """
    pool = await get_redis_pool()
    return Redis(connection_pool=pool)


