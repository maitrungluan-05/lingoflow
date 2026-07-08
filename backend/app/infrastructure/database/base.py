"""
LingoFlow — SQLAlchemy Declarative Base + Model Mixins

All ORM models inherit from Base. The TimestampMixin and SoftDeleteMixin
provide consistent column definitions without duplication.
"""

from datetime import UTC, datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    Application-wide SQLAlchemy declarative base.
    All ORM models must inherit from this class.
    """
    pass


class TimestampMixin:
    """
    Adds created_at and updated_at columns to any model.
    updated_at is maintained by a PostgreSQL trigger (see migration).
    """
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
        index=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class SoftDeleteMixin:
    """
    Adds soft delete support via deleted_at column.
    Records with deleted_at IS NOT NULL are considered deleted.
    Application-level filtering is required — no automatic exclusion.
    """
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
