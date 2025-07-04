"""Portfolio optimization models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class OptimizationConstraints(BaseModel):
    """Constraints for portfolio optimization."""

    min_weight: float = Field(
        default=0.0, ge=0.0, le=1.0,
        description="Minimum weight per asset",
    )
    max_weight: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="Maximum weight per asset",
    )
    risk_free_rate: float = Field(
        default=0.04,
        description="Annual risk-free rate for Sharpe calculation",
    )


class OptimalPortfolio(BaseModel):
    """A single point on the efficient frontier."""

    weights: dict[str, float]
    expected_return: float
    volatility: float
    sharpe_ratio: float


class EfficientFrontier(BaseModel):
    """Set of optimal portfolios across the risk-return spectrum."""

    symbols: list[str]
    portfolios: list[OptimalPortfolio] = Field(default_factory=list)
    min_variance_portfolio: OptimalPortfolio | None = None
    max_sharpe_portfolio: OptimalPortfolio | None = None
