"""Domain events for portfolio state changes.

Published to Redis Pub/Sub channels and consumed by interested services
(analytics, insight, or the portfolio WebSocket stream).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from bastion_common.events.base import BaseEvent


class PortfolioUpdatedEvent(BaseEvent):
    """Emitted when a portfolio valuation changes.

    Consumed by:
    - Analytics service: to record valuation history
    - Portfolio WebSocket stream: to push real-time updates to clients
    """

    event_type: str = "portfolio.updated"
    portfolio_id: UUID
    total_value: Decimal
    timestamp: datetime

    @property
    def channel(self) -> str:
        return f"portfolio.updated.{self.portfolio_id}"


class TransactionRecordedEvent(BaseEvent):
    """Emitted when a new transaction is recorded against a portfolio.

    Consumed by:
    - Analytics service: to update performance metrics
    - Insight service: to evaluate portfolio-based alerts
    """

    event_type: str = "portfolio.transaction"
    portfolio_id: UUID
    symbol: str
    transaction_type: str
    quantity: Decimal
    price: Decimal
    timestamp: datetime

    @property
    def channel(self) -> str:
        return f"portfolio.transaction.{self.portfolio_id}"
