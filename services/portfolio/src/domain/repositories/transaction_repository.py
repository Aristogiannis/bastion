"""Abstract repository interface for Transaction persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.transaction import Transaction


class TransactionRepository(ABC):
    """Defines the contract for transaction data access.

    Infrastructure implementations provide the concrete adapters
    (e.g. PostgresTransactionRepository).
    """

    @abstractmethod
    async def save(self, transaction: Transaction) -> Transaction:
        """Persist a new transaction record."""

    @abstractmethod
    async def get_by_portfolio_id(
        self,
        portfolio_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Transaction]:
        """Retrieve transactions for a portfolio with pagination.

        Results are ordered by ``executed_at`` descending (most recent first).
        """

    @abstractmethod
    async def get_by_symbol(
        self, portfolio_id: UUID, symbol: str
    ) -> list[Transaction]:
        """Retrieve all transactions for a specific symbol within a portfolio.

        Results are ordered by ``executed_at`` ascending (oldest first) so
        that lot construction follows chronological order.
        """
