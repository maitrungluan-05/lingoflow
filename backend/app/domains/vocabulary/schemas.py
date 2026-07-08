"""Pydantic schemas for vocabulary APIs."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

_ALLOWED_LEVELS = frozenset({"beginner", "intermediate", "advanced"})


class VocabularyCreateRequest(BaseModel):
    word: str = Field(min_length=1, max_length=120)
    phonetic: str | None = Field(default=None, max_length=120)
    meaning: str = Field(min_length=1, max_length=2000)
    example: str | None = Field(default=None, max_length=2000)
    level: str = Field(min_length=1, max_length=20)

    @field_validator("word", "phonetic", "meaning", "example", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip()
            return normalized or None
        return value

    @field_validator("level")
    @classmethod
    def validate_level(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in _ALLOWED_LEVELS:
            raise ValueError("Level must be beginner, intermediate, or advanced")
        return normalized


class VocabularyUpdateRequest(BaseModel):
    word: str | None = Field(default=None, min_length=1, max_length=120)
    phonetic: str | None = Field(default=None, max_length=120)
    meaning: str | None = Field(default=None, min_length=1, max_length=2000)
    example: str | None = Field(default=None, max_length=2000)
    level: str | None = Field(default=None, min_length=1, max_length=20)

    @field_validator("word", "phonetic", "meaning", "example", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip()
            return normalized or None
        return value

    @field_validator("level")
    @classmethod
    def validate_level(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if normalized not in _ALLOWED_LEVELS:
            raise ValueError("Level must be beginner, intermediate, or advanced")
        return normalized


class VocabularyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    word: str
    phonetic: str | None
    meaning: str
    example: str | None
    level: str
    created_at: datetime
    updated_at: datetime
