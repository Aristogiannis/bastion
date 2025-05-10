"""Portfolio domain model and DTOs."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class Portfolio(BaseModel):
    """Aggregate root representing a named collection of holdings.

    A portfolio belongs to a single user and tracks positions in
    financial instruments against an optional benchmark.
    """

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    benchmark: str = Field(default="SPY", max_length=10)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Portfolio name must not be blank")
        return stripped

    @field_validator("benchmark")
    @classmethod
    def validate_benchmark(cls, v: str) -> str:
        return v.strip().upper()


class PortfolioCreate(BaseModel):
    """DTO for creating a new portfolio."""

    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    benchmark: str = Field(default="SPY", max_length=10)


class PortfolioUpdate(BaseModel):
    """DTO for updating an existing portfolio.

    All fields are optional; only supplied fields are updated.
    """

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    benchmark: str | None = Field(default=None, max_length=10)


class PortfolioSummary(BaseModel):
    """Response DTO with portfolio metadata and optional valuation data."""

    id: UUID
    name: str
    description: str | None
    benchmark: str
    created_at: datetime
    total_value: Decimal | None = None
    daily_change: Decimal | None = None
