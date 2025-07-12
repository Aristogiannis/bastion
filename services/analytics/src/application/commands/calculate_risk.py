"""CQRS command: trigger risk recalculation for a portfolio.

Implements the write side of CQRS — invalidates the cached read
model and schedules a fresh risk computation. This is typically
triggered by portfolio update events.
"""

from __future__ import annotations

import redis.asyncio as aioredis
import structlog

from src.application.queries.get_risk_metrics import CACHE_PREFIX

logger = structlog.get_logger(__name__)


class CalculateRiskCommand:
    """Command handler to invalidate and recalculate risk metrics.

    In CQRS, the write side modifies state (or in our case,
    invalidates the cached read model to force fresh computation
    on the next query).
    """

    def __init__(self, redis: aioredis.Redis) -> None:  # type: ignore[type-arg]
        self._redis = redis

    async def execute(self, portfolio_id: str) -> None:
        """Invalidate cached risk metrics for a portfolio.

        The next GetRiskMetricsQuery will trigger a fresh calculation.
        """
        key = f"{CACHE_PREFIX}:{portfolio_id}"
        deleted = await self._redis.delete(key)

        logger.info(
            "risk_cache_invalidated",
            portfolio_id=portfolio_id,
            was_cached=deleted > 0,
        )
