"""Abstract base class for VaR calculation strategies.

Uses the Strategy pattern to allow swapping between different
VaR methodologies without changing the calling code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from src.domain.models.risk_metrics import VaRMethod, VaRResult


class VaRStrategy(ABC):
    """Interface for Value-at-Risk calculation strategies."""

    @property
    @abstractmethod
    def method(self) -> VaRMethod:
        """The VaR method this strategy implements."""

    @abstractmethod
    def calculate(
        self,
        returns: np.ndarray,
        confidence_level: float = 0.95,
        holding_period_days: int = 1,
        portfolio_value: float = 1.0,
    ) -> VaRResult:
        """Calculate VaR and CVaR for the given return series.

        Args:
            returns: Array of daily portfolio returns (simple, not log).
            confidence_level: Confidence level (e.g. 0.95 for 95% VaR).
            holding_period_days: Holding period in days.
            portfolio_value: Current portfolio value for dollar VaR.

        Returns:
            VaRResult with both absolute and percentage VaR.
        """

    def _scale_to_holding_period(
        self, daily_var: float, holding_period_days: int
    ) -> float:
        """Scale daily VaR to multi-day holding period (sqrt-T rule)."""
        return daily_var * np.sqrt(holding_period_days)
