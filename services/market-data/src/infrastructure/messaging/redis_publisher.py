"""Redis Pub/Sub publisher for price update events.

Wraps the shared RedisEventBus to provide a domain-specific interface
for publishing price update events to the `market.prices.{SYMBOL}` channels.
"""

from __future__ import annotations

import structlog

from bastion_common.events.event_bus import EventBus
from src.domain.events.price_updated import PriceUpdatedEvent
from src.domain.models.quote import Quote

logger = structlog.get_logger(__name__)


class PriceEventPublisher:
    """Publishes price update events via the shared event bus.

    Translates domain Quote objects into PriceUpdatedEvent messages
    and publishes them to ``market.prices.{symbol}`` channels.

    Args:
        event_bus: The event bus implementation (Redis or in-memory for tests).
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_price_update(self, quote: Quote) -> None:
        """Create a PriceUpdatedEvent from a quote and publish it.

        The event is routed to the ``market.prices.{symbol}`` channel,
        where downstream services (portfolio, insight) can subscribe.
        """
        event = PriceUpdatedEvent(
            symbol=quote.symbol,
            price=quote.price,
            change=quote.change,
            change_percent=quote.change_percent,
            volume=quote.volume,
            quote_timestamp=quote.timestamp,
        )

        await self._event_bus.publish(event)

        await logger.ainfo(
            "price_update_published",
            symbol=quote.symbol,
            price=str(quote.price),
            channel=event.channel,
        )
