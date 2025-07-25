"""HTTP adapter for the portfolio service."""

from __future__ import annotations

import httpx
import structlog

from src.application.interfaces.portfolio_port import PortfolioPort
from src.domain.models.risk_metrics import PortfolioWeights

logger = structlog.get_logger(__name__)


class PortfolioClient(PortfolioPort):
    """HTTP client implementing the PortfolioPort interface."""

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    async def get_portfolio_weights(
        self,
        portfolio_id: str,
    ) -> PortfolioWeights:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self._base_url}/api/v1/portfolios/{portfolio_id}/holdings"
            )
            resp.raise_for_status()
            holdings = resp.json()

        total_value = sum(
            h.get("market_value", h["quantity"] * h["average_cost"])
            for h in holdings
        )

        weights: dict[str, float] = {}
        for h in holdings:
            value = h.get("market_value", h["quantity"] * h["average_cost"])
            weights[h["symbol"]] = value / total_value if total_value > 0 else 0.0

        return PortfolioWeights(weights=weights)

    async def get_portfolio_value(self, portfolio_id: str) -> float:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self._base_url}/api/v1/portfolios/{portfolio_id}/performance"
            )
            resp.raise_for_status()
            data = resp.json()

        return data.get("total_value", 0.0)
