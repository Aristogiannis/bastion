"""Historical simulation VaR strategy.

Estimates VaR directly from the empirical distribution of past returns.
No distributional assumptions — uses actual historical return percentiles.

This is the most intuitive VaR method: "based on the last N days,
the worst X% of outcomes lost at least this much."
"""

from __future__ import annotations

import numpy as np

from src.domain.models.risk_metrics import VaRMethod, VaRResult
from src.domain.services.var_strategies.base import VaRStrategy


class HistoricalVaR(VaRStrategy):
    """Historical simulation VaR.

    Advantages:
    - No distributional assumptions
    - Captures fat tails and non-normality naturally
    - Easy to explain

    Limitations:
    - Backward-looking only
    - Sensitive to sample period (regime changes)
    - Needs sufficient history for tail estimation
    """

    @property
    def method(self) -> VaRMethod:
        return VaRMethod.HISTORICAL

    def calculate(
        self,
        returns: np.ndarray,
        confidence_level: float = 0.95,
        holding_period_days: int = 1,
        portfolio_value: float = 1.0,
    ) -> VaRResult:
        if len(returns) < 10:
            raise ValueError(
                "Historical VaR requires at least 10 return observations"
            )

        # VaR: the (1 - confidence) quantile of the return distribution
        alpha = 1 - confidence_level
        var_daily = -float(np.percentile(returns, alpha * 100))

        # CVaR (Expected Shortfall): mean of returns below VaR threshold
        threshold = np.percentile(returns, alpha * 100)
        tail_returns = returns[returns <= threshold]
        cvar_daily = -float(np.mean(tail_returns)) if len(tail_returns) > 0 else var_daily

        # Scale to holding period
        var_scaled = self._scale_to_holding_period(var_daily, holding_period_days)
        cvar_scaled = self._scale_to_holding_period(cvar_daily, holding_period_days)

        return VaRResult(
            method=self.method,
            confidence_level=confidence_level,
            var_percent=var_scaled,
            var_absolute=var_scaled * portfolio_value,
            cvar=cvar_scaled * portfolio_value,
            holding_period_days=holding_period_days,
        )
