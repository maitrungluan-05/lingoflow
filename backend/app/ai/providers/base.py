"""
LingoFlow — AI Provider Base Interface

All AI providers MUST implement this abstract class.
The AIRouter never calls provider concrete classes directly —
it always uses this interface.

This ensures:
1. Providers are interchangeable without calling code changes
2. New providers can be added by implementing this class alone
3. Testing can use mock providers implementing this interface
"""

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from typing import Any

from app.ai.schemas import AIRequest, AIResponse, TaskType


class BaseAIProvider(ABC):
    """
    Abstract base class for all AI text completion providers.
    
    Implementors:
    - GPTOss120BProvider (grammar correction)
    - GPTOss20BProvider (vocabulary)
    - Qwen3Provider (Chinese)
    - LlamaProvider (roleplay)
    - CompoundMiniProvider (summaries)
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique provider identifier (e.g., 'gpt-oss-120b')."""

    @property
    @abstractmethod
    def supported_tasks(self) -> set[TaskType]:
        """Set of task types this provider handles."""

    @property
    @abstractmethod
    def supports_streaming(self) -> bool:
        """Whether this provider supports token streaming."""

    @property
    @abstractmethod
    def max_context_tokens(self) -> int:
        """Maximum context window in tokens."""

    @abstractmethod
    async def complete(self, request: AIRequest) -> AIResponse:
        """
        Generate a complete text response (non-streaming).
        Should be used for: summaries, corrections, classification.
        """

    @abstractmethod
    async def stream(self, request: AIRequest) -> AsyncGenerator[str]:
        """
        Stream a text response token by token.
        Should be used for: conversation turns (real-time feel).
        """

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check if the provider is reachable and responding.
        Returns True if healthy, False if degraded/down.
        """

    def estimate_cost_usd(self, input_tokens: int, output_tokens: int) -> float:
        """
        Estimate cost in USD for a completion.
        Override in each provider with actual pricing.
        Default: $0 (stub/unknown).
        """
        return 0.0


class BaseTTSProvider(ABC):
    """Abstract base class for Text-to-Speech providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique TTS provider identifier."""

    @abstractmethod
    async def synthesize(self, text: str, voice_id: str, speed: float = 1.0) -> bytes:
        """
        Convert text to audio bytes (MP3 format).
        Returns raw audio bytes — caller handles storage/caching.
        """

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the TTS provider is reachable."""


class BaseSTTProvider(ABC):
    """Abstract base class for Speech-to-Text providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique STT provider identifier."""

    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, language: str = "en") -> "STTResult":
        """
        Convert audio bytes to text transcript.
        Returns STTResult with transcript and confidence score.
        """

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the STT provider is reachable."""


class STTResult:
    """Result from a speech-to-text transcription."""

    def __init__(
        self,
        transcript: str,
        confidence: float,
        detected_language: str | None = None,
        words: list[dict[str, Any]] | None = None,
    ) -> None:
        self.transcript = transcript
        self.confidence = confidence
        self.detected_language = detected_language
        self.words = words or []
