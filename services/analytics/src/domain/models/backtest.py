"""Backtesting result models."""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class RebalanceFrequency(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUALLY = "annually"
    NONE = "none"


class BacktestConfig(BaseModel):
    """Configuration for a backtest run."""

    portfolio_id: str
    start_date: date
    end_date: date
    initial_capital: float = 100000.0
    target_weights: dict[str, float] = Field(
        description="Symbol -> target allocation weight"
    )
    rebalance_frequency: RebalanceFrequency = RebalanceFrequency.MONTHLY
    transaction_cost_bps: float = Field(
        default=10.0,
        description="Transaction cost in basis points (10 bps = 0.1%)",
    )


class BacktestSnapshot(BaseModel):
    """Single day snapshot during a backtest."""

    date: str
    portfolio_value: float
    benchmark_value: float
    cash: float
    positions: dict[str, float] = Field(
        description="Symbol -> market value"
    )


class DrawdownPeriod(BaseModel):
    """A single drawdown from peak to recovery."""

    peak_date: str
    trough_date: str
    recovery_date: str | None = None
    peak_value: float
    trough_value: float
    drawdown_percent: float
    duration_days: int


class BacktestResult(BaseModel):
    """Complete result of a backtest run."""

    config: BacktestConfig

    # Time series
    snapshots: list[BacktestSnapshot] = Field(default_factory=list)

    # Summary metrics
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    max_drawdown_duration_days: int
    calmar_ratio: float

    # Benchmark comparison
    benchmark_return: float
    alpha: float
    beta: float
    information_ratio: float
    tracking_error: float

    # Trade statistics
    total_trades: int
    total_transaction_costs: float
    turnover: float

    # Drawdown periods
    drawdowns: list[DrawdownPeriod] = Field(default_factory=list)
