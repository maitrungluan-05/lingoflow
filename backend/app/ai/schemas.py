"""
LingoFlow — AI System Schemas

Pydantic models for the AI layer. These are internal to the AI system
and never exposed directly as API response schemas.
"""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TaskType(StrEnum):
    """
    The type of AI task being performed.
    The AIRouter uses this to select the appropriate provider.
    
    Never add a new task type without also updating:
    1. AIRouter._task_to_provider_name
    2. BaseAIProvider.supported_tasks on the relevant provider
    3. prompt_templates (add a new template)
    """
    GRAMMAR_CORRECTION = "grammar_correction"
    VOCABULARY_BUILDER = "vocabulary_builder"
    CONVERSATION_EN = "conversation_en"
    CONVERSATION_ZH = "conversation_zh"
    CONVERSATION_JA = "conversation_ja"
    CONVERSATION_KO = "conversation_ko"
    ROLEPLAY = "roleplay"
    SUMMARY = "summary"
    INTENT_DETECTION = "intent_detection"
    MEMORY_COMPRESSION = "memory_compression"


class Message(BaseModel):
    """A single message in the conversation history."""
    role: str           # "system" | "user" | "assistant"
    content: str


class AIRequest(BaseModel):
    """
    The unified request object passed to all AI providers.
    Providers must handle this regardless of their underlying API format.
    """
    task_type: TaskType
    messages: list[Message]
    model_override: str | None = None   # Explicit model name (used by router)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=1, le=16384)
    stream: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)  # Pass-through context


class AIResponse(BaseModel):
    """
    Unified response from all AI providers.
    """
    content: str
    model_used: str
    provider_name: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class TurnIntent(BaseModel):
    """
    Result of intent detection on a user turn.
    The AIRouter uses this to decide which provider chain to invoke.
    """
    needs_grammar_correction: bool = False
    needs_vocabulary_extraction: bool = False
    detected_language: str = "en"
    error_categories: list[str] = Field(default_factory=list)
    primary_task: TaskType = TaskType.CONVERSATION_EN
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class GrammarCorrection(BaseModel):
    """A single grammar correction extracted from AI response."""
    original: str
    corrected: str
    explanation: str
    error_category: str    # 'tense', 'article', 'preposition', 'subject_verb', etc.


class VocabularyExtraction(BaseModel):
    """A vocabulary word extracted from the AI conversation."""
    word: str
    definition: str
    example: str
    difficulty: str = "intermediate"    # beginner / intermediate / advanced


class TurnAnalysis(BaseModel):
    """
    Complete analysis of a single user turn.
    Produced after the AI response is fully received.
    """
    grammar_corrections: list[GrammarCorrection] = Field(default_factory=list)
    vocabulary_words: list[VocabularyExtraction] = Field(default_factory=list)
    fluency_contribution: float = Field(default=0.0, ge=0.0, le=100.0)
    has_errors: bool = False
