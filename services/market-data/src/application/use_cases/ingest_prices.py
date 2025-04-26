"""Background worker for continuous price ingestion.

Periodically fetches quotes from the data provider, caches them in Redis,
and publishes PriceUpdatedEvents so downstream services can react.
"""

from __future__ import annotations

import asyncio

import structlog

from src.application.interfaces.data_provider import DataProvider
from src.infrastructure.messaging.redis_publisher import PriceEventPublisher
from src.infrastructure.persistence.redis_price_cache import RedisPriceCache
from src.infrastructure.providers.mock_provider import MOCK_SYMBOLS

logger = structlog.get_logger(__name__)

DEFAULT_SYMBOLS: list[str] = list(MOCK_SYMBOLS.keys())


class PriceIngestionWorker:
    """Fetches, caches, and publishes price data on a schedule.

    Args:
        provider: Data source to fetch quotes from.
        cache: Redis cache for fast quote lookups.
        publisher: Event publisher for broadcasting price updates.
        symbols: List of symbols to track. Defaults to MOCK_SYMBOLS keys.
    """

    def __init__(
        self,
        provider: DataProvider,
        cache: RedisPriceCache,
        publisher: PriceEventPublisher,
        symbols: list[str] | None = None,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._publisher = publisher
        self._symbols = symbols if symbols is not None else list(DEFAULT_SYMBOLS)
        self._running = False

    @property
    def symbols(self) -> list[str]:
        """The list of symbols currently being tracked."""
        return list(self._symbols)

    async def run_once(self) -> int:
        """Fetch quotes for all tracked symbols, cache and publish each.

        Returns:
            The number of quotes successfully processed.
        """
        if not self._symbols:
            await logger.awarning("no_symbols_to_ingest")
            return 0

        await logger.ainfo("ingestion_started", symbols=self._symbols)

        quotes = await self._provider.get_batch_quotes(self._symbols)

        # Cache all quotes in a single pipeline
        await self._cache.set_many(quotes)

        # Publish individual price update events
        for quote in quotes:
            await self._publisher.publish_price_update(quote)

        await logger.ainfo(
            "ingestion_completed",
            count=len(quotes),
        )

        return len(quotes)

    async def run_continuous(self, interval: float = 60) -> None:
        """Run ingestion in a loop with a configurable sleep interval.

        Args:
            interval: Seconds to wait between ingestion runs (default 60).
        """
        self._running = True
        await logger.ainfo(
            "continuous_ingestion_started",
            interval=interval,
            symbols=self._symbols,
        )

        while self._running:
            try:
                await self.run_once()
            except Exception:
                await logger.aexception("ingestion_run_failed")

            await asyncio.sleep(interval)

    def stop(self) -> None:
        """Signal the continuous loop to stop after the current iteration."""
        self._running = False
        logger.info("ingestion_stop_requested")
