"""Abstract interface for market data providers.

Defines the contract that all data providers (Alpha Vantage, mock, etc.)
must implement. This allows swapping providers without changing
application or domain code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.models.quote import HistoricalBar, Quote


class DataProvider(ABC):
    """Interface for external market data sources."""

    @abstractmethod
    async def get_quote(self, symbol: str) -> Quote:
        """Fetch the latest quote for a symbol.

        Raises:
            DataProviderError: If the provider fails to fetch data.
        """
        ...

    @abstractmethod
    async def get_batch_quotes(self, symbols: list[str]) -> list[Quote]:
        """Fetch quotes for multiple symbols.

        Raises:
            DataProviderError: If the provider fails to fetch data.
        """
        ...

    @abstractmethod
    async def get_historical(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[HistoricalBar]:
        """Fetch historical OHLCV data for a symbol.

        Returns bars ordered by date ascending.

        Raises:
            DataProviderError: If the provider fails to fetch data.
        """
        ...


class DataProviderError(Exception):
    """Raised when a data provider operation fails."""

    def __init__(self, provider: str, message: str) -> None:
        self.provider = provider
        self.message = message
        super().__init__(f"[{provider}] {message}")
