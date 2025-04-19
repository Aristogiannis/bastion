"""PostgreSQL implementation of the PriceRepository interface.

Uses SQLAlchemy 2.0 async sessions for all database interactions.
Bulk inserts use ``ON CONFLICT DO NOTHING`` on the (symbol, date)
unique constraint so that duplicate bars are silently skipped.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import func

from src.domain.models.quote import HistoricalBar
from src.domain.repositories.price_repository import PriceRepository
from src.infrastructure.persistence.orm_models import HistoricalPriceModel


class PostgresPriceRepository(PriceRepository):
    """Concrete price repository backed by PostgreSQL."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def save_bars(self, bars: list[HistoricalBar]) -> None:
        """Bulk-insert historical bars, skipping duplicates.

        Uses PostgreSQL ``INSERT ... ON CONFLICT (symbol, date) DO NOTHING``
        so that re-ingesting overlapping date ranges is idempotent.
        """
        if not bars:
            return

        values = [self._to_row(bar) for bar in bars]

        stmt = pg_insert(HistoricalPriceModel).values(values)
        stmt = stmt.on_conflict_do_nothing(
            constraint="uq_historical_prices_symbol_date",
        )

        await self._session.execute(stmt)
        await self._session.commit()

    async def get_history(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[HistoricalBar]:
        """Return bars for *symbol* between *start_date* and *end_date* inclusive.

        Results are ordered by date ascending.
        """
        stmt = (
            select(HistoricalPriceModel)
            .where(
                HistoricalPriceModel.symbol == symbol.upper(),
                HistoricalPriceModel.date >= start_date,
                HistoricalPriceModel.date <= end_date,
            )
            .order_by(HistoricalPriceModel.date.asc())
        )

        result = await self._session.execute(stmt)
        rows = result.scalars().all()

        return [self._to_domain(row) for row in rows]

    async def get_latest_date(self, symbol: str) -> datetime | None:
        """Return the most recent bar date for *symbol*, or ``None``."""
        stmt = select(func.max(HistoricalPriceModel.date)).where(
            HistoricalPriceModel.symbol == symbol.upper(),
        )

        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------
    # Mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_domain(model: HistoricalPriceModel) -> HistoricalBar:
        """Convert an ORM row into a domain ``HistoricalBar``."""
        return HistoricalBar(
            symbol=model.symbol,
            date=model.date,
            open=model.open,
            high=model.high,
            low=model.low,
            close=model.close,
            adjusted_close=model.adjusted_close,
            volume=model.volume,
        )

    @staticmethod
    def _to_model(bar: HistoricalBar) -> HistoricalPriceModel:
        """Convert a domain ``HistoricalBar`` into an ORM model instance."""
        return HistoricalPriceModel(
            symbol=bar.symbol,
            date=bar.date,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            adjusted_close=bar.adjusted_close,
            volume=bar.volume,
        )

    @staticmethod
    def _to_row(bar: HistoricalBar) -> dict:
        """Convert a domain ``HistoricalBar`` into a plain dict for bulk insert."""
        return {
            "symbol": bar.symbol,
            "date": bar.date,
            "open": bar.open,
            "high": bar.high,
            "low": bar.low,
            "close": bar.close,
            "adjusted_close": bar.adjusted_close,
            "volume": bar.volume,
        }
