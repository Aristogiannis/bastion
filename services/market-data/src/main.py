"""Bastion Market Data Service - FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
import structlog
from fastapi import FastAPI
from sqlalchemy import text

from bastion_common.health import CheckResult, HealthChecker, HealthStatus
from bastion_common.middleware import (
    CorrelationIdMiddleware,
    TimingMiddleware,
    global_exception_handler,
)

from src.api.v1.routes.health import router as health_router
from src.api.v1.routes.historical import router as historical_router
from src.api.v1.routes.market import router as market_router
from src.api.v1.routes.quotes import router as quotes_router
from src.infrastructure.config import get_settings
from src.infrastructure.database import engine
from src.infrastructure.persistence.redis_price_cache import RedisPriceCache

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan handler.

    Startup: initialize database connections, Redis pool, provider clients.
    Shutdown: close connections and clean up resources.
    """
    settings = get_settings()

    # ----- Redis -----
    redis_pool = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    app.state.redis = redis_pool
    app.state.price_cache = RedisPriceCache(redis=redis_pool)
    logger.info("redis_connected", url=settings.redis_url)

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

    logger.info("market_data_service_started")

    yield

    # ----- Shutdown -----
    await redis_pool.aclose()
    await engine.dispose()
    logger.info("market_data_service_stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Bastion Market Data Service",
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
    app.include_router(quotes_router, prefix="/api/v1")
    app.include_router(historical_router, prefix="/api/v1")
    app.include_router(market_router, prefix="/api/v1")

    return app


app = create_app()
