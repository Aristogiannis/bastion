"""Data transfer objects for quote-related API responses."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class QuoteResponse(BaseModel):
    symbol: str
    price: Decimal
    change: Decimal
    change_percent: Decimal
    volume: int
    timestamp: datetime


class BatchQuoteResponse(BaseModel):
    quotes: list[QuoteResponse]
    timestamp: datetime


class HistoricalBarResponse(BaseModel):
    symbol: str
    date: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    adjusted_close: Decimal
    volume: int


class HistoricalDataResponse(BaseModel):
    symbol: str
    bars: list[HistoricalBarResponse]
    count: int


class MarketStatusResponse(BaseModel):
    exchange: str
    is_open: bool
    current_time: datetime
    next_open: datetime | None = None
    next_close: datetime | None = None
