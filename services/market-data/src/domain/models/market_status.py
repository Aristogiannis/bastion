"""Market status value object."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MarketStatus(BaseModel):
    """Current status of a financial exchange."""

    model_config = {"frozen": True}

    exchange: str
    is_open: bool
    current_time: datetime
    next_open: datetime | None = None
    next_close: datetime | None = None
    timezone: str = "US/Eastern"
