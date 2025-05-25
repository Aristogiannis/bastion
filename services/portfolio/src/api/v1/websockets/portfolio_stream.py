"""WebSocket endpoint for streaming real-time portfolio valuation updates.

Clients connect to ``/ws/v1/portfolio/{portfolio_id}`` with a JWT token
in the ``token`` query parameter.  The server authenticates the user,
verifies portfolio ownership, and pushes valuation updates whenever
underlying market prices change.

Protocol
--------
Server -> Client::

    {"type": "valuation", "data": { ... PortfolioValuation ... }}
    {"type": "heartbeat"}
    {"type": "error", "message": "..."}
"""

from __future__ import annotations

import asyncio
import json
from typing import Any
from uuid import UUID

import redis.asyncio as aioredis
import structlog
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from bastion_common.middleware.error_handler import AuthenticationError

from src.application.interfaces.price_service import PriceService
from src.domain.repositories.holding_repository import HoldingRepository
from src.domain.repositories.portfolio_repository import PortfolioRepository
from src.domain.services.portfolio_valuation import PortfolioValuationService
from src.infrastructure.auth.jwt_service import JWTService
from src.infrastructure.config import get_settings

logger = structlog.get_logger(__name__)

router = APIRouter()

HEARTBEAT_INTERVAL = 30  # seconds
DEBOUNCE_SECONDS = 1.0  # avoid recalculating too frequently


async def _authenticate_ws(
    websocket: WebSocket,
    token: str | None,
) -> UUID:
    """Validate the JWT token and return the user_id.

    Raises ``AuthenticationError`` if the token is missing or invalid.
    """
    if not token:
        raise AuthenticationError("Missing authentication token")

    settings = get_settings()
    jwt_service = JWTService(
        jwt_secret=settings.jwt_secret,
        jwt_algorithm=settings.jwt_algorithm,
    )

    payload = jwt_service.decode_token(token)
    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")

    user_id_str = payload.get("sub")
    if not user_id_str:
        raise AuthenticationError("Invalid token payload")

    return UUID(user_id_str)


@router.websocket("/ws/v1/portfolio/{portfolio_id}")
async def portfolio_stream(
    websocket: WebSocket,
    portfolio_id: UUID,
    token: str | None = Query(default=None),
) -> None:
    """Stream real-time portfolio valuation updates over WebSocket.

    Lifecycle:
    1. Authenticate the user via JWT in the ``token`` query param.
    2. Verify the user owns the requested portfolio.
    3. Send the initial valuation snapshot.
    4. Subscribe to market price updates for all held symbols.
    5. On each price change, recalculate and push the new valuation.
    6. Send periodic heartbeats to keep the connection alive.
    7. On disconnect, clean up all background tasks.
    """
    # --- Authentication ---
    try:
        user_id = await _authenticate_ws(websocket, token)
    except (AuthenticationError, ValueError):
        await websocket.close(code=4001, reason="Authentication failed")
        return

    await websocket.accept()

    # --- Resolve dependencies from app state ---
    app = websocket.app
    redis: aioredis.Redis = app.state.redis  # type: ignore[assignment]
    price_service: PriceService = app.state.price_service
    portfolio_repo: PortfolioRepository = app.state.portfolio_repo_factory()
    holding_repo: HoldingRepository = app.state.holding_repo_factory()

    # --- Verify ownership ---
    portfolio = await portfolio_repo.get_by_id(portfolio_id)
    if portfolio is None or portfolio.user_id != user_id:
        await websocket.send_json(
            {"type": "error", "message": "Portfolio not found or access denied"}
        )
        await websocket.close(code=4003, reason="Forbidden")
        return

    valuation_service = PortfolioValuationService(
        holding_repository=holding_repo,
        price_service=price_service,
    )

    # --- Send initial valuation ---
    try:
        valuation = await valuation_service.calculate_valuation(portfolio_id)
        await websocket.send_json(
            {"type": "valuation", "data": json.loads(valuation.model_dump_json())}
        )
    except Exception:
        await logger.aexception("ws_initial_valuation_failed")
        await websocket.send_json(
            {"type": "error", "message": "Failed to calculate initial valuation"}
        )

    # --- Get held symbols for subscription ---
    holdings = await holding_repo.get_by_portfolio_id(portfolio_id)
    symbols = {h.symbol for h in holdings}

    # --- Redis PubSub for price updates ---
    update_event = asyncio.Event()
    pubsub: aioredis.client.PubSub | None = None
    listener_task: asyncio.Task[None] | None = None

    async def _on_price_message(
        ps: aioredis.client.PubSub,
        event: asyncio.Event,
    ) -> None:
        """Listen for price messages and signal recalculation."""
        try:
            async for message in ps.listen():
                if message["type"] in ("message", "pmessage"):
                    event.set()
        except asyncio.CancelledError:
            return

    if symbols:
        pubsub = redis.pubsub()
        channels = [f"market.prices.{s}" for s in symbols]
        await pubsub.subscribe(*channels)
        listener_task = asyncio.create_task(_on_price_message(pubsub, update_event))

    # --- Background: push valuation on price change ---
    async def _valuation_pusher() -> None:
        """Wait for price updates, debounce, then push new valuation."""
        try:
            while True:
                await update_event.wait()
                update_event.clear()
                # Debounce: wait a short period to coalesce rapid updates
                await asyncio.sleep(DEBOUNCE_SECONDS)
                # Drain any additional signals that arrived during debounce
                update_event.clear()

                try:
                    new_val = await valuation_service.calculate_valuation(portfolio_id)
                    await websocket.send_json(
                        {
                            "type": "valuation",
                            "data": json.loads(new_val.model_dump_json()),
                        }
                    )
                except Exception:
                    await logger.aexception("ws_valuation_push_failed")
        except asyncio.CancelledError:
            return

    async def _heartbeat_loop() -> None:
        """Send periodic heartbeats to keep the connection alive."""
        try:
            while True:
                await asyncio.sleep(HEARTBEAT_INTERVAL)
                await websocket.send_json({"type": "heartbeat"})
        except asyncio.CancelledError:
            return

    valuation_task = asyncio.create_task(_valuation_pusher())
    heartbeat_task = asyncio.create_task(_heartbeat_loop())

    # --- Main loop: keep connection alive, handle client messages ---
    try:
        while True:
            # We don't expect client messages, but we need to read to
            # detect disconnects.  Any message is silently ignored.
            await websocket.receive_text()
    except WebSocketDisconnect:
        await logger.ainfo(
            "ws_portfolio_disconnected",
            portfolio_id=str(portfolio_id),
        )
    except Exception:
        await logger.aexception("ws_portfolio_error")
    finally:
        # Clean up all background tasks
        for task in [valuation_task, heartbeat_task, listener_task]:
            if task is not None:
                task.cancel()

        for task in [valuation_task, heartbeat_task, listener_task]:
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
