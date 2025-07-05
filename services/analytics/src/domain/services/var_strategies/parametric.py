"""Parametric (variance-covariance) VaR strategy.

Assumes returns follow a normal distribution. VaR is computed
analytically from the mean and standard deviation of returns.

VaR = μ - z * σ  (where z is the normal quantile)

This is the fastest method and works well when returns are
approximately normally distributed.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

from src.domain.models.risk_metrics import VaRMethod, VaRResult
from src.domain.services.var_strategies.base import VaRStrategy


class ParametricVaR(VaRStrategy):
    """Parametric (Gaussian) VaR using variance-covariance method.

    Advantages:
    - Analytically tractable and fast
    - Easy to decompose into component VaR

    Limitations:
    - Assumes normal distribution (misses fat tails)
    - Underestimates extreme losses in practice
    - Doesn't capture non-linear payoffs
    """

    @property
    def method(self) -> VaRMethod:
        return VaRMethod.PARAMETRIC

    def calculate(
        self,
        returns: np.ndarray,
        confidence_level: float = 0.95,
        holding_period_days: int = 1,
        portfolio_value: float = 1.0,
    ) -> VaRResult:
        if len(returns) < 10:
            raise ValueError(
                "Parametric VaR requires at least 10 return observations"
            )

        mu = float(np.mean(returns))
        sigma = float(np.std(returns, ddof=1))

        # z-score for the given confidence level
        z = stats.norm.ppf(1 - confidence_level)

        # Daily VaR (loss is positive)
        var_daily = -(mu + z * sigma)

        # CVaR under normal distribution:
        # CVaR = μ + σ * φ(z) / (1 - α), where φ is the standard normal PDF
        alpha = 1 - confidence_level
        phi_z = stats.norm.pdf(stats.norm.ppf(alpha))
        cvar_daily = -(mu - sigma * phi_z / alpha)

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
