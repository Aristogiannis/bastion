"""Domain events for the analytics service."""

from __future__ import annotations

from bastion_common.events.base import BaseEvent


class RiskMetricsCalculatedEvent(BaseEvent):
    """Emitted when risk metrics are freshly calculated for a portfolio."""

    portfolio_id: str
    sharpe_ratio: float
    max_drawdown: float
    volatility: float

    @property
    def channel(self) -> str:
        return f"analytics.risk.{self.portfolio_id}"
