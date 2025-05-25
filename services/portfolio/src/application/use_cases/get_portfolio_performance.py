"""Get portfolio performance use case.

Combines portfolio metadata, holdings, and live market prices to produce
a performance summary for a requested time period.
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from bastion_common.middleware.error_handler import NotFoundError

from src.application.interfaces.price_service import PriceService
from src.domain.repositories.holding_repository import HoldingRepository
from src.domain.repositories.portfolio_repository import PortfolioRepository
from src.domain.services.portfolio_valuation import (
    PortfolioValuation,
    PortfolioValuationService,
)


class PerformanceResponse(BaseModel):
    """Response DTO for portfolio performance queries."""

    portfolio_id: UUID
    period: str
    total_return: Decimal
    total_return_percent: Decimal
    holdings_count: int
    valuation: PortfolioValuation


class GetPortfolioPerformanceUseCase:
    """Calculates the performance of a portfolio over a given period.

    Parameters
    ----------
    portfolio_repository:
        Repository for verifying portfolio existence.
    holding_repository:
        Repository for reading portfolio holdings.
    price_service:
        Adapter for fetching current market prices.
    """

    def __init__(
        self,
        portfolio_repository: PortfolioRepository,
        holding_repository: HoldingRepository,
        price_service: PriceService,
    ) -> None:
        self._portfolio_repo = portfolio_repository
        self._holding_repo = holding_repository
        self._price_service = price_service

    async def execute(
        self,
        portfolio_id: UUID,
        period: str = "1m",
    ) -> PerformanceResponse:
        """Build a performance report for the given portfolio.

        Parameters
        ----------
        portfolio_id:
            The portfolio to evaluate.
        period:
            Reporting period identifier (e.g. ``"1d"``, ``"1w"``, ``"1m"``,
            ``"3m"``, ``"1y"``, ``"all"``).  Currently used as a label
            only -- future iterations will compare against historical
            snapshots for the given window.

        Raises
        ------
        NotFoundError
            If the portfolio does not exist.
        """
        portfolio = await self._portfolio_repo.get_by_id(portfolio_id)
        if portfolio is None:
            raise NotFoundError(f"Portfolio {portfolio_id} not found")

        valuation_service = PortfolioValuationService(
            holding_repository=self._holding_repo,
            price_service=self._price_service,
        )
        valuation = await valuation_service.calculate_valuation(portfolio_id)

        # Total return = current value - total cost
        total_return = valuation.total_pnl
        total_return_percent = (
            (total_return / valuation.total_cost * Decimal("100")).quantize(
                Decimal("0.01")
            )
            if valuation.total_cost > Decimal("0")
            else Decimal("0")
        )

        return PerformanceResponse(
            portfolio_id=portfolio_id,
            period=period,
            total_return=total_return,
            total_return_percent=total_return_percent,
            holdings_count=len(valuation.holdings),
            valuation=valuation,
        )
