"""Portfolio optimization API routes."""

from __future__ import annotations

import numpy as np
from fastapi import APIRouter, Depends, HTTPException

from src.api.v1.dependencies import (
    get_correlation_service,
    get_market_data_client,
    get_optimizer,
    get_portfolio_client,
)
from src.application.dto.risk_dto import (
    EfficientFrontierResponse,
    OptimalPortfolioResponse,
    OptimizeRequest,
)
from src.application.interfaces.market_data_port import MarketDataPort
from src.application.interfaces.portfolio_port import PortfolioPort
from src.domain.models.optimization import OptimizationConstraints
from src.domain.services.correlation_service import CorrelationService
from src.domain.services.portfolio_optimizer import PortfolioOptimizer

router = APIRouter(prefix="/analytics", tags=["analytics"])

TRADING_DAYS_PER_YEAR = 252


@router.post(
    "/optimize",
    response_model=EfficientFrontierResponse,
    summary="Compute efficient frontier",
)
async def optimize_portfolio(
    request: OptimizeRequest,
    optimizer: PortfolioOptimizer = Depends(get_optimizer),
    corr_service: CorrelationService = Depends(get_correlation_service),
    market_data: MarketDataPort = Depends(get_market_data_client),
    portfolio_port: PortfolioPort = Depends(get_portfolio_client),
) -> EfficientFrontierResponse:
    """Compute the Markowitz efficient frontier for a portfolio.

    Returns optimal weight allocations across the risk-return spectrum,
    including minimum variance and maximum Sharpe ratio portfolios.
    """
    try:
        weights = await portfolio_port.get_portfolio_weights(request.portfolio_id)
        symbols = weights.symbols

        if len(symbols) < 2:
            raise HTTPException(
                status_code=400,
                detail="At least 2 holdings required for optimization",
            )

        # Fetch historical returns
        returns_matrix: dict[str, list[float]] = {}
        min_len = None
        for symbol in symbols:
            series = await market_data.get_historical_returns(symbol)
            returns_matrix[symbol] = series.returns
            if min_len is None or len(series.returns) < min_len:
                min_len = len(series.returns)

        # Align series
        if min_len:
            for sym in symbols:
                returns_matrix[sym] = returns_matrix[sym][-min_len:]

        # Compute expected returns (annualized mean)
        expected_returns = np.array([
            float(np.mean(returns_matrix[s])) * TRADING_DAYS_PER_YEAR
            for s in symbols
        ])

        # Compute covariance matrix
        cov = corr_service.compute_covariance(
            symbols, returns_matrix, annualize=True
        )
        cov_matrix = np.array(cov.matrix)

        constraints = OptimizationConstraints(
            min_weight=request.min_weight,
            max_weight=request.max_weight,
            risk_free_rate=request.risk_free_rate,
        )

        frontier = optimizer.optimize(
            symbols=symbols,
            expected_returns=expected_returns,
            cov_matrix=cov_matrix,
            constraints=constraints,
            num_portfolios=request.num_portfolios,
        )

        def _to_response(p) -> OptimalPortfolioResponse:
            return OptimalPortfolioResponse(
                weights=p.weights,
                expected_return=p.expected_return,
                volatility=p.volatility,
                sharpe_ratio=p.sharpe_ratio,
            )

        return EfficientFrontierResponse(
            symbols=frontier.symbols,
            portfolios=[_to_response(p) for p in frontier.portfolios],
            min_variance=_to_response(frontier.min_variance_portfolio)
            if frontier.min_variance_portfolio
            else None,
            max_sharpe=_to_response(frontier.max_sharpe_portfolio)
            if frontier.max_sharpe_portfolio
            else None,
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Optimization error: {e}")
