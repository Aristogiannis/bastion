"""Bastion Analytics Service - FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan handler.

    Startup: initialize database connections, inter-service clients, event bus.
    Shutdown: close connections and clean up resources.
    """
    # TODO: initialize async engine, redis pool, service clients
    yield
    # TODO: dispose engine, close redis pool


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Bastion Analytics Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    # TODO: include API v1 router
    # app.include_router(v1_router, prefix="/api/v1")

    return app


app = create_app()
