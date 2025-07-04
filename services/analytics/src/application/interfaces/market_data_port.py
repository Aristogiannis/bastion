"""Port interface for fetching market data from the market-data service."""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models.risk_metrics import ReturnSeries


class MarketDataPort(ABC):
    """Abstract interface for retrieving historical market data."""

    @abstractmethod
    async def get_historical_returns(
        self,
        symbol: str,
        days: int = 252,
    ) -> ReturnSeries:
        """Fetch historical daily returns for a symbol.

        Args:
            symbol: Ticker symbol (e.g. "AAPL").
            days: Number of trading days of history.

        Returns:
            ReturnSeries with dates and daily returns.
        """

    @abstractmethod
    async def get_benchmark_returns(
        self,
        days: int = 252,
    ) -> ReturnSeries:
        """Fetch historical returns for the market benchmark (SPY)."""
