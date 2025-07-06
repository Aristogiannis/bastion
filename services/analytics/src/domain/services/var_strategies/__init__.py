"""VaR calculation strategies (Strategy pattern)."""

from src.domain.services.var_strategies.base import VaRStrategy
from src.domain.services.var_strategies.historical import HistoricalVaR
from src.domain.services.var_strategies.monte_carlo import MonteCarloVaR
from src.domain.services.var_strategies.parametric import ParametricVaR

__all__ = [
    "HistoricalVaR",
    "MonteCarloVaR",
    "ParametricVaR",
    "VaRStrategy",
]
