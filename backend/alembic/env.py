"""
LingoFlow — Alembic Environment Configuration

This file configures Alembic for async SQLAlchemy migrations.
It imports all models to ensure they are registered with the metadata
before autogenerate is run.
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from app.core.config import get_settings

# Import ALL models here so Alembic can detect schema changes
# fmt: off
from app.domains.auth.models import (  # noqa: F401
    EmailVerificationToken,
    LoginHistory,
    PasswordHistory,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
    UserProfile,
    UserRole,
    UserSession,
)
from app.domains.vocabulary.models import Vocabulary  # noqa: F401
from app.infrastructure.database.base import Base

# Additional models will be imported as they are created
# fmt: on

settings = get_settings()

# Alembic Config object
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Target metadata for autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (generates SQL, doesn't connect)."""
    context.configure(
        url=str(settings.database_url),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode (connects to real database)."""
    engine = create_async_engine(str(settings.database_url), echo=False)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
