"""Bastion Analytics Service - FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
import structlog
from fastapi import FastAPI

from bastion_common.logging.structured import configure_logging
from bastion_common.middleware.correlation_id import CorrelationIdMiddleware
from bastion_common.middleware.timing import TimingMiddleware
from src.api.v1.dependencies import set_redis_pool
from src.api.v1.routes import backtest, health, optimize, risk
from src.infrastructure.config import get_settings

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan handler."""
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level)

    # Initialize Redis
    redis_pool = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    set_redis_pool(redis_pool)
    logger.info("redis_connected", url=settings.redis_url)

    yield

    # Cleanup
    await redis_pool.close()
    logger.info("analytics_service_shutdown")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Bastion Analytics Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Middleware
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(TimingMiddleware)

    # Routes
    app.include_router(health.router, prefix="/api")
    app.include_router(risk.router, prefix="/api/v1")
    app.include_router(backtest.router, prefix="/api/v1")
    app.include_router(optimize.router, prefix="/api/v1")

    return app


app = create_app()
