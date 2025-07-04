"""Core domain models for the analytics service."""

from src.domain.models.backtest import (
    BacktestConfig,
    BacktestResult,
    BacktestSnapshot,
    DrawdownPeriod,
    RebalanceFrequency,
)
from src.domain.models.correlation import CorrelationMatrix, CovarianceMatrix
from src.domain.models.optimization import (
    EfficientFrontier,
    OptimalPortfolio,
    OptimizationConstraints,
)
from src.domain.models.risk_metrics import (
    PortfolioWeights,
    ReturnSeries,
    RiskMetrics,
    VaRMethod,
    VaRResult,
)

__all__ = [
    "BacktestConfig",
    "BacktestResult",
    "BacktestSnapshot",
    "CorrelationMatrix",
    "CovarianceMatrix",
    "DrawdownPeriod",
    "EfficientFrontier",
    "OptimalPortfolio",
    "OptimizationConstraints",
    "PortfolioWeights",
    "RebalanceFrequency",
    "ReturnSeries",
    "RiskMetrics",
    "VaRMethod",
    "VaRResult",
]
