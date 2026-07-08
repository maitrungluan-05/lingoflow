"""
LingoFlow — Domain Events

All domain events are defined here. Events are immutable Pydantic models.
They represent facts that have already happened in the domain.

Naming convention: PastTense (UserRegistered, SessionCompleted, TurnProcessed)
"""

from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DomainEvent(BaseModel):
    """Base class for all domain events."""

    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    model_config = {"frozen": True}  # Events are immutable


# ── Auth Events ───────────────────────────────────────────────────────────────

class UserRegistered(DomainEvent):
    user_id: UUID
    email: str
    display_name: str


class UserEmailVerified(DomainEvent):
    user_id: UUID
    email: str


class UserPasswordReset(DomainEvent):
    user_id: UUID


# ── Conversation Events ───────────────────────────────────────────────────────

class SessionStarted(DomainEvent):
    session_id: UUID
    user_id: UUID
    scenario_id: UUID | None
    language: str
    duration_target: int


class TurnProcessed(DomainEvent):
    turn_id: UUID
    session_id: UUID
    user_id: UUID
    has_grammar_errors: bool
    error_categories: list[str]
    vocabulary_words: list[str]
    ai_cost_usd: float
    tokens_used: int


class SessionCompleted(DomainEvent):
    session_id: UUID
    user_id: UUID
    language: str
    turn_count: int
    duration_actual: int       # minutes
    fluency_score: float
    grammar_score: float
    vocabulary_score: float
    ai_cost_usd: float
    vocabulary_words: list[str]
    grammar_errors: list[dict]  # [{original, corrected, category, explanation}]


class SessionAbandoned(DomainEvent):
    session_id: UUID
    user_id: UUID
    turn_count: int
    duration_actual: int


# ── Vocabulary Events ─────────────────────────────────────────────────────────

class VocabularyWordAdded(DomainEvent):
    vocab_id: UUID
    user_id: UUID
    word: str
    language: str


class VocabularyReviewCompleted(DomainEvent):
    vocab_id: UUID
    user_id: UUID
    quality: int               # SM-2 quality rating 0-5
    next_review_at: datetime


# ── Progress Events ───────────────────────────────────────────────────────────

class StreakUpdated(DomainEvent):
    user_id: UUID
    new_streak: int
    previous_streak: int
    streak_broken: bool


class XPEarned(DomainEvent):
    user_id: UUID
    amount: int
    reason: str
    new_total: int


class AchievementUnlocked(DomainEvent):
    user_id: UUID
    achievement_id: UUID
    achievement_slug: str
    achievement_title: str
