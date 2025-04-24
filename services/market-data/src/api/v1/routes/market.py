"""Market status endpoints."""

from __future__ import annotations

from datetime import datetime, time, timedelta

import pytz
from fastapi import APIRouter

from src.application.dto.quote_dto import MarketStatusResponse

router = APIRouter(prefix="/market", tags=["market"])

# NYSE trading hours
NYSE_OPEN = time(9, 30)
NYSE_CLOSE = time(16, 0)
NYSE_TZ = pytz.timezone("US/Eastern")

# NYSE is closed on weekends (Saturday=5, Sunday=6) and observed holidays.
# For simplicity, this implementation only checks day-of-week and hours.
# A production system would use a holiday calendar (e.g. pandas_market_calendars).


def _next_trading_open(now_et: datetime) -> datetime:
    """Calculate the next NYSE market open after *now_et*."""
    candidate = now_et.replace(
        hour=NYSE_OPEN.hour, minute=NYSE_OPEN.minute, second=0, microsecond=0
    )

    # If we are past today's open, start from tomorrow
    if now_et.time() >= NYSE_OPEN:
        candidate = candidate + timedelta(days=1)

    # Skip weekends
    while candidate.weekday() >= 5:
        candidate = candidate + timedelta(days=1)

    return candidate


def _next_trading_close(now_et: datetime) -> datetime:
    """Calculate the next NYSE market close at or after *now_et*."""
    candidate = now_et.replace(
        hour=NYSE_CLOSE.hour, minute=NYSE_CLOSE.minute, second=0, microsecond=0
    )

    # If we are past today's close, move to next trading day
    if now_et.time() >= NYSE_CLOSE:
        candidate = candidate + timedelta(days=1)

    # Skip weekends
    while candidate.weekday() >= 5:
        candidate = candidate + timedelta(days=1)

    return candidate


@router.get(
    "/status",
    response_model=MarketStatusResponse,
    summary="Check if the NYSE market is currently open",
)
async def get_market_status() -> MarketStatusResponse:
    """Determine whether the NYSE is currently open based on Eastern Time.

    Checks day-of-week and trading hours (09:30 -- 16:00 ET).
    Weekends are treated as closed; public holidays are **not** checked
    in this implementation.
    """
    now_et = datetime.now(NYSE_TZ)
    weekday = now_et.weekday()  # 0=Mon .. 6=Sun

    is_open = (
        weekday < 5  # Monday--Friday
        and NYSE_OPEN <= now_et.time() < NYSE_CLOSE
    )

    next_open = _next_trading_open(now_et) if not is_open else None
    next_close = _next_trading_close(now_et) if is_open else None

    return MarketStatusResponse(
        exchange="NYSE",
        is_open=is_open,
        current_time=now_et,
        next_open=next_open,
        next_close=next_close,
    )
