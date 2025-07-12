"""Data transfer objects for risk analytics API."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.domain.models.risk_metrics import VaRMethod


class VaRResponse(BaseModel):
    method: str
    confidence_level: float
    var_absolute: float
    var_percent: float
    cvar: float
    holding_period_days: int


class RiskMetricsResponse(BaseModel):
    portfolio_id: str
    calculated_at: str
    var_results: list[VaRResponse]
    volatility_annual: float
    sharpe_ratio: float
    sortino_ratio: float
    beta: float
    alpha: float
    max_drawdown: float
    max_drawdown_duration_days: int
    calmar_ratio: float
    information_ratio: float
    total_return: float
    annualized_return: float
    skewness: float
    kurtosis: float


class CorrelationResponse(BaseModel):
    symbols: list[str]
    matrix: list[list[float]]


class BacktestRequest(BaseModel):
    portfolio_id: str
    start_date: str
    end_date: str
    initial_capital: float = 100000.0
    target_weights: dict[str, float]
    rebalance_frequency: str = "monthly"
    transaction_cost_bps: float = 10.0


class BacktestSnapshotResponse(BaseModel):
    date: str
    portfolio_value: float
    benchmark_value: float


class BacktestResponse(BaseModel):
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    benchmark_return: float
    alpha: float
    beta: float
    total_trades: int
    total_transaction_costs: float
    snapshots: list[BacktestSnapshotResponse]


class OptimizeRequest(BaseModel):
    portfolio_id: str
    min_weight: float = 0.0
    max_weight: float = 1.0
    risk_free_rate: float = 0.04
    num_portfolios: int = Field(default=50, ge=10, le=200)


class OptimalPortfolioResponse(BaseModel):
    weights: dict[str, float]
    expected_return: float
    volatility: float
    sharpe_ratio: float


class EfficientFrontierResponse(BaseModel):
    symbols: list[str]
    portfolios: list[OptimalPortfolioResponse]
    min_variance: OptimalPortfolioResponse | None
    max_sharpe: OptimalPortfolioResponse | None
