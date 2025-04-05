"""Abstract repository interface for historical price data.

Follows the Repository pattern to decouple domain logic from
storage technology. Concrete implementations live in infrastructure/.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.models.quote import HistoricalBar


class PriceRepository(ABC):
    """Interface for persisting and querying historical price data."""

    @abstractmethod
    async def save_bars(self, bars: list[HistoricalBar]) -> None:
        """Persist a batch of historical bars."""
        ...

    @abstractmethod
    async def get_history(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[HistoricalBar]:
        """Retrieve historical bars for a symbol within a date range.

        Returns bars ordered by date ascending.
        """
        ...

    @abstractmethod
    async def get_latest_date(self, symbol: str) -> datetime | None:
        """Get the most recent bar date for a symbol.

        Returns None if no data exists for the symbol.
        """
        ...
