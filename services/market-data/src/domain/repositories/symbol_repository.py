"""Abstract repository interface for symbol/instrument data."""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models.symbol import Symbol


class SymbolRepository(ABC):
    """Interface for persisting and querying tradeable symbols."""

    @abstractmethod
    async def get_by_symbol(self, symbol: str) -> Symbol | None:
        """Find a symbol by its ticker."""
        ...

    @abstractmethod
    async def get_all_active(self) -> list[Symbol]:
        """Retrieve all active (non-delisted) symbols."""
        ...

    @abstractmethod
    async def save(self, symbol: Symbol) -> None:
        """Persist a symbol entity."""
        ...
