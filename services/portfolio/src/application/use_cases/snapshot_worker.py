"""Portfolio snapshot worker.

Captures point-in-time valuations and persists them to the
``portfolio_snapshots`` table.  Designed to run as a scheduled job
(e.g. daily via cron or Celery beat) or on-demand.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.interfaces.price_service import PriceService
from src.domain.repositories.holding_repository import HoldingRepository
from src.domain.repositories.portfolio_repository import PortfolioRepository
from src.domain.services.portfolio_valuation import PortfolioValuationService
from src.infrastructure.persistence.orm_models import (
    PortfolioModel,
    PortfolioSnapshotModel,
)

logger = structlog.get_logger(__name__)


class PortfolioSnapshotWorker:
    """Takes point-in-time valuation snapshots for portfolios.

    Parameters
    ----------
    portfolio_repository:
        Repository for listing portfolios.
    holding_repository:
        Repository for reading portfolio holdings.
    price_service:
        Adapter for fetching current market prices.
    session:
        Async SQLAlchemy session for snapshot persistence.
    """

    def __init__(
        self,
        portfolio_repository: PortfolioRepository,
        holding_repository: HoldingRepository,
        price_service: PriceService,
        session: AsyncSession,
    ) -> None:
        self._portfolio_repo = portfolio_repository
        self._holding_repo = holding_repository
        self._price_service = price_service
        self._session = session

    async def take_snapshot(self, portfolio_id: UUID) -> None:
        """Calculate the current valuation and persist a snapshot.

        If a snapshot already exists for today's date, the row is
        updated (upsert) so the latest values are always recorded.
        """
        valuation_service = PortfolioValuationService(
            holding_repository=self._holding_repo,
            price_service=self._price_service,
        )
        valuation = await valuation_service.calculate_valuation(portfolio_id)
        today = date.today()

        # Build a JSON-serializable summary of holdings
        holdings_json = [
            {
                "symbol": h.symbol,
                "quantity": str(h.quantity),
                "avg_cost_basis": str(h.avg_cost_basis),
                "current_price": str(h.current_price) if h.current_price else None,
                "market_value": str(h.market_value) if h.market_value else None,
                "unrealized_pnl": str(h.unrealized_pnl) if h.unrealized_pnl is not None else None,
                "weight": str(h.weight) if h.weight else None,
            }
            for h in valuation.holdings
        ]

        # Compute daily P&L by comparing against yesterday's snapshot
        daily_pnl = await self._compute_daily_pnl(portfolio_id, valuation.total_value)

        # Upsert snapshot (unique on portfolio_id + snapshot_date)
        stmt = pg_insert(PortfolioSnapshotModel).values(
            portfolio_id=portfolio_id,
            total_value=valuation.total_value,
            total_cost=valuation.total_cost,
            daily_pnl=daily_pnl,
            snapshot_date=today,
            holdings_json=holdings_json,
            created_at=datetime.now(timezone.utc),
        )
        stmt = stmt.on_conflict_do_update(
            constraint="uq_snapshots_portfolio_date",
            set_={
                "total_value": stmt.excluded.total_value,
                "total_cost": stmt.excluded.total_cost,
                "daily_pnl": stmt.excluded.daily_pnl,
                "holdings_json": stmt.excluded.holdings_json,
            },
        )
        await self._session.execute(stmt)
        await self._session.commit()

        await logger.ainfo(
            "snapshot_taken",
            portfolio_id=str(portfolio_id),
            total_value=str(valuation.total_value),
            date=str(today),
        )

    async def run_daily_snapshots(self) -> int:
        """Take a snapshot for every portfolio in the system.

        Returns the number of snapshots successfully taken.
        """
        stmt = select(PortfolioModel.id)
        result = await self._session.execute(stmt)
        portfolio_ids: list[UUID] = list(result.scalars().all())

        success_count = 0
        for pid in portfolio_ids:
            try:
                await self.take_snapshot(pid)
                success_count += 1
            except Exception:
                await logger.aexception(
                    "snapshot_failed",
                    portfolio_id=str(pid),
                )

        await logger.ainfo(
            "daily_snapshots_complete",
            total=len(portfolio_ids),
            success=success_count,
            failed=len(portfolio_ids) - success_count,
        )
        return success_count

    async def _compute_daily_pnl(
        self,
        portfolio_id: UUID,
        current_value: Decimal,
    ) -> Decimal:
        """Compute the daily P&L by comparing against the most recent snapshot.

        If no prior snapshot exists, daily P&L defaults to ``0``.
        """
        stmt = (
            select(PortfolioSnapshotModel.total_value)
            .where(PortfolioSnapshotModel.portfolio_id == portfolio_id)
            .where(PortfolioSnapshotModel.snapshot_date < date.today())
            .order_by(PortfolioSnapshotModel.snapshot_date.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        prev_value = result.scalar_one_or_none()

        if prev_value is not None:
            return current_value - prev_value
        return Decimal("0")
