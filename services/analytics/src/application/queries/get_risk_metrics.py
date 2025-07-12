"""CQRS query: retrieve risk metrics for a portfolio.

Implements the read side of CQRS — fetches cached risk metrics
if available, or triggers a fresh calculation.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import redis.asyncio as aioredis
import structlog

from src.application.dto.risk_dto import RiskMetricsResponse, VaRResponse
from src.application.interfaces.market_data_port import MarketDataPort
from src.application.interfaces.portfolio_port import PortfolioPort
from src.domain.models.risk_metrics import RiskMetrics
from src.domain.services.risk_calculator import RiskCalculationService

logger = structlog.get_logger(__name__)

CACHE_TTL = 300  # 5 minutes
CACHE_PREFIX = "risk_metrics"


class GetRiskMetricsQuery:
    """Query handler for portfolio risk metrics.

    Checks Redis cache first. If stale or missing, triggers
    a fresh calculation via the domain service.
    """

    def __init__(
        self,
        risk_calculator: RiskCalculationService,
        market_data: MarketDataPort,
        portfolio_port: PortfolioPort,
        redis: aioredis.Redis,  # type: ignore[type-arg]
    ) -> None:
        self._calculator = risk_calculator
        self._market_data = market_data
        self._portfolio = portfolio_port
        self._redis = redis

    async def execute(
        self,
        portfolio_id: str,
        force_recalculate: bool = False,
    ) -> RiskMetricsResponse:
        """Fetch risk metrics, using cache when available."""

        if not force_recalculate:
            cached = await self._get_cached(portfolio_id)
            if cached:
                logger.debug("risk_metrics_cache_hit", portfolio_id=portfolio_id)
                return cached

        logger.info("risk_metrics_calculating", portfolio_id=portfolio_id)

        # Fetch data from external services
        weights = await self._portfolio.get_portfolio_weights(portfolio_id)
        portfolio_value = await self._portfolio.get_portfolio_value(portfolio_id)

        # Build portfolio return series from weighted asset returns
        asset_returns: dict[str, list[float]] = {}
        common_dates: list[str] | None = None

        for symbol in weights.symbols:
            series = await self._market_data.get_historical_returns(symbol)
            asset_returns[symbol] = series.returns
            if common_dates is None:
                common_dates = series.dates
            else:
                # Align to common date range
                common_dates = [
                    d for d in common_dates if d in series.dates
                ]

        if not common_dates or not asset_returns:
            raise ValueError(
                f"No return data available for portfolio {portfolio_id}"
            )

        # Compute weighted portfolio returns
        import numpy as np
        from src.domain.models.risk_metrics import ReturnSeries

        n = len(common_dates)
        portfolio_daily = np.zeros(n)
        for symbol, weight in weights.weights.items():
            if symbol in asset_returns:
                returns = np.array(asset_returns[symbol][-n:])
                portfolio_daily += weight * returns

        portfolio_series = ReturnSeries(
            symbol="PORTFOLIO",
            dates=common_dates,
            returns=portfolio_daily.tolist(),
        )

        # Fetch benchmark
        benchmark = await self._market_data.get_benchmark_returns(days=n)

        # Calculate
        metrics = self._calculator.calculate(
            portfolio_id=portfolio_id,
            portfolio_returns=portfolio_series,
            benchmark_returns=benchmark,
            portfolio_value=portfolio_value,
        )

        response = self._to_response(metrics)

        # Cache result
        await self._cache_result(portfolio_id, response)

        return response

    async def _get_cached(
        self, portfolio_id: str
    ) -> RiskMetricsResponse | None:
        key = f"{CACHE_PREFIX}:{portfolio_id}"
        data = await self._redis.get(key)
        if data is None:
            return None
        try:
            return RiskMetricsResponse.model_validate_json(data)
        except Exception:
            return None

    async def _cache_result(
        self, portfolio_id: str, response: RiskMetricsResponse
    ) -> None:
        key = f"{CACHE_PREFIX}:{portfolio_id}"
        await self._redis.setex(
            key, CACHE_TTL, response.model_dump_json()
        )

    @staticmethod
    def _to_response(metrics: RiskMetrics) -> RiskMetricsResponse:
        return RiskMetricsResponse(
            portfolio_id=metrics.portfolio_id,
            calculated_at=metrics.calculated_at.isoformat(),
            var_results=[
                VaRResponse(
                    method=vr.method.value,
                    confidence_level=vr.confidence_level,
                    var_absolute=round(vr.var_absolute, 2),
                    var_percent=round(vr.var_percent, 6),
                    cvar=round(vr.cvar, 2),
                    holding_period_days=vr.holding_period_days,
                )
                for vr in metrics.var_results
            ],
            volatility_annual=round(metrics.volatility_annual, 6),
            sharpe_ratio=round(metrics.sharpe_ratio, 4),
            sortino_ratio=round(metrics.sortino_ratio, 4),
            beta=round(metrics.beta, 4),
            alpha=round(metrics.alpha, 6),
            max_drawdown=round(metrics.max_drawdown, 6),
            max_drawdown_duration_days=metrics.max_drawdown_duration_days,
            calmar_ratio=round(metrics.calmar_ratio, 4),
            information_ratio=round(metrics.information_ratio, 4),
            total_return=round(metrics.total_return, 6),
            annualized_return=round(metrics.annualized_return, 6),
            skewness=round(metrics.skewness, 4),
            kurtosis=round(metrics.kurtosis, 4),
        )
