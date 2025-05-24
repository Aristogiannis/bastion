"""Portfolio valuation domain service.

Enriches raw holdings with live market prices to produce a full
portfolio valuation snapshot, including per-holding P&L and weight.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from src.application.interfaces.price_service import PriceService
from src.domain.models.holding import Holding, HoldingDetail
from src.domain.repositories.holding_repository import HoldingRepository


class PortfolioValuation(BaseModel):
    """Complete point-in-time valuation of a portfolio."""

    portfolio_id: UUID
    total_value: Decimal = Decimal("0")
    total_cost: Decimal = Decimal("0")
    total_pnl: Decimal = Decimal("0")
    daily_pnl: Decimal | None = None
    holdings: list[HoldingDetail] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PortfolioValuationService:
    """Calculates portfolio valuations by combining holdings with live prices.

    Parameters
    ----------
    holding_repository:
        Repository for reading portfolio holdings.
    price_service:
        Adapter for fetching current market prices.
    """

    def __init__(
        self,
        holding_repository: HoldingRepository,
        price_service: PriceService,
    ) -> None:
        self._holding_repo = holding_repository
        self._price_service = price_service

    async def calculate_valuation(self, portfolio_id: UUID) -> PortfolioValuation:
        """Build a full valuation for the given portfolio.

        Steps:
        1. Load all holdings for the portfolio.
        2. Fetch current prices for every held symbol.
        3. Compute market value, unrealized P&L, and weight per holding.
        4. Aggregate into portfolio-level totals.

        Missing prices are handled gracefully -- the holding is included
        with ``current_price``, ``market_value``, ``unrealized_pnl``,
        and ``weight`` set to ``None``.
        """
        holdings: list[Holding] = await self._holding_repo.get_by_portfolio_id(
            portfolio_id
        )

        if not holdings:
            return PortfolioValuation(portfolio_id=portfolio_id)

        # Batch-fetch all prices in one call
        symbols = [h.symbol for h in holdings]
        prices = await self._price_service.get_prices(symbols)

        # First pass: compute per-holding values
        holding_details: list[HoldingDetail] = []
        total_value = Decimal("0")
        total_cost = Decimal("0")

        for h in holdings:
            current_price = prices.get(h.symbol)
            cost = h.quantity * h.avg_cost_basis
            total_cost += cost

            if current_price is not None:
                market_value = h.quantity * current_price
                unrealized_pnl = market_value - cost
                total_value += market_value
            else:
                market_value = None
                unrealized_pnl = None
                # Fall back to cost basis for total_value so the portfolio
                # doesn't under-report when a single price is missing.
                total_value += cost

            holding_details.append(
                HoldingDetail(
                    id=h.id,
                    symbol=h.symbol,
                    quantity=h.quantity,
                    avg_cost_basis=h.avg_cost_basis,
                    current_price=current_price,
                    market_value=market_value,
                    unrealized_pnl=unrealized_pnl,
                    weight=None,  # computed in second pass
                )
            )

        # Second pass: compute weights (requires total_value)
        if total_value > Decimal("0"):
            for detail in holding_details:
                if detail.market_value is not None:
                    detail.weight = (detail.market_value / total_value).quantize(
                        Decimal("0.0001")
                    )

        total_pnl = total_value - total_cost

        return PortfolioValuation(
            portfolio_id=portfolio_id,
            total_value=total_value,
            total_cost=total_cost,
            total_pnl=total_pnl,
            daily_pnl=None,  # requires snapshot comparison (filled by caller)
            holdings=holding_details,
        )
