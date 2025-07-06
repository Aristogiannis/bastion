"""Risk calculation orchestrator.

Coordinates multiple VaR strategies and computes the full suite of
portfolio risk metrics (volatility, Sharpe, Sortino, beta, drawdown, etc.)
from historical return data.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import structlog

from src.domain.models.risk_metrics import (
    PortfolioWeights,
    ReturnSeries,
    RiskMetrics,
    VaRResult,
)
from src.domain.services.var_strategies.base import VaRStrategy

logger = structlog.get_logger(__name__)

TRADING_DAYS_PER_YEAR = 252
DEFAULT_RISK_FREE_RATE = 0.04  # 4% annual


class RiskCalculationService:
    """Orchestrates risk metric computation for a portfolio.

    Uses the Strategy pattern for VaR calculation — accepts a list
    of VaR strategies and runs them all against the same return series.
    """

    def __init__(
        self,
        var_strategies: list[VaRStrategy],
        risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
    ) -> None:
        self._var_strategies = var_strategies
        self._risk_free_rate = risk_free_rate

    def calculate(
        self,
        portfolio_id: str,
        portfolio_returns: ReturnSeries,
        benchmark_returns: ReturnSeries | None = None,
        portfolio_value: float = 100000.0,
        confidence_levels: list[float] | None = None,
    ) -> RiskMetrics:
        """Compute comprehensive risk metrics for a portfolio.

        Args:
            portfolio_id: Identifier of the portfolio.
            portfolio_returns: Daily return series for the portfolio.
            benchmark_returns: Daily return series for benchmark (SPY).
            portfolio_value: Current portfolio market value.
            confidence_levels: VaR confidence levels (default: [0.95, 0.99]).

        Returns:
            Complete RiskMetrics with all computed values.
        """
        if confidence_levels is None:
            confidence_levels = [0.95, 0.99]

        returns = np.array(portfolio_returns.returns)
        prices = (
            np.array(portfolio_returns.prices)
            if portfolio_returns.prices
            else None
        )

        # ── VaR calculations ──────────────────────────────
        var_results: list[VaRResult] = []
        for strategy in self._var_strategies:
            for cl in confidence_levels:
                try:
                    result = strategy.calculate(
                        returns=returns,
                        confidence_level=cl,
                        portfolio_value=portfolio_value,
                    )
                    var_results.append(result)
                except Exception as e:
                    logger.warning(
                        "var_calculation_failed",
                        method=strategy.method,
                        confidence=cl,
                        error=str(e),
                    )

        # ── Basic return statistics ───────────────────────
        total_return = float(np.prod(1 + returns) - 1)
        n_days = len(returns)
        annualized_return = float(
            (1 + total_return) ** (TRADING_DAYS_PER_YEAR / max(n_days, 1)) - 1
        )

        # ── Volatility ────────────────────────────────────
        daily_vol = float(np.std(returns, ddof=1))
        annual_vol = daily_vol * np.sqrt(TRADING_DAYS_PER_YEAR)

        # ── Sharpe ratio ──────────────────────────────────
        daily_rf = self._risk_free_rate / TRADING_DAYS_PER_YEAR
        excess_returns = returns - daily_rf
        sharpe = (
            float(np.mean(excess_returns))
            / float(np.std(excess_returns, ddof=1))
            * np.sqrt(TRADING_DAYS_PER_YEAR)
            if np.std(excess_returns, ddof=1) > 0
            else 0.0
        )

        # ── Sortino ratio ─────────────────────────────────
        downside_returns = excess_returns[excess_returns < 0]
        downside_dev = (
            float(np.std(downside_returns, ddof=1))
            if len(downside_returns) > 1
            else daily_vol
        )
        sortino = (
            float(np.mean(excess_returns))
            / downside_dev
            * np.sqrt(TRADING_DAYS_PER_YEAR)
            if downside_dev > 0
            else 0.0
        )

        # ── Drawdown analysis ─────────────────────────────
        max_dd, max_dd_duration = self._compute_drawdown(returns, prices)

        # ── Calmar ratio ──────────────────────────────────
        calmar = (
            annualized_return / abs(max_dd) if abs(max_dd) > 1e-10 else 0.0
        )

        # ── Beta and Alpha (if benchmark provided) ────────
        beta = 0.0
        alpha = 0.0
        info_ratio = 0.0
        benchmark_return = 0.0

        if benchmark_returns and len(benchmark_returns.returns) > 0:
            bench = np.array(benchmark_returns.returns)
            # Align lengths
            min_len = min(len(returns), len(bench))
            r = returns[-min_len:]
            b = bench[-min_len:]

            cov_rb = np.cov(r, b, ddof=1)
            var_b = cov_rb[1, 1]
            beta = float(cov_rb[0, 1] / var_b) if var_b > 0 else 0.0

            benchmark_return = float(np.prod(1 + b) - 1)
            alpha = annualized_return - beta * (
                (1 + benchmark_return) ** (TRADING_DAYS_PER_YEAR / min_len) - 1
            )

            # Information ratio = excess return / tracking error
            tracking_diff = r - b
            tracking_error = float(np.std(tracking_diff, ddof=1)) * np.sqrt(
                TRADING_DAYS_PER_YEAR
            )
            info_ratio = (
                (annualized_return - (
                    (1 + benchmark_return) ** (TRADING_DAYS_PER_YEAR / min_len) - 1
                ))
                / tracking_error
                if tracking_error > 0
                else 0.0
            )

        # ── Distribution shape ────────────────────────────
        skewness = float(_skewness(returns))
        kurtosis = float(_kurtosis(returns))

        logger.info(
            "risk_metrics_calculated",
            portfolio_id=portfolio_id,
            n_days=n_days,
            annual_vol=round(annual_vol, 4),
            sharpe=round(sharpe, 3),
            var_count=len(var_results),
        )

        return RiskMetrics(
            portfolio_id=portfolio_id,
            calculated_at=datetime.utcnow(),
            var_results=var_results,
            volatility_annual=annual_vol,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            beta=beta,
            alpha=alpha,
            max_drawdown=max_dd,
            max_drawdown_duration_days=max_dd_duration,
            calmar_ratio=calmar,
            information_ratio=info_ratio,
            total_return=total_return,
            annualized_return=annualized_return,
            skewness=skewness,
            kurtosis=kurtosis,
        )

    @staticmethod
    def _compute_drawdown(
        returns: np.ndarray, prices: np.ndarray | None
    ) -> tuple[float, int]:
        """Compute maximum drawdown and its duration.

        Returns (max_drawdown_percent, duration_in_days).
        """
        if prices is not None and len(prices) > 0:
            cumulative = prices
        else:
            # Build a price index from returns
            cumulative = np.cumprod(1 + returns)

        peak = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - peak) / peak

        max_dd = float(np.min(drawdown))

        # Duration: longest streak where we haven't recovered to peak
        max_duration = 0
        current_duration = 0
        for dd in drawdown:
            if dd < 0:
                current_duration += 1
                max_duration = max(max_duration, current_duration)
            else:
                current_duration = 0

        return max_dd, max_duration


def _skewness(x: np.ndarray) -> float:
    """Sample skewness (Fisher's definition)."""
    n = len(x)
    if n < 3:
        return 0.0
    mean = np.mean(x)
    std = np.std(x, ddof=1)
    if std == 0:
        return 0.0
    return float(
        n / ((n - 1) * (n - 2)) * np.sum(((x - mean) / std) ** 3)
    )


def _kurtosis(x: np.ndarray) -> float:
    """Excess kurtosis (0 for normal distribution)."""
    n = len(x)
    if n < 4:
        return 0.0
    mean = np.mean(x)
    std = np.std(x, ddof=1)
    if std == 0:
        return 0.0
    m4 = float(np.mean((x - mean) ** 4))
    return m4 / (std**4) - 3.0
