"""create vocabulary table

Revision ID: 0002_vocabulary
Revises: 0001_auth_identity
Create Date: 2026-07-08 09:13:30.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_vocabulary"
down_revision: str | None = "0001_auth_identity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "vocabulary",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("word", sa.String(length=120), nullable=False),
        sa.Column("phonetic", sa.String(length=120), nullable=True),
        sa.Column("meaning", sa.Text(), nullable=False),
        sa.Column("example", sa.Text(), nullable=True),
        sa.Column("level", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_vocabulary_user_created", "vocabulary", ["user_id", "created_at"])
    op.create_index("ix_vocabulary_user_level", "vocabulary", ["user_id", "level"])
    op.create_index("ix_vocabulary_user_word", "vocabulary", ["user_id", "word"])


def downgrade() -> None:
    op.drop_index("ix_vocabulary_user_word", table_name="vocabulary")
    op.drop_index("ix_vocabulary_user_level", table_name="vocabulary")
    op.drop_index("ix_vocabulary_user_created", table_name="vocabulary")
    op.drop_table("vocabulary")
