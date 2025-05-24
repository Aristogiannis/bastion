"""Redis Pub/Sub subscriber for real-time price updates.

Subscribes to ``market.prices.*`` channels and dispatches incoming
price update events to registered callback functions.  Used by the
portfolio WebSocket stream to push live valuation changes.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

import redis.asyncio as aioredis
import structlog

logger = structlog.get_logger(__name__)

PriceCallback = Callable[[dict[str, Any]], Awaitable[None]]


class PriceUpdateSubscriber:
    """Subscribes to market price channels and notifies callbacks.

    Parameters
    ----------
    redis:
        An ``aioredis.Redis`` connection instance.
    channel_pattern:
        Redis Pub/Sub pattern to subscribe to (default ``market.prices.*``).
    """

    def __init__(
        self,
        redis: aioredis.Redis,  # type: ignore[type-arg]
        channel_pattern: str = "market.prices.*",
    ) -> None:
        self._redis = redis
        self._channel_pattern = channel_pattern
        self._callbacks: list[PriceCallback] = []
        self._pubsub: aioredis.client.PubSub | None = None
        self._task: asyncio.Task[None] | None = None

    def register(self, callback: PriceCallback) -> None:
        """Add a callback to be invoked on every price update.

        The callback receives a ``dict`` with at minimum ``symbol``
        and ``price`` keys (the full ``PriceUpdatedEvent`` payload).
        """
        self._callbacks.append(callback)

    async def start(self) -> None:
        """Subscribe to the channel pattern and begin listening.

        Spawns a background ``asyncio`` task that reads messages
        indefinitely and invokes all registered callbacks.
        """
        self._pubsub = self._redis.pubsub()
        await self._pubsub.psubscribe(self._channel_pattern)
        self._task = asyncio.create_task(self._listen())
        await logger.ainfo(
            "price_subscriber_started",
            pattern=self._channel_pattern,
        )

    async def stop(self) -> None:
        """Unsubscribe and cancel the listener task."""
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        if self._pubsub is not None:
            try:
                await self._pubsub.punsubscribe(self._channel_pattern)
                await self._pubsub.close()
            except Exception:
                pass
            self._pubsub = None

        await logger.ainfo("price_subscriber_stopped")

    async def _listen(self) -> None:
        """Internal listener loop: decode messages and dispatch to callbacks."""
        if self._pubsub is None:
            return

        try:
            async for message in self._pubsub.listen():
                if message["type"] != "pmessage":
                    continue

                raw_data = message["data"]
                if isinstance(raw_data, bytes):
                    raw_data = raw_data.decode("utf-8")

                try:
                    event_data: dict[str, Any] = json.loads(raw_data)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    await logger.awarning(
                        "price_event_decode_failed",
                        data=raw_data[:200] if isinstance(raw_data, str) else "",
                    )
                    continue

                for callback in self._callbacks:
                    try:
                        await callback(event_data)
                    except Exception:
                        await logger.aexception(
                            "price_callback_failed",
                            callback=callback.__name__,
                        )
        except asyncio.CancelledError:
            return
        except Exception:
            await logger.aexception("price_subscriber_error")
