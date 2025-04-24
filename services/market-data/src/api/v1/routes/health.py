"""Health check endpoint for liveness and readiness probes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Service health check",
)
async def health_check(request: Request) -> dict[str, Any]:
    """Run all registered health checks and return aggregated status.

    The ``HealthChecker`` instance is stored on ``app.state`` during
    application startup and includes checks for the database and Redis.
    """
    checker = request.app.state.health_checker
    return await checker.run()
