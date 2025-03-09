"""Base event definitions for the Bastion event-driven architecture.

All inter-service events inherit from BaseEvent, which provides consistent
metadata (event ID, timestamp, correlation ID, source service) for tracing
and debugging across service boundaries.

Usage:
    class PriceUpdatedEvent(BaseEvent):
        event_type: str = "price.updated"
        symbol: str
        price: Decimal
        volume: int
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class EventMetadata(BaseModel):
    """Metadata attached to every event for tracing and debugging."""

    event_id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    correlation_id: str | None = None
    source_service: str = ""

    model_config = {"frozen": True}


class BaseEvent(BaseModel):
    """Base class for all Bastion domain events.

    Events are the primary communication mechanism between services.
    They are published to Redis Pub/Sub channels and consumed by
    interested services.
    """

    event_type: str = "base.event"
    metadata: EventMetadata = Field(default_factory=EventMetadata)

    model_config = {"frozen": True}

    @property
    def channel(self) -> str:
        """Redis Pub/Sub channel for this event.

        Override in subclasses for dynamic channel routing.
        Default: event_type with dots replaced by periods (e.g., "price.updated").
        """
        return self.event_type

    def serialize(self) -> str:
        """Serialize the event to a JSON string for publishing."""
        return self.model_dump_json()

    @classmethod
    def deserialize(cls, data: str | bytes) -> "BaseEvent":
        """Deserialize an event from a JSON string."""
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        return cls.model_validate_json(data)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BaseEvent":
        """Create an event from a dictionary."""
        return cls.model_validate(data)

    def with_correlation_id(self, correlation_id: str) -> "BaseEvent":
        """Return a copy of this event with the given correlation ID."""
        metadata = self.metadata.model_copy(update={"correlation_id": correlation_id})
        return self.model_copy(update={"metadata": metadata})

    def with_source(self, service_name: str) -> "BaseEvent":
        """Return a copy of this event with the source service set."""
        metadata = self.metadata.model_copy(update={"source_service": service_name})
        return self.model_copy(update={"metadata": metadata})
