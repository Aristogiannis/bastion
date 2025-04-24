"""Use case for fetching real-time price quotes.

Implements a cache-aside pattern: check Redis first, fall back to the
data provider on a miss, and populate the cache for subsequent requests.
"""

from __future__ import annotations

import structlog

from src.application.interfaces.data_provider import DataProvider
from src.domain.models.quote import Quote
from src.infrastructure.persistence.redis_price_cache import RedisPriceCache

logger = structlog.get_logger(__name__)


class GetQuoteUseCase:
    """Retrieve a real-time quote for a single symbol."""

    def __init__(
        self,
        provider: DataProvider,
        cache: RedisPriceCache,
    ) -> None:
        self._provider = provider
        self._cache = cache

    async def execute(self, symbol: str) -> Quote:
        """Return the latest quote for *symbol*.

        Lookup order:
        1. Redis cache (fast path)
        2. Data provider (slow path) -- result is cached for next call

        Raises:
            DataProviderError: If the upstream provider cannot fulfil the request.
        """
        symbol = symbol.upper().strip()

        # 1. Try cache
        cached = await self._cache.get(symbol)
        if cached is not None:
            logger.info("quote_from_cache", symbol=symbol)
            return cached

        # 2. Fall back to provider
        logger.info("quote_from_provider", symbol=symbol)
        quote = await self._provider.get_quote(symbol)

        # 3. Populate cache for next request
        await self._cache.set(quote)

        return quote
