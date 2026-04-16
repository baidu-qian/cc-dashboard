from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Coroutine
from uuid import UUID


class EventType(str, Enum):
    AGENT_STATUS_CHANGED = "agent_status_changed"
    AGENT_MESSAGE = "agent_message"
    AGENT_CREATED = "agent_created"
    AGENT_DESTROYED = "agent_destroyed"
    TASK_STATUS_CHANGED = "task_status_changed"
    TOKEN_USAGE_UPDATED = "token_usage_updated"


@dataclass
class Event:
    type: EventType
    agent_id: UUID | None = None
    data: dict[str, Any] = field(default_factory=dict)


# Type alias for event handlers
EventHandler = Callable[[Event], Coroutine[None, None, None]]


class EventBus:
    """Simple async event bus for broadcasting state changes.

    Used to decouple components: Agent Runtime publishes events,
    WebSocket Manager and Redis State Manager subscribe to them.
    """

    def __init__(self) -> None:
        self._handlers: dict[EventType, list[EventHandler]] = {}
        self._global_handlers: list[EventHandler] = []

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Subscribe a handler to a specific event type."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: EventHandler) -> None:
        """Subscribe a handler to all events."""
        self._global_handlers.append(handler)

    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Unsubscribe a handler from a specific event type."""
        if event_type in self._handlers:
            self._handlers[event_type] = [
                h for h in self._handlers[event_type] if h != handler
            ]

    async def publish(self, event: Event) -> None:
        """Publish an event to all subscribed handlers."""
        handlers = self._handlers.get(event.type, []) + self._global_handlers
        if handlers:
            await asyncio.gather(
                *[handler(event) for handler in handlers],
                return_exceptions=True,
            )

    async def publish_agent_status(
        self, agent_id: UUID, status: str, summary: str = "", **extra: Any
    ) -> None:
        """Convenience method for publishing agent status changes."""
        await self.publish(
            Event(
                type=EventType.AGENT_STATUS_CHANGED,
                agent_id=agent_id,
                data={"status": status, "summary": summary, **extra},
            )
        )

    async def publish_agent_message(
        self, agent_id: UUID, content: str, is_streaming: bool = False, **extra: Any
    ) -> None:
        """Convenience method for publishing agent messages."""
        await self.publish(
            Event(
                type=EventType.AGENT_MESSAGE,
                agent_id=agent_id,
                data={"content": content, "is_streaming": is_streaming, **extra},
            )
        )


# Global singleton
event_bus = EventBus()
