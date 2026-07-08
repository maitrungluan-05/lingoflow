"""Vocabulary ORM models."""

from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domains.auth.models import User
from app.infrastructure.database.base import Base, TimestampMixin


class Vocabulary(Base, TimestampMixin):
    """A user-owned vocabulary entry."""

    __tablename__ = "vocabulary"
    __table_args__ = (
        Index("ix_vocabulary_user_created", "user_id", "created_at"),
        Index("ix_vocabulary_user_level", "user_id", "level"),
        Index("ix_vocabulary_user_word", "user_id", "word"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    word: Mapped[str] = mapped_column(String(120), nullable=False)
    phonetic: Mapped[str | None] = mapped_column(String(120), nullable=True)
    meaning: Mapped[str] = mapped_column(Text, nullable=False)
    example: Mapped[str | None] = mapped_column(Text, nullable=True)
    level: Mapped[str] = mapped_column(String(20), nullable=False)

    user: Mapped[User] = relationship(lazy="selectin")
