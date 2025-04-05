"""Domain service for market data operations.

Orchestrates interactions between domain models, repositories,
and domain events. Contains business logic that doesn't naturally
belong to any single entity.
"""

from __future__ import annotations

from datetime import datetime

import structlog

from src.domain.models.quote import HistoricalBar, Quote
from src.domain.repositories.price_repository import PriceRepository

logger = structlog.get_logger(__name__)


class MarketDataService:
    """Domain service for fetching and managing market data.

    This service coordinates between the price repository and
    domain models, enforcing business rules.
    """

    def __init__(self, price_repository: PriceRepository) -> None:
        self._price_repo = price_repository

    async def get_history(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[HistoricalBar]:
        """Retrieve historical price data with validation.

        Raises ValueError if the date range is invalid.
        """
        if start_date >= end_date:
            raise ValueError("start_date must be before end_date")

        symbol = symbol.upper().strip()
        bars = await self._price_repo.get_history(symbol, start_date, end_date)

        logger.info(
            "history_retrieved",
            symbol=symbol,
            bar_count=len(bars),
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
        )

        return bars

    async def save_historical_data(self, bars: list[HistoricalBar]) -> int:
        """Persist new historical bars, skipping duplicates.

        Returns the count of bars saved.
        """
        if not bars:
            return 0

        await self._price_repo.save_bars(bars)

        logger.info(
            "history_saved",
            symbol=bars[0].symbol,
            bar_count=len(bars),
        )

        return len(bars)
