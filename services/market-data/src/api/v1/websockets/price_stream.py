"""WebSocket endpoint for streaming real-time price updates.

Clients connect to ``/ws/v1/prices`` and send JSON messages to subscribe
or unsubscribe from symbol price feeds.  The server pushes price updates
received from Redis Pub/Sub and sends periodic heartbeat pings.

Protocol
--------
Client -> Server::

    {"action": "subscribe", "symbols": ["AAPL", "MSFT"]}
    {"action": "unsubscribe", "symbols": ["AAPL"]}

Server -> Client::

    {"type": "price_update", "symbol": "AAPL", "price": "185.50", ...}
    {"type": "subscribed", "symbols": ["AAPL", "MSFT"]}
    {"type": "unsubscribed", "symbols": ["AAPL"]}
    {"type": "error", "message": "..."}
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import redis.asyncio as aioredis
import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = structlog.get_logger(__name__)

router = APIRouter()

HEARTBEAT_INTERVAL = 30  # seconds


async def _subscribe_to_channels(
    redis: aioredis.Redis,  # type: ignore[type-arg]
    symbols: set[str],
    queue: asyncio.Queue[dict[str, Any]],
) -> aioredis.client.PubSub:
    """Create a Redis PubSub subscription for the given symbols.

    Each incoming message is decoded and placed on *queue* for the
    WebSocket sender task to pick up.
    """
    pubsub = redis.pubsub()
    channels = [f"market.prices.{s}" for s in symbols]
    if channels:
        await pubsub.subscribe(*channels)
    return pubsub


async def _redis_listener(
    pubsub: aioredis.client.PubSub,
    queue: asyncio.Queue[dict[str, Any]],
) -> None:
    """Read messages from Redis PubSub and enqueue them."""
    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            data = message["data"]
            if isinstance(data, bytes):
                data = data.decode("utf-8")
            try:
                event_data = json.loads(data)
                await queue.put({"type": "price_update", **event_data})
            except (json.JSONDecodeError, UnicodeDecodeError):
                pass
    except asyncio.CancelledError:
        return


@router.websocket("/ws/v1/prices")
async def price_stream(websocket: WebSocket) -> None:
    """Stream real-time price updates over a WebSocket connection.

    Lifecycle:
    1. Accept the connection.
    2. Spin up a Redis PubSub listener + heartbeat task.
    3. Listen for subscribe/unsubscribe commands from the client.
    4. On disconnect, clean up all background tasks and the PubSub.
    """
    await websocket.accept()

    redis: aioredis.Redis = websocket.app.state.redis  # type: ignore[assignment]
    subscribed_symbols: set[str] = set()
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    pubsub: aioredis.client.PubSub | None = None
    listener_task: asyncio.Task[None] | None = None

    async def _send_loop() -> None:
        """Forward queued messages to the WebSocket client."""
        try:
            while True:
                msg = await queue.get()
                await websocket.send_json(msg)
        except asyncio.CancelledError:
            return

    async def _heartbeat_loop() -> None:
        """Send periodic pings to keep the connection alive."""
        try:
            while True:
                await asyncio.sleep(HEARTBEAT_INTERVAL)
                await websocket.send_json({"type": "heartbeat"})
        except asyncio.CancelledError:
            return

    send_task = asyncio.create_task(_send_loop())
    heartbeat_task = asyncio.create_task(_heartbeat_loop())

    async def _update_subscriptions() -> None:
        """Tear down the old PubSub and create a new one for current symbols."""
        nonlocal pubsub, listener_task

        # Stop existing listener
        if listener_task is not None:
            listener_task.cancel()
            try:
                await listener_task
            except asyncio.CancelledError:
                pass

        if pubsub is not None:
            await pubsub.unsubscribe()
            await pubsub.close()

        if not subscribed_symbols:
            pubsub = None
            listener_task = None
            return

        pubsub = await _subscribe_to_channels(redis, subscribed_symbols, queue)
        listener_task = asyncio.create_task(_redis_listener(pubsub, queue))

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json(
                    {"type": "error", "message": "Invalid JSON"}
                )
                continue

            action = msg.get("action")
            symbols = msg.get("symbols", [])

            if not isinstance(symbols, list):
                await websocket.send_json(
                    {"type": "error", "message": "'symbols' must be a list"}
                )
                continue

            normalized = {s.upper().strip() for s in symbols if isinstance(s, str)}

            if action == "subscribe":
                subscribed_symbols |= normalized
                await _update_subscriptions()
                await websocket.send_json(
                    {"type": "subscribed", "symbols": sorted(subscribed_symbols)}
                )
                await logger.ainfo(
                    "ws_subscribe",
                    symbols=sorted(normalized),
                    total=len(subscribed_symbols),
                )

            elif action == "unsubscribe":
                subscribed_symbols -= normalized
                await _update_subscriptions()
                await websocket.send_json(
                    {"type": "unsubscribed", "symbols": sorted(normalized)}
                )
                await logger.ainfo(
                    "ws_unsubscribe",
                    symbols=sorted(normalized),
                    remaining=len(subscribed_symbols),
                )

            else:
                await websocket.send_json(
                    {"type": "error", "message": f"Unknown action: {action}"}
                )

    except WebSocketDisconnect:
        await logger.ainfo("ws_disconnected")
    except Exception:
        await logger.aexception("ws_error")
    finally:
        # Clean up all background tasks and Redis resources
        send_task.cancel()
        heartbeat_task.cancel()

        if listener_task is not None:
            listener_task.cancel()

        for task in [send_task, heartbeat_task, listener_task]:
            if task is not None:
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        if pubsub is not None:
            try:
                await pubsub.unsubscribe()
                await pubsub.close()
            except Exception:
                pass
