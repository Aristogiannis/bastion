"""Bastion Portfolio Service - FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
import structlog
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from bastion_common.events.event_bus import RedisEventBus
from bastion_common.health import CheckResult, HealthChecker, HealthStatus
from bastion_common.middleware import (
    CorrelationIdMiddleware,
    TimingMiddleware,
    global_exception_handler,
)

from src.api.v1.routes.auth import router as auth_router
from src.api.v1.routes.health import router as health_router
from src.api.v1.routes.portfolios import router as portfolios_router
from src.api.v1.routes.transactions import router as transactions_router
from src.api.v1.websockets.portfolio_stream import router as ws_router
from src.infrastructure.clients.market_data_client import MarketDataClient
from src.infrastructure.config import get_settings
from src.infrastructure.database import engine, get_session, async_session_factory
from src.infrastructure.messaging.redis_publisher import PortfolioEventPublisher
from src.infrastructure.messaging.redis_subscriber import PriceUpdateSubscriber
from src.infrastructure.persistence.postgres_holding_repo import (
    PostgresHoldingRepository,
)
from src.infrastructure.persistence.postgres_portfolio_repo import (
    PostgresPortfolioRepository,
)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan handler.

    Startup: initialize database connections, Redis pool, market-data
    client, event bus, and price subscriber.
    Shutdown: close connections and clean up resources.
    """
    settings = get_settings()

    # ----- Redis -----
    redis_pool = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    app.state.redis = redis_pool
    logger.info("redis_connected", url=settings.redis_url)

    # ----- Market data client (PriceService) -----
    market_data_client = MarketDataClient(
        base_url=settings.market_data_service_url,
    )
    app.state.price_service = market_data_client
    logger.info(
        "market_data_client_initialized",
        url=settings.market_data_service_url,
    )

    # ----- Event bus + publisher -----
    event_bus = RedisEventBus(
        redis=redis_pool,
        service_name=settings.service_name,
    )
    app.state.event_bus = event_bus
    app.state.portfolio_publisher = PortfolioEventPublisher(event_bus)

    # ----- Repository factories for WebSocket handler -----
    # The WS handler cannot use FastAPI Depends, so we expose
    # factories that create short-lived repos with fresh sessions.
    def _portfolio_repo_factory() -> PostgresPortfolioRepository:
        session: AsyncSession = async_session_factory()
        return PostgresPortfolioRepository(session)

    def _holding_repo_factory() -> PostgresHoldingRepository:
        session: AsyncSession = async_session_factory()
        return PostgresHoldingRepository(session)

    app.state.portfolio_repo_factory = _portfolio_repo_factory
    app.state.holding_repo_factory = _holding_repo_factory

    # ----- Price update subscriber -----
    price_subscriber = PriceUpdateSubscriber(redis=redis_pool)
    app.state.price_subscriber = price_subscriber
    await price_subscriber.start()

    # ----- Health checker -----
    checker = HealthChecker(
        service_name=settings.service_name,
        version=settings.service_version,
    )

    async def _check_db() -> CheckResult:
        """Verify the database connection is alive."""
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return CheckResult(status=HealthStatus.HEALTHY)
        except Exception as exc:
            return CheckResult(
                status=HealthStatus.UNHEALTHY,
                details=str(exc),
            )

    async def _check_redis() -> CheckResult:
        """Verify the Redis connection is alive."""
        try:
            await redis_pool.ping()
            return CheckResult(status=HealthStatus.HEALTHY)
        except Exception as exc:
            return CheckResult(
                status=HealthStatus.UNHEALTHY,
                details=str(exc),
            )

    checker.add_check("database", _check_db)
    checker.add_check("redis", _check_redis)
    app.state.health_checker = checker

    logger.info("portfolio_service_started")

    yield

    # ----- Shutdown -----
    await price_subscriber.stop()
    await event_bus.stop()
    await market_data_client.close()
    await redis_pool.aclose()
    await engine.dispose()
    logger.info("portfolio_service_stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Bastion Portfolio Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    # ----- Middleware (outermost first) -----
    app.add_middleware(TimingMiddleware)
    app.add_middleware(CorrelationIdMiddleware)

    # ----- Global exception handler -----
    app.add_exception_handler(Exception, global_exception_handler)

    # ----- Routers -----
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(portfolios_router, prefix="/api/v1")
    app.include_router(transactions_router, prefix="/api/v1")

    # ----- WebSocket routers (no prefix -- path is in the router) -----
    app.include_router(ws_router)

    return app


app = create_app()
