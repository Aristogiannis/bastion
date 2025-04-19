"""PostgreSQL implementation of the SymbolRepository interface.

Uses SQLAlchemy 2.0 async sessions. The ``save`` method performs an
upsert via PostgreSQL ``INSERT ... ON CONFLICT DO UPDATE`` so that
metadata changes (sector, name, active status) are reflected without
requiring a separate update path.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.symbol import AssetType, Symbol
from src.domain.repositories.symbol_repository import SymbolRepository
from src.infrastructure.persistence.orm_models import SymbolModel


class PostgresSymbolRepository(SymbolRepository):
    """Concrete symbol repository backed by PostgreSQL."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def get_by_symbol(self, symbol: str) -> Symbol | None:
        """Fetch a single symbol by its ticker, or ``None`` if not found."""
        stmt = select(SymbolModel).where(
            SymbolModel.symbol == symbol.upper(),
        )

        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()

        if row is None:
            return None

        return self._to_domain(row)

    async def get_all_active(self) -> list[Symbol]:
        """Return every symbol with ``is_active = True``."""
        stmt = (
            select(SymbolModel)
            .where(SymbolModel.is_active.is_(True))
            .order_by(SymbolModel.symbol.asc())
        )

        result = await self._session.execute(stmt)
        rows = result.scalars().all()

        return [self._to_domain(row) for row in rows]

    async def save(self, symbol: Symbol) -> None:
        """Insert or update a symbol entity.

        Uses PostgreSQL ``INSERT ... ON CONFLICT (symbol) DO UPDATE``
        so that calling ``save`` with an existing ticker overwrites
        its metadata fields.
        """
        values = self._to_row(symbol)

        stmt = pg_insert(SymbolModel).values(values)
        stmt = stmt.on_conflict_do_update(
            index_elements=["symbol"],
            set_={
                "name": stmt.excluded.name,
                "asset_type": stmt.excluded.asset_type,
                "exchange": stmt.excluded.exchange,
                "sector": stmt.excluded.sector,
                "industry": stmt.excluded.industry,
                "is_active": stmt.excluded.is_active,
                "updated_at": stmt.excluded.updated_at,
            },
        )

        await self._session.execute(stmt)
        await self._session.commit()

    # ------------------------------------------------------------------
    # Mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_domain(model: SymbolModel) -> Symbol:
        """Convert an ORM row into a domain ``Symbol``."""
        return Symbol(
            symbol=model.symbol,
            name=model.name,
            asset_type=AssetType(model.asset_type),
            exchange=model.exchange,
            sector=model.sector,
            industry=model.industry,
            is_active=model.is_active,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _to_model(symbol: Symbol) -> SymbolModel:
        """Convert a domain ``Symbol`` into an ORM model instance."""
        return SymbolModel(
            symbol=symbol.symbol,
            name=symbol.name,
            asset_type=symbol.asset_type.value,
            exchange=symbol.exchange,
            sector=symbol.sector,
            industry=symbol.industry,
            is_active=symbol.is_active,
            updated_at=symbol.updated_at,
        )

    @staticmethod
    def _to_row(symbol: Symbol) -> dict:
        """Convert a domain ``Symbol`` into a plain dict for insert/upsert."""
        return {
            "symbol": symbol.symbol,
            "name": symbol.name,
            "asset_type": symbol.asset_type.value,
            "exchange": symbol.exchange,
            "sector": symbol.sector,
            "industry": symbol.industry,
            "is_active": symbol.is_active,
            "updated_at": datetime.now(UTC),
        }
