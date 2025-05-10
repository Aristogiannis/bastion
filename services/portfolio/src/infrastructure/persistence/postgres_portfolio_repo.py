"""PostgreSQL implementation of the PortfolioRepository interface."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.portfolio import Portfolio
from src.domain.repositories.portfolio_repository import PortfolioRepository
from src.infrastructure.persistence.orm_models import PortfolioModel


class PostgresPortfolioRepository(PortfolioRepository):
    """Concrete portfolio repository backed by PostgreSQL via SQLAlchemy.

    Handles the mapping between domain ``Portfolio`` entities and
    the ``PortfolioModel`` ORM rows.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Domain <-> ORM mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_domain(model: PortfolioModel) -> Portfolio:
        """Convert an ORM model to a domain entity."""
        return Portfolio(
            id=model.id,
            user_id=model.user_id,
            name=model.name,
            description=model.description,
            benchmark=model.benchmark,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _to_orm(portfolio: Portfolio) -> PortfolioModel:
        """Convert a domain entity to an ORM model."""
        return PortfolioModel(
            id=portfolio.id,
            user_id=portfolio.user_id,
            name=portfolio.name,
            description=portfolio.description,
            benchmark=portfolio.benchmark,
            created_at=portfolio.created_at,
            updated_at=portfolio.updated_at,
        )

    # ------------------------------------------------------------------
    # Repository interface
    # ------------------------------------------------------------------

    async def get_by_id(self, portfolio_id: UUID) -> Portfolio | None:
        """Retrieve a portfolio by its unique identifier."""
        stmt = select(PortfolioModel).where(PortfolioModel.id == portfolio_id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def get_by_user_id(self, user_id: UUID) -> list[Portfolio]:
        """Retrieve all portfolios belonging to a user."""
        stmt = (
            select(PortfolioModel)
            .where(PortfolioModel.user_id == user_id)
            .order_by(PortfolioModel.created_at.desc())
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_domain(m) for m in models]

    async def save(self, portfolio: Portfolio) -> Portfolio:
        """Persist a new portfolio entity."""
        model = self._to_orm(portfolio)
        self._session.add(model)
        await self._session.flush()
        await self._session.commit()
        return self._to_domain(model)

    async def update(self, portfolio: Portfolio) -> Portfolio:
        """Update an existing portfolio entity."""
        existing = await self._session.get(PortfolioModel, portfolio.id)
        if existing is None:
            raise ValueError(f"Portfolio {portfolio.id} not found")

        existing.name = portfolio.name
        existing.description = portfolio.description
        existing.benchmark = portfolio.benchmark
        existing.updated_at = datetime.now(timezone.utc)
        await self._session.flush()
        await self._session.commit()
        return self._to_domain(existing)

    async def delete(self, portfolio_id: UUID) -> None:
        """Delete a portfolio by its unique identifier."""
        stmt = delete(PortfolioModel).where(PortfolioModel.id == portfolio_id)
        await self._session.execute(stmt)
        await self._session.commit()
