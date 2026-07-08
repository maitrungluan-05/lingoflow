"""
LingoFlow — Domain Event Bus

In-process async event bus for decoupled domain communication.
Publishers raise events; subscribers handle them. Neither knows about the other.

This is intentionally simple and in-process for MVP. It can be replaced with
an external message broker (Redis Streams, RabbitMQ, Kafka) when horizontal
scaling requires cross-process event delivery.

Design:
- Events are Pydantic models (type-safe, serializable)
- Handlers are async callables
- Handlers are registered at application startup
- Event dispatch is fire-and-forget (handler failures are logged, not raised)
- Handlers run concurrently via asyncio.gather
"""

import asyncio
from collections import defaultdict
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

import structlog

from app.events.events import DomainEvent

log = structlog.get_logger(__name__)

# Type definitions
EventType = type[DomainEvent]
HandlerFn = Callable[[DomainEvent], Coroutine[Any, Any, None]]
E = TypeVar("E", bound=DomainEvent)


class EventBus:
    """
    Singleton in-process async event bus.
    
    Usage:
        # Registration (at startup)
        bus.subscribe(SessionCompleted, update_streak_handler)
        
        # Publishing (in use case)
        await bus.publish(SessionCompleted(session_id=..., user_id=...))
    """

    def __init__(self) -> None:
        self._handlers: dict[EventType, list[HandlerFn]] = defaultdict(list)

    def subscribe(self, event_type: EventType, handler: HandlerFn) -> None:
        """Register a handler for an event type."""
        self._handlers[event_type].append(handler)
        log.info(
            "event_bus.handler_registered",
            event=event_type.__name__,
            handler=handler.__qualname__,
        )

    async def publish(self, event: DomainEvent) -> None:
        """
        Publish an event to all registered handlers.
        
        Handlers run concurrently. Individual handler failures are logged
        but do not affect other handlers or the calling use case.
        """
        event_type = type(event)
        handlers = self._handlers.get(event_type, [])

        if not handlers:
            log.debug("event_bus.no_handlers", event=event_type.__name__)
            return

        log.info(
            "event_bus.publishing",
            event=event_type.__name__,
            handler_count=len(handlers),
        )

        async def _run_handler(handler: HandlerFn) -> None:
            try:
                await handler(event)
            except Exception as exc:
                log.error(
                    "event_bus.handler_failed",
                    event=event_type.__name__,
                    handler=handler.__qualname__,
                    error=str(exc),
                    exc_info=True,
                )

        await asyncio.gather(*[_run_handler(h) for h in handlers])


# ── Application-Scoped Singleton ─────────────────────────────────────────────
# This instance is shared across the entire application
event_bus = EventBus()
