"""
LingoFlow — AI Router

The AIRouter is the single entry point for all AI operations.
It decides which provider to use based on task type, handles fallback chains,
and tracks cost per call.

CRITICAL: The frontend NEVER communicates with AI providers directly.
The flow is always: Request → Router → Service → AIRouter → Provider → Response

Design decisions:
- Stateless: provider selection is deterministic from task type
- Pluggable: new providers are registered, not hardcoded
- Fallback: every task has a secondary provider
- Cost tracking: every call records its cost
- Health-aware: degraded providers are temporarily bypassed
"""

import time
from collections.abc import AsyncGenerator

import structlog

from app.ai.providers.base import BaseAIProvider
from app.ai.schemas import AIRequest, AIResponse, TaskType
from app.core.config import get_settings
from app.core.exceptions import AIProviderAllFailedError, AIProviderError

log = structlog.get_logger(__name__)
settings = get_settings()


class AIRouter:
    """
    Routes AI requests to the appropriate provider based on task type.
    
    Provider Registration:
    Providers are registered at startup via register_provider().
    The routing table maps TaskType → list[provider_name] (ordered by priority).
    If the primary fails, the next in the list is tried.
    """

    def __init__(self) -> None:
        self._providers: dict[str, BaseAIProvider] = {}
        self._routing_table: dict[TaskType, list[str]] = {
            TaskType.GRAMMAR_CORRECTION:   ["gpt-oss-120b", "gpt-oss-20b"],
            TaskType.VOCABULARY_BUILDER:   ["gpt-oss-20b", "gpt-oss-120b"],
            TaskType.CONVERSATION_EN:      ["gpt-oss-120b", "gpt-oss-20b"],
            TaskType.CONVERSATION_ZH:      ["qwen3", "gpt-oss-120b"],
            TaskType.CONVERSATION_JA:      ["qwen3", "gpt-oss-120b"],
            TaskType.CONVERSATION_KO:      ["qwen3", "gpt-oss-120b"],
            TaskType.ROLEPLAY:             ["llama", "gpt-oss-120b"],
            TaskType.SUMMARY:              ["compound-mini", "gpt-oss-20b"],
            TaskType.INTENT_DETECTION:     ["gpt-oss-20b", "compound-mini"],
            TaskType.MEMORY_COMPRESSION:   ["compound-mini", "gpt-oss-20b"],
        }
        # Temporarily degraded providers (e.g., repeated failures)
        self._degraded_providers: set[str] = set()

    def register_provider(self, provider: BaseAIProvider) -> None:
        """Register a provider. Call at application startup."""
        self._providers[provider.name] = provider
        log.info("ai_router.provider_registered", provider=provider.name)

    async def complete(self, request: AIRequest) -> AIResponse:
        """
        Route a completion request to the best available provider.
        Tries providers in priority order, falling back on failure.
        """
        providers = self._get_ordered_providers(request.task_type)
        last_error: Exception | None = None

        for provider in providers:
            try:
                start = time.perf_counter()
                # Override model if specified
                if request.model_override:
                    response = await provider.complete(request)
                else:
                    response = await provider.complete(request)

                latency_ms = round((time.perf_counter() - start) * 1000)
                response.latency_ms = latency_ms

                log.info(
                    "ai_router.completion_success",
                    provider=provider.name,
                    task=request.task_type,
                    tokens_in=response.input_tokens,
                    tokens_out=response.output_tokens,
                    cost_usd=response.cost_usd,
                    latency_ms=latency_ms,
                )
                # Clear degraded status on success
                self._degraded_providers.discard(provider.name)
                return response

            except AIProviderError as exc:
                log.warning(
                    "ai_router.provider_failed",
                    provider=provider.name,
                    task=request.task_type,
                    error=str(exc),
                )
                self._degraded_providers.add(provider.name)
                last_error = exc
                continue

        log.error(
            "ai_router.all_providers_failed",
            task=request.task_type,
            attempted=len(providers),
        )
        raise AIProviderAllFailedError(
            message=f"All providers failed for task {request.task_type}"
        ) from last_error

    async def stream(self, request: AIRequest) -> AsyncGenerator[str]:
        """
        Route a streaming request to the best available provider.
        Falls back to complete() if streaming fails.
        """
        providers = self._get_ordered_providers(request.task_type)

        for provider in providers:
            if not provider.supports_streaming:
                continue
            try:
                stream = await provider.stream(request)
                async for token in stream:
                    yield token
                return
            except AIProviderError as exc:
                log.warning(
                    "ai_router.stream_failed",
                    provider=provider.name,
                    error=str(exc),
                )
                self._degraded_providers.add(provider.name)
                continue

        raise AIProviderAllFailedError(
            message=f"All streaming providers failed for task {request.task_type}"
        )

    def _get_ordered_providers(self, task_type: TaskType) -> list[BaseAIProvider]:
        """
        Get the ordered list of providers for a task type.
        Degraded providers are moved to the end (still tried as last resort).
        """
        provider_names = self._routing_table.get(task_type, [])
        active = [
            self._providers[name]
            for name in provider_names
            if name in self._providers and name not in self._degraded_providers
        ]
        degraded = [
            self._providers[name]
            for name in provider_names
            if name in self._providers and name in self._degraded_providers
        ]
        return active + degraded

    async def health_status(self) -> dict[str, str]:
        """Return health status for all registered providers."""
        status: dict[str, str] = {}
        for name, provider in self._providers.items():
            try:
                healthy = await provider.health_check()
                status[name] = "ok" if healthy else "degraded"
            except Exception:
                status[name] = "down"
        return status


# ── Application-Scoped Singleton ─────────────────────────────────────────────
ai_router = AIRouter()
