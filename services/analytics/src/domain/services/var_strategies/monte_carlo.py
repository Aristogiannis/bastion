"""Monte Carlo simulation VaR strategy.

Generates thousands of possible future return scenarios by
random sampling from the fitted return distribution (Geometric
Brownian Motion with calibrated drift and volatility).

This is the most flexible VaR method — it naturally handles
non-linear instruments and can incorporate any distributional
assumptions.
"""

from __future__ import annotations

import numpy as np

from src.domain.models.risk_metrics import VaRMethod, VaRResult
from src.domain.services.var_strategies.base import VaRStrategy


class MonteCarloVaR(VaRStrategy):
    """Monte Carlo simulation VaR.

    Advantages:
    - Highly flexible — any distribution, any instrument
    - Can model non-linear payoffs (options, structured products)
    - Can incorporate time-varying volatility

    Limitations:
    - Computationally expensive
    - Results depend on the assumed model
    - Requires many simulations for stable tail estimates
    """

    def __init__(self, num_simulations: int = 10000, seed: int | None = None) -> None:
        self._num_simulations = num_simulations
        self._seed = seed

    @property
    def method(self) -> VaRMethod:
        return VaRMethod.MONTE_CARLO

    def calculate(
        self,
        returns: np.ndarray,
        confidence_level: float = 0.95,
        holding_period_days: int = 1,
        portfolio_value: float = 1.0,
    ) -> VaRResult:
        if len(returns) < 10:
            raise ValueError(
                "Monte Carlo VaR requires at least 10 return observations"
            )

        rng = np.random.default_rng(self._seed)

        # Calibrate GBM parameters from historical returns
        mu = float(np.mean(returns))
        sigma = float(np.std(returns, ddof=1))

        # Simulate future returns using GBM
        # Each simulation is a path of `holding_period_days` daily returns
        simulated_daily = rng.normal(
            mu, sigma, size=(self._num_simulations, holding_period_days)
        )

        # Compound daily returns over the holding period
        # Portfolio value after holding period = product of (1 + r_i)
        cumulative_returns = np.prod(1 + simulated_daily, axis=1) - 1

        # VaR from simulated distribution
        alpha = 1 - confidence_level
        var_percent = -float(np.percentile(cumulative_returns, alpha * 100))

        # CVaR: mean of simulated returns below VaR threshold
        threshold = np.percentile(cumulative_returns, alpha * 100)
        tail = cumulative_returns[cumulative_returns <= threshold]
        cvar_percent = -float(np.mean(tail)) if len(tail) > 0 else var_percent

        return VaRResult(
            method=self.method,
            confidence_level=confidence_level,
            var_percent=var_percent,
            var_absolute=var_percent * portfolio_value,
            cvar=cvar_percent * portfolio_value,
            holding_period_days=holding_period_days,
        )
