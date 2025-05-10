"""Abstract repository interface for Portfolio persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.portfolio import Portfolio


class PortfolioRepository(ABC):
    """Defines the contract for portfolio data access.

    Infrastructure implementations provide the concrete adapters
    (e.g. PostgresPortfolioRepository).
    """

    @abstractmethod
    async def get_by_id(self, portfolio_id: UUID) -> Portfolio | None:
        """Retrieve a portfolio by its unique identifier."""

    @abstractmethod
    async def get_by_user_id(self, user_id: UUID) -> list[Portfolio]:
        """Retrieve all portfolios belonging to a user."""

    @abstractmethod
    async def save(self, portfolio: Portfolio) -> Portfolio:
        """Persist a new portfolio entity."""

    @abstractmethod
    async def update(self, portfolio: Portfolio) -> Portfolio:
        """Update an existing portfolio entity."""

    @abstractmethod
    async def delete(self, portfolio_id: UUID) -> None:
        """Delete a portfolio by its unique identifier."""
