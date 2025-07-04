"""Port interface for fetching portfolio data from the portfolio service."""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models.risk_metrics import PortfolioWeights


class PortfolioPort(ABC):
    """Abstract interface for retrieving portfolio information."""

    @abstractmethod
    async def get_portfolio_weights(
        self,
        portfolio_id: str,
    ) -> PortfolioWeights:
        """Fetch current allocation weights for a portfolio.

        Returns:
            PortfolioWeights mapping symbol -> weight (0-1).
        """

    @abstractmethod
    async def get_portfolio_value(
        self,
        portfolio_id: str,
    ) -> float:
        """Fetch total current market value of a portfolio."""
