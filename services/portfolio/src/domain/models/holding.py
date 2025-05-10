"""Holding domain model and DTOs."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class Holding(BaseModel):
    """A position in a financial instrument within a portfolio.

    Tracks the quantity held and the average cost basis for P&L
    calculations.
    """

    id: UUID = Field(default_factory=uuid4)
    portfolio_id: UUID
    symbol: str = Field(..., max_length=10)
    quantity: Decimal = Field(default=Decimal("0"))
    avg_cost_basis: Decimal = Field(default=Decimal("0"))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, v: str) -> str:
        return v.strip().upper()


class HoldingDetail(BaseModel):
    """Response DTO enriched with live market data."""

    id: UUID
    symbol: str
    quantity: Decimal
    avg_cost_basis: Decimal
    current_price: Decimal | None = None
    market_value: Decimal | None = None
    unrealized_pnl: Decimal | None = None
    weight: Decimal | None = None
