"""Abstract repository interface for Holding persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.holding import Holding


class HoldingRepository(ABC):
    """Defines the contract for holding data access.

    Infrastructure implementations provide the concrete adapters
    (e.g. PostgresHoldingRepository).
    """

    @abstractmethod
    async def get_by_portfolio_id(self, portfolio_id: UUID) -> list[Holding]:
        """Retrieve all holdings for a given portfolio."""

    @abstractmethod
    async def get_by_symbol(
        self, portfolio_id: UUID, symbol: str
    ) -> Holding | None:
        """Retrieve a specific holding by portfolio and symbol."""

    @abstractmethod
    async def save(self, holding: Holding) -> Holding:
        """Persist a new or updated holding entity."""

    @abstractmethod
    async def delete(self, holding_id: UUID) -> None:
        """Delete a holding by its unique identifier."""

    @abstractmethod
    async def delete_by_portfolio_id(self, portfolio_id: UUID) -> None:
        """Delete all holdings belonging to a portfolio."""
