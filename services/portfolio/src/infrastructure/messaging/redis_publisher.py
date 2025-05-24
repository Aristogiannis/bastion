"""Redis Pub/Sub publisher for portfolio domain events.

Wraps the shared ``EventBus`` to provide a domain-specific interface
for publishing portfolio-related events to their respective channels.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import structlog

from bastion_common.events.event_bus import EventBus
from src.domain.events.portfolio_events import (
    PortfolioUpdatedEvent,
    TransactionRecordedEvent,
)

logger = structlog.get_logger(__name__)


class PortfolioEventPublisher:
    """Publishes portfolio domain events via the shared event bus.

    Parameters
    ----------
    event_bus:
        The event bus implementation (Redis for production, in-memory for tests).
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_portfolio_updated(
        self,
        portfolio_id: UUID,
        total_value: Decimal,
        timestamp: datetime | None = None,
    ) -> None:
        """Emit a ``PortfolioUpdatedEvent``.

        Published to ``portfolio.updated.{portfolio_id}``.
        """
        event = PortfolioUpdatedEvent(
            portfolio_id=portfolio_id,
            total_value=total_value,
            timestamp=timestamp or datetime.now(timezone.utc),
        )
        await self._event_bus.publish(event)
        await logger.ainfo(
            "portfolio_updated_published",
            portfolio_id=str(portfolio_id),
            total_value=str(total_value),
            channel=event.channel,
        )

    async def publish_transaction_recorded(
        self,
        portfolio_id: UUID,
        symbol: str,
        transaction_type: str,
        quantity: Decimal,
        price: Decimal,
        timestamp: datetime | None = None,
    ) -> None:
        """Emit a ``TransactionRecordedEvent``.

        Published to ``portfolio.transaction.{portfolio_id}``.
        """
        event = TransactionRecordedEvent(
            portfolio_id=portfolio_id,
            symbol=symbol,
            transaction_type=transaction_type,
            quantity=quantity,
            price=price,
            timestamp=timestamp or datetime.now(timezone.utc),
        )
        await self._event_bus.publish(event)
        await logger.ainfo(
            "transaction_recorded_published",
            portfolio_id=str(portfolio_id),
            symbol=symbol,
            channel=event.channel,
        )
