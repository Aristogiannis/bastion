"""Query handler for portfolio correlation matrix."""

from __future__ import annotations

import structlog

from src.application.dto.risk_dto import CorrelationResponse
from src.application.interfaces.market_data_port import MarketDataPort
from src.application.interfaces.portfolio_port import PortfolioPort
from src.domain.services.correlation_service import CorrelationService

logger = structlog.get_logger(__name__)


class GetCorrelationQuery:
    """Fetch the correlation matrix for a portfolio's holdings."""

    def __init__(
        self,
        correlation_service: CorrelationService,
        market_data: MarketDataPort,
        portfolio_port: PortfolioPort,
    ) -> None:
        self._correlation = correlation_service
        self._market_data = market_data
        self._portfolio = portfolio_port

    async def execute(self, portfolio_id: str) -> CorrelationResponse:
        weights = await self._portfolio.get_portfolio_weights(portfolio_id)
        symbols = weights.symbols

        if len(symbols) < 2:
            return CorrelationResponse(
                symbols=symbols,
                matrix=[[1.0]] if symbols else [],
            )

        returns_matrix: dict[str, list[float]] = {}
        min_len = None

        for symbol in symbols:
            series = await self._market_data.get_historical_returns(symbol)
            returns_matrix[symbol] = series.returns
            if min_len is None or len(series.returns) < min_len:
                min_len = len(series.returns)

        # Align all series to the shortest length
        if min_len:
            for sym in symbols:
                returns_matrix[sym] = returns_matrix[sym][-min_len:]

        corr = self._correlation.compute_correlation(symbols, returns_matrix)

        return CorrelationResponse(
            symbols=corr.symbols,
            matrix=[
                [round(v, 4) for v in row] for row in corr.matrix
            ],
        )
