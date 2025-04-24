"""Historical data endpoints for OHLCV price bars."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from dateutil.relativedelta import relativedelta
from fastapi import APIRouter, Depends, Query

from src.api.v1.dependencies import get_historical_use_case
from src.application.dto.quote_dto import (
    HistoricalBarResponse,
    HistoricalDataResponse,
)
from src.application.use_cases.get_historical_data import GetHistoricalDataUseCase

router = APIRouter(prefix="/historical", tags=["historical"])


@router.get(
    "/{symbol}",
    response_model=HistoricalDataResponse,
    summary="Get historical OHLCV data for a symbol",
)
async def get_historical_data(
    symbol: str,
    use_case: Annotated[
        GetHistoricalDataUseCase, Depends(get_historical_use_case)
    ],
    start_date: Annotated[
        datetime | None,
        Query(
            description="Start date (ISO 8601). Defaults to 1 year ago.",
            alias="start_date",
        ),
    ] = None,
    end_date: Annotated[
        datetime | None,
        Query(
            description="End date (ISO 8601). Defaults to today.",
            alias="end_date",
        ),
    ] = None,
) -> HistoricalDataResponse:
    """Fetch historical OHLCV bars for a symbol within a date range.

    If no dates are provided the endpoint defaults to the last 1 year
    of data up to today.
    """
    now = datetime.now(UTC)

    if end_date is None:
        end_date = now
    if start_date is None:
        start_date = now - relativedelta(years=1)

    bars = await use_case.execute(symbol, start_date, end_date)

    return HistoricalDataResponse(
        symbol=symbol.upper().strip(),
        bars=[
            HistoricalBarResponse(
                symbol=bar.symbol,
                date=bar.date,
                open=bar.open,
                high=bar.high,
                low=bar.low,
                close=bar.close,
                adjusted_close=bar.adjusted_close,
                volume=bar.volume,
            )
            for bar in bars
        ],
        count=len(bars),
    )
