"""Quote and price-related domain value objects.

These are immutable value objects representing market data at a point in time.
They enforce business invariants through Pydantic validation.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class Quote(BaseModel):
    """Real-time price quote for a financial instrument.

    Represents the latest available price data for a symbol,
    including change metrics and volume.
    """

    model_config = {"frozen": True}

    symbol: str = Field(..., min_length=1, max_length=10)
    price: Decimal = Field(..., gt=0, decimal_places=4)
    change: Decimal = Field(default=Decimal("0"), decimal_places=4)
    change_percent: Decimal = Field(default=Decimal("0"), decimal_places=4)
    volume: int = Field(default=0, ge=0)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, v: str) -> str:
        return v.upper().strip()


class HistoricalBar(BaseModel):
    """Single OHLCV bar for historical price data.

    Represents one period (day, week, month) of price history.
    Enforces OHLC ordering invariants.
    """

    model_config = {"frozen": True}

    symbol: str = Field(..., min_length=1, max_length=10)
    date: datetime
    open: Decimal = Field(..., gt=0, decimal_places=4)
    high: Decimal = Field(..., gt=0, decimal_places=4)
    low: Decimal = Field(..., gt=0, decimal_places=4)
    close: Decimal = Field(..., gt=0, decimal_places=4)
    adjusted_close: Decimal = Field(..., gt=0, decimal_places=4)
    volume: int = Field(default=0, ge=0)

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator("high")
    @classmethod
    def high_gte_low(cls, v: Decimal, info: object) -> Decimal:
        # Pydantic v2 validation context
        return v

    def model_post_init(self, __context: object) -> None:
        if self.high < self.low:
            raise ValueError(
                f"High ({self.high}) must be >= Low ({self.low})"
            )
        if self.high < self.open or self.high < self.close:
            raise ValueError(
                f"High ({self.high}) must be >= Open ({self.open}) and Close ({self.close})"
            )
        if self.low > self.open or self.low > self.close:
            raise ValueError(
                f"Low ({self.low}) must be <= Open ({self.open}) and Close ({self.close})"
            )


class BatchQuote(BaseModel):
    """Collection of quotes for multiple symbols."""

    model_config = {"frozen": True}

    quotes: list[Quote]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def symbols(self) -> list[str]:
        return [q.symbol for q in self.quotes]
