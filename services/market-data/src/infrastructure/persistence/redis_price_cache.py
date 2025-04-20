"""Redis caching layer for real-time price quotes.

Provides a fast lookup for the most recent quote of any symbol,
avoiding repeated calls to the data provider. Quotes are stored
with a configurable TTL (default 60 seconds).

Cache key pattern: quote:{SYMBOL} -> JSON QuoteData
"""

from __future__ import annotations

import json
from decimal import Decimal

import redis.asyncio as aioredis
import structlog

from src.domain.models.quote import Quote

logger = structlog.get_logger(__name__)

DEFAULT_QUOTE_TTL = 60  # seconds


class RedisPriceCache:
    """Redis-backed cache for real-time price quotes."""

    def __init__(
        self,
        redis: aioredis.Redis,  # type: ignore[type-arg]
        ttl: int = DEFAULT_QUOTE_TTL,
        key_prefix: str = "quote",
    ) -> None:
        self._redis = redis
        self._ttl = ttl
        self._key_prefix = key_prefix

    async def get(self, symbol: str) -> Quote | None:
        """Retrieve a cached quote for a symbol.

        Returns None if the quote is not cached or has expired.
        """
        key = self._make_key(symbol)
        data = await self._redis.get(key)

        if data is None:
            logger.debug("cache_miss", symbol=symbol)
            return None

        try:
            parsed = json.loads(data)
            quote = Quote.model_validate(parsed)
            logger.debug("cache_hit", symbol=symbol)
            return quote
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning("cache_deserialize_failed", symbol=symbol, error=str(e))
            await self._redis.delete(key)
            return None

    async def set(self, quote: Quote) -> None:
        """Cache a quote with TTL."""
        key = self._make_key(quote.symbol)
        data = quote.model_dump_json()
        await self._redis.setex(key, self._ttl, data)
        logger.debug("cache_set", symbol=quote.symbol, ttl=self._ttl)

    async def set_many(self, quotes: list[Quote]) -> None:
        """Cache multiple quotes in a single pipeline."""
        if not quotes:
            return

        pipe = self._redis.pipeline()
        for quote in quotes:
            key = self._make_key(quote.symbol)
            data = quote.model_dump_json()
            pipe.setex(key, self._ttl, data)
        await pipe.execute()

        logger.debug("cache_set_many", count=len(quotes))

    async def delete(self, symbol: str) -> None:
        """Remove a cached quote."""
        key = self._make_key(symbol)
        await self._redis.delete(key)

    async def get_many(self, symbols: list[str]) -> dict[str, Quote | None]:
        """Retrieve multiple cached quotes in a single pipeline.

        Returns a dict mapping symbol -> Quote (or None if not cached).
        """
        if not symbols:
            return {}

        pipe = self._redis.pipeline()
        for symbol in symbols:
            pipe.get(self._make_key(symbol))
        results = await pipe.execute()

        quotes: dict[str, Quote | None] = {}
        for symbol, data in zip(symbols, results):
            if data is None:
                quotes[symbol] = None
                continue
            try:
                parsed = json.loads(data)
                quotes[symbol] = Quote.model_validate(parsed)
            except (json.JSONDecodeError, ValueError):
                quotes[symbol] = None

        hit_count = sum(1 for v in quotes.values() if v is not None)
        logger.debug(
            "cache_get_many",
            total=len(symbols),
            hits=hit_count,
            misses=len(symbols) - hit_count,
        )

        return quotes

    def _make_key(self, symbol: str) -> str:
        return f"{self._key_prefix}:{symbol.upper()}"
