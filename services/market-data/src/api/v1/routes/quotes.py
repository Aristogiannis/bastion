"""Quote endpoints for real-time price data."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.api.v1.dependencies import get_quote_use_case
from src.application.dto.quote_dto import BatchQuoteResponse, QuoteResponse
from src.application.use_cases.get_quote import GetQuoteUseCase

router = APIRouter(prefix="/quotes", tags=["quotes"])


@router.get(
    "/batch",
    response_model=BatchQuoteResponse,
    summary="Get quotes for multiple symbols",
)
async def get_batch_quotes(
    symbols: Annotated[
        str,
        Query(description="Comma-separated list of symbols (e.g. AAPL,MSFT,GOOG)"),
    ],
    use_case: Annotated[GetQuoteUseCase, Depends(get_quote_use_case)],
) -> BatchQuoteResponse:
    """Fetch real-time quotes for multiple symbols in a single request.

    Symbols are provided as a comma-separated query parameter.
    """
    symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]

    quotes = []
    for symbol in symbol_list:
        quote = await use_case.execute(symbol)
        quotes.append(
            QuoteResponse(
                symbol=quote.symbol,
                price=quote.price,
                change=quote.change,
                change_percent=quote.change_percent,
                volume=quote.volume,
                timestamp=quote.timestamp,
            )
        )

    return BatchQuoteResponse(
        quotes=quotes,
        timestamp=datetime.now(UTC),
    )


@router.get(
    "/{symbol}",
    response_model=QuoteResponse,
    summary="Get a real-time quote for a symbol",
)
async def get_quote(
    symbol: str,
    use_case: Annotated[GetQuoteUseCase, Depends(get_quote_use_case)],
) -> QuoteResponse:
    """Fetch the latest price quote for a single symbol.

    The result is served from cache when available, falling back to
    the configured data provider on a cache miss.
    """
    quote = await use_case.execute(symbol)

    return QuoteResponse(
        symbol=quote.symbol,
        price=quote.price,
        change=quote.change,
        change_percent=quote.change_percent,
        volume=quote.volume,
        timestamp=quote.timestamp,
    )
