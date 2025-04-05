"""Symbol entity representing a tradeable financial instrument."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class AssetType(str, Enum):
    STOCK = "stock"
    ETF = "etf"
    CRYPTO = "crypto"
    INDEX = "index"


class Symbol(BaseModel):
    """A tradeable financial instrument.

    Unlike value objects (Quote, HistoricalBar), Symbol is an entity
    with identity (the symbol ticker) that can change over time
    (e.g., sector reclassification, delisting).
    """

    symbol: str = Field(..., min_length=1, max_length=10)
    name: str = Field(..., min_length=1, max_length=255)
    asset_type: AssetType
    exchange: str | None = None
    sector: str | None = None
    industry: str | None = None
    is_active: bool = True
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, v: str) -> str:
        return v.upper().strip()
