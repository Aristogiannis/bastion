"""Risk metrics API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.v1.dependencies import get_risk_query, get_correlation_query
from src.application.dto.risk_dto import CorrelationResponse, RiskMetricsResponse
from src.application.queries.get_risk_metrics import GetRiskMetricsQuery
from src.application.queries.get_correlation import GetCorrelationQuery

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get(
    "/{portfolio_id}/risk",
    response_model=RiskMetricsResponse,
    summary="Get portfolio risk metrics",
)
async def get_risk_metrics(
    portfolio_id: str,
    force_recalculate: bool = Query(False, description="Bypass cache"),
    query: GetRiskMetricsQuery = Depends(get_risk_query),
) -> RiskMetricsResponse:
    """Compute or retrieve cached risk metrics for a portfolio.

    Returns VaR (Historical, Parametric, Monte Carlo at 95% and 99%),
    Sharpe ratio, Sortino ratio, beta, alpha, max drawdown, and more.
    """
    try:
        return await query.execute(portfolio_id, force_recalculate)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Service error: {e}")


@router.get(
    "/{portfolio_id}/correlation",
    response_model=CorrelationResponse,
    summary="Get asset correlation matrix",
)
async def get_correlation(
    portfolio_id: str,
    query: GetCorrelationQuery = Depends(get_correlation_query),
) -> CorrelationResponse:
    """Compute pairwise correlation matrix for portfolio holdings."""
    try:
        return await query.execute(portfolio_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Service error: {e}")
