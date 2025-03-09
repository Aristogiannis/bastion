"""Redis Pub/Sub event bus for inter-service communication.

Provides a clean abstraction over Redis Pub/Sub with support for
publishing events and subscribing to channels with async handlers.

Usage:
    # Publishing
    bus = RedisEventBus(redis_client, service_name="market-data")
    await bus.publish(PriceUpdatedEvent(symbol="AAPL", price=Decimal("150.25")))

    # Subscribing
    async def handle_price(event_data: dict) -> None:
        print(f"Price updated: {event_data['symbol']}")

    await bus.subscribe("price.updated", handle_price)
    await bus.start_listening()
"""

from __future__ import annotations

import asyncio
import json
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from typing import Any

import redis.asyncio as aioredis
import structlog

from bastion_common.events.base import BaseEvent

EventHandler = Callable[[dict[str, Any]], Awaitable[None]]

logger = structlog.get_logger(__name__)


class EventBus(ABC):
    """Abstract event bus interface.

    Allows swapping implementations (Redis, in-memory for tests, etc.)
    without changing service code.
    """

    @abstractmethod
    async def publish(self, event: BaseEvent) -> None:
        """Publish an event to its channel."""
        ...

    @abstractmethod
    async def subscribe(self, channel: str, handler: EventHandler) -> None:
        """Register a handler for events on a channel."""
        ...

    @abstractmethod
    async def start_listening(self) -> None:
        """Start listening for events on subscribed channels."""
        ...

    @abstractmethod
    async def stop(self) -> None:
        """Stop listening and clean up resources."""
        ...


class RedisEventBus(EventBus):
    """Redis Pub/Sub implementation of the event bus.

    Handles serialization, deserialization, and error isolation
    for event handlers.
    """

    def __init__(
        self,
        redis: aioredis.Redis,  # type: ignore[type-arg]
        service_name: str,
    ) -> None:
        self._redis = redis
        self._service_name = service_name
        self._pubsub: aioredis.client.PubSub | None = None
        self._handlers: dict[str, list[EventHandler]] = {}
        self._listening_task: asyncio.Task[None] | None = None

    async def publish(self, event: BaseEvent) -> None:
        """Publish an event to Redis Pub/Sub.

        Automatically sets the source service on the event metadata.
        """
        enriched_event = event.with_source(self._service_name)
        channel = enriched_event.channel
        payload = enriched_event.serialize()

        await self._redis.publish(channel, payload)
        await logger.ainfo(
            "event_published",
            event_type=enriched_event.event_type,
            channel=channel,
        )

    async def subscribe(self, channel: str, handler: EventHandler) -> None:
        """Register a handler for a Pub/Sub channel.

        Multiple handlers can be registered for the same channel.
        """
        if channel not in self._handlers:
            self._handlers[channel] = []
        self._handlers[channel].append(handler)
        await logger.ainfo("event_handler_registered", channel=channel)

    async def start_listening(self) -> None:
        """Start listening for events on all subscribed channels.

        Spawns a background task that processes incoming messages.
        """
        if not self._handlers:
            await logger.awarning("no_handlers_registered")
            return

        self._pubsub = self._redis.pubsub()
        await self._pubsub.subscribe(*self._handlers.keys())
        self._listening_task = asyncio.create_task(self._listen())
        await logger.ainfo(
            "event_bus_started",
            channels=list(self._handlers.keys()),
        )

    async def stop(self) -> None:
        """Stop listening and clean up the Pub/Sub connection."""
        if self._listening_task:
            self._listening_task.cancel()
            try:
                await self._listening_task
            except asyncio.CancelledError:
                pass

        if self._pubsub:
            await self._pubsub.unsubscribe()
            await self._pubsub.close()

        await logger.ainfo("event_bus_stopped")

    async def _listen(self) -> None:
        """Internal listener loop that dispatches messages to handlers."""
        if not self._pubsub:
            return

        async for message in self._pubsub.listen():
            if message["type"] != "message":
                continue

            channel = message["channel"]
            if isinstance(channel, bytes):
                channel = channel.decode("utf-8")

            handlers = self._handlers.get(channel, [])
            if not handlers:
                continue

            try:
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode("utf-8")
                event_data = json.loads(data)
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                await logger.aerror(
                    "event_deserialization_failed",
                    channel=channel,
                    error=str(e),
                )
                continue

            for handler in handlers:
                try:
                    await handler(event_data)
                except Exception:
                    await logger.aexception(
                        "event_handler_failed",
                        channel=channel,
                        handler=handler.__name__,
                    )


class InMemoryEventBus(EventBus):
    """In-memory event bus for testing.

    Synchronously dispatches events to handlers without Redis.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = {}
        self.published_events: list[BaseEvent] = []

    async def publish(self, event: BaseEvent) -> None:
        self.published_events.append(event)
        channel = event.channel
        handlers = self._handlers.get(channel, [])
        event_data = json.loads(event.serialize())
        for handler in handlers:
            await handler(event_data)

    async def subscribe(self, channel: str, handler: EventHandler) -> None:
        if channel not in self._handlers:
            self._handlers[channel] = []
        self._handlers[channel].append(handler)

    async def start_listening(self) -> None:
        pass

    async def stop(self) -> None:
        self._handlers.clear()
        self.published_events.clear()
