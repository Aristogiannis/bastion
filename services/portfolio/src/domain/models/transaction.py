"""Transaction domain model and DTOs."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, computed_field, field_validator


class TransactionType(StrEnum):
    """Supported transaction types."""

    BUY = "BUY"
    SELL = "SELL"
    DIVIDEND = "DIVIDEND"


class Transaction(BaseModel):
    """A recorded buy, sell, or dividend event within a portfolio.

    Represents an immutable record of an executed financial transaction
    against a specific symbol.
    """

    id: UUID = Field(default_factory=uuid4)
    portfolio_id: UUID
    symbol: str = Field(..., max_length=10)
    transaction_type: TransactionType
    quantity: Decimal = Field(..., gt=0)
    price: Decimal = Field(..., gt=0)
    fees: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = None
    executed_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, v: str) -> str:
        return v.strip().upper()


class TransactionCreate(BaseModel):
    """DTO for recording a new transaction."""

    symbol: str = Field(..., max_length=10)
    transaction_type: TransactionType
    quantity: Decimal = Field(..., gt=0)
    price: Decimal = Field(..., gt=0)
    fees: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = None
    executed_at: datetime

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, v: str) -> str:
        return v.strip().upper()


class TransactionDetail(BaseModel):
    """Response DTO with all transaction fields plus computed total cost."""

    id: UUID
    portfolio_id: UUID
    symbol: str
    transaction_type: TransactionType
    quantity: Decimal
    price: Decimal
    fees: Decimal
    notes: str | None
    executed_at: datetime
    created_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_cost(self) -> Decimal:
        """Total cost of the transaction: quantity * price + fees."""
        return self.quantity * self.price + self.fees
