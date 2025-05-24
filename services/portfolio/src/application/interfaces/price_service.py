"""Abstract interface for retrieving current market prices.

This is the *port* in the hexagonal architecture that the portfolio domain
uses to obtain live price data.  The concrete adapter lives in the
infrastructure layer (``MarketDataClient``).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal


class PriceService(ABC):
    """Contract for any price data provider.

    Implementations may call an external service (market-data),
    read from a cache, or return mock data for testing.
    """

    @abstractmethod
    async def get_price(self, symbol: str) -> Decimal | None:
        """Return the latest price for *symbol*, or ``None`` if unavailable."""

    @abstractmethod
    async def get_prices(self, symbols: list[str]) -> dict[str, Decimal]:
        """Return latest prices for multiple symbols.

        The returned dict maps each symbol to its price.
        Symbols that are unavailable are **omitted** from the result.
        """
