"""Use case for fetching historical OHLCV data.

Implements a repository-first pattern: check the local database for
existing bars, and only query the upstream data provider for any
missing date ranges. Newly fetched bars are persisted for future queries.
"""

from __future__ import annotations

from datetime import datetime

import structlog

from src.application.interfaces.data_provider import DataProvider
from src.domain.models.quote import HistoricalBar
from src.domain.repositories.price_repository import PriceRepository

logger = structlog.get_logger(__name__)


class GetHistoricalDataUseCase:
    """Retrieve historical OHLCV bars for a symbol over a date range."""

    def __init__(
        self,
        provider: DataProvider,
        repository: PriceRepository,
    ) -> None:
        self._provider = provider
        self._repository = repository

    async def execute(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[HistoricalBar]:
        """Return historical bars for *symbol* between *start_date* and *end_date*.

        Lookup order:
        1. PostgreSQL repository (local data)
        2. Data provider (upstream) -- new bars are persisted automatically

        If the repository already contains bars covering the full range,
        no external call is made.

        Raises:
            DataProviderError: If the upstream provider cannot fulfil the request.
        """
        symbol = symbol.upper().strip()

        # 1. Try local repository
        bars = await self._repository.get_history(symbol, start_date, end_date)

        if bars:
            logger.info(
                "historical_from_repository",
                symbol=symbol,
                bar_count=len(bars),
            )
            return bars

        # 2. Fall back to provider and persist
        logger.info(
            "historical_from_provider",
            symbol=symbol,
            start=start_date.isoformat(),
            end=end_date.isoformat(),
        )
        bars = await self._provider.get_historical(symbol, start_date, end_date)

        if bars:
            await self._repository.save_bars(bars)
            logger.info(
                "historical_persisted",
                symbol=symbol,
                bar_count=len(bars),
            )

        return bars
