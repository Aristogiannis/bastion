"""Domain events for market data changes."""

from __future__ import annotations

from decimal import Decimal
from datetime import datetime

from bastion_common.events.base import BaseEvent


class PriceUpdatedEvent(BaseEvent):
    """Emitted when a new price quote is received for a symbol.

    Consumed by:
    - Portfolio service: to update real-time portfolio valuations
    - Insight service: to evaluate alert conditions
    """

    event_type: str = "price.updated"
    symbol: str
    price: Decimal
    change: Decimal
    change_percent: Decimal
    volume: int
    quote_timestamp: datetime

    @property
    def channel(self) -> str:
        return f"market.prices.{self.symbol}"
