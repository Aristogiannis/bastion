"""Core risk metric value objects for the analytics domain.

These Pydantic models represent the output of risk calculations —
they are immutable value objects, not database entities.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class VaRMethod(str, Enum):
    """Supported Value-at-Risk calculation methods."""

    HISTORICAL = "historical"
    PARAMETRIC = "parametric"
    MONTE_CARLO = "monte_carlo"


class VaRResult(BaseModel):
    """Result of a single VaR calculation."""

    method: VaRMethod
    confidence_level: float = Field(ge=0.0, le=1.0)
    var_absolute: float = Field(description="Dollar amount at risk")
    var_percent: float = Field(description="Percentage of portfolio at risk")
    cvar: float = Field(description="Conditional VaR (Expected Shortfall)")
    holding_period_days: int = Field(default=1, ge=1)


class RiskMetrics(BaseModel):
    """Comprehensive risk profile for a portfolio.

    Computed from historical returns of the portfolio's holdings,
    weighted by their current allocation.
    """

    portfolio_id: str
    calculated_at: datetime = Field(default_factory=datetime.utcnow)

    # VaR results (one per method)
    var_results: list[VaRResult] = Field(default_factory=list)

    # Portfolio-level metrics
    volatility_annual: float = Field(
        description="Annualized portfolio volatility (std dev of returns)"
    )
    sharpe_ratio: float = Field(
        description="Annualized (return - risk_free) / volatility"
    )
    sortino_ratio: float = Field(
        description="Like Sharpe, but only penalizes downside volatility"
    )
    beta: float = Field(
        description="Sensitivity to market benchmark (e.g. SPY)"
    )
    alpha: float = Field(
        description="Excess return vs benchmark after adjusting for beta"
    )
    max_drawdown: float = Field(
        description="Largest peak-to-trough decline in portfolio value"
    )
    max_drawdown_duration_days: int = Field(
        description="Number of days in the longest drawdown period"
    )
    calmar_ratio: float = Field(
        description="Annualized return / max drawdown"
    )
    information_ratio: float = Field(
        description="(Portfolio return - benchmark return) / tracking error"
    )

    # Return statistics
    total_return: float
    annualized_return: float
    skewness: float = Field(
        description="Asymmetry of return distribution"
    )
    kurtosis: float = Field(
        description="Tail heaviness of return distribution"
    )

    def primary_var(self, confidence: float = 0.95) -> VaRResult | None:
        """Get VaR result for a specific confidence level (prefers historical)."""
        for result in self.var_results:
            if (
                result.confidence_level == confidence
                and result.method == VaRMethod.HISTORICAL
            ):
                return result
        # Fallback to any method at that confidence
        for result in self.var_results:
            if result.confidence_level == confidence:
                return result
        return None


class ReturnSeries(BaseModel):
    """A time series of portfolio or asset returns.

    Used as input to risk calculations. Returns are stored
    as simple percentage returns (not log returns).
    """

    symbol: str = Field(description="Symbol or 'PORTFOLIO' for aggregate")
    dates: list[str] = Field(description="ISO date strings")
    returns: list[float] = Field(description="Daily simple returns")
    prices: list[float] = Field(
        default_factory=list,
        description="Closing prices (optional, for drawdown calculation)",
    )

    @property
    def count(self) -> int:
        return len(self.returns)

    def validate_alignment(self) -> None:
        """Ensure dates and returns have the same length."""
        if len(self.dates) != len(self.returns):
            raise ValueError(
                f"dates ({len(self.dates)}) and returns "
                f"({len(self.returns)}) must have equal length"
            )


class PortfolioWeights(BaseModel):
    """Current portfolio allocation weights."""

    weights: dict[str, float] = Field(
        description="Symbol -> weight (0-1, sums to 1)"
    )

    @property
    def symbols(self) -> list[str]:
        return list(self.weights.keys())

    def validate_weights(self) -> None:
        """Ensure weights sum to approximately 1."""
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.01:
            raise ValueError(
                f"Weights must sum to 1.0, got {total:.4f}"
            )
