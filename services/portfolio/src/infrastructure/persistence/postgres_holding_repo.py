"""PostgreSQL implementation of the HoldingRepository interface."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.holding import Holding
from src.domain.repositories.holding_repository import HoldingRepository
from src.infrastructure.persistence.orm_models import HoldingModel


class PostgresHoldingRepository(HoldingRepository):
    """Concrete holding repository backed by PostgreSQL via SQLAlchemy.

    Handles the mapping between domain ``Holding`` entities and
    the ``HoldingModel`` ORM rows.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Domain <-> ORM mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_domain(model: HoldingModel) -> Holding:
        """Convert an ORM model to a domain entity."""
        return Holding(
            id=model.id,
            portfolio_id=model.portfolio_id,
            symbol=model.symbol,
            quantity=model.quantity,
            avg_cost_basis=model.avg_cost_basis,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _to_orm(holding: Holding) -> HoldingModel:
        """Convert a domain entity to an ORM model."""
        return HoldingModel(
            id=holding.id,
            portfolio_id=holding.portfolio_id,
            symbol=holding.symbol,
            quantity=holding.quantity,
            avg_cost_basis=holding.avg_cost_basis,
            updated_at=holding.updated_at,
        )

    # ------------------------------------------------------------------
    # Repository interface
    # ------------------------------------------------------------------

    async def get_by_portfolio_id(self, portfolio_id: UUID) -> list[Holding]:
        """Retrieve all holdings for a given portfolio."""
        stmt = (
            select(HoldingModel)
            .where(HoldingModel.portfolio_id == portfolio_id)
            .order_by(HoldingModel.symbol)
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]

    async def get_by_symbol(
        self, portfolio_id: UUID, symbol: str
    ) -> Holding | None:
        """Retrieve a specific holding by portfolio and symbol."""
        stmt = select(HoldingModel).where(
            HoldingModel.portfolio_id == portfolio_id,
            HoldingModel.symbol == symbol.upper(),
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def save(self, holding: Holding) -> Holding:
        """Persist a new or updated holding entity."""
        existing = await self._session.get(HoldingModel, holding.id)
        if existing:
            existing.symbol = holding.symbol
            existing.quantity = holding.quantity
            existing.avg_cost_basis = holding.avg_cost_basis
            existing.updated_at = datetime.now(timezone.utc)
            await self._session.flush()
            await self._session.commit()
            return self._to_domain(existing)

        model = self._to_orm(holding)
        self._session.add(model)
        await self._session.flush()
        await self._session.commit()
        return self._to_domain(model)

    async def delete(self, holding_id: UUID) -> None:
        """Delete a holding by its unique identifier."""
        stmt = delete(HoldingModel).where(HoldingModel.id == holding_id)
        await self._session.execute(stmt)
        await self._session.commit()

    async def delete_by_portfolio_id(self, portfolio_id: UUID) -> None:
        """Delete all holdings belonging to a portfolio."""
        stmt = delete(HoldingModel).where(
            HoldingModel.portfolio_id == portfolio_id
        )
        await self._session.execute(stmt)
        await self._session.commit()
