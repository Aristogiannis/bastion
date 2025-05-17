"""PostgreSQL implementation of the TransactionRepository interface."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.transaction import Transaction, TransactionType
from src.domain.repositories.transaction_repository import TransactionRepository
from src.infrastructure.persistence.orm_models import TransactionModel


class PostgresTransactionRepository(TransactionRepository):
    """Concrete transaction repository backed by PostgreSQL via SQLAlchemy.

    Handles the mapping between domain ``Transaction`` entities and
    the ``TransactionModel`` ORM rows.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Domain <-> ORM mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_domain(model: TransactionModel) -> Transaction:
        """Convert an ORM model to a domain entity."""
        return Transaction(
            id=model.id,
            portfolio_id=model.portfolio_id,
            symbol=model.symbol,
            transaction_type=TransactionType(model.transaction_type),
            quantity=model.quantity,
            price=model.price,
            fees=model.fees,
            notes=model.notes,
            executed_at=model.executed_at,
            created_at=model.created_at,
        )

    @staticmethod
    def _to_orm(transaction: Transaction) -> TransactionModel:
        """Convert a domain entity to an ORM model."""
        return TransactionModel(
            id=transaction.id,
            portfolio_id=transaction.portfolio_id,
            symbol=transaction.symbol,
            transaction_type=transaction.transaction_type.value,
            quantity=transaction.quantity,
            price=transaction.price,
            fees=transaction.fees,
            notes=transaction.notes,
            executed_at=transaction.executed_at,
            created_at=transaction.created_at,
        )

    # ------------------------------------------------------------------
    # Repository interface
    # ------------------------------------------------------------------

    async def save(self, transaction: Transaction) -> Transaction:
        """Persist a new transaction record."""
        model = self._to_orm(transaction)
        self._session.add(model)
        await self._session.flush()
        return self._to_domain(model)

    async def get_by_portfolio_id(
        self,
        portfolio_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Transaction]:
        """Retrieve transactions for a portfolio with pagination.

        Ordered by executed_at descending (most recent first).
        """
        stmt = (
            select(TransactionModel)
            .where(TransactionModel.portfolio_id == portfolio_id)
            .order_by(TransactionModel.executed_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]

    async def get_by_symbol(
        self, portfolio_id: UUID, symbol: str
    ) -> list[Transaction]:
        """Retrieve all transactions for a specific symbol within a portfolio.

        Ordered by executed_at ascending (oldest first) for lot construction.
        """
        stmt = (
            select(TransactionModel)
            .where(
                TransactionModel.portfolio_id == portfolio_id,
                TransactionModel.symbol == symbol.upper(),
            )
            .order_by(TransactionModel.executed_at.asc())
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]
