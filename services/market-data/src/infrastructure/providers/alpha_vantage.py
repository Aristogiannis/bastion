"""Alpha Vantage API implementation of the DataProvider interface.

Alpha Vantage provides free stock/crypto market data with rate limits:
- Free tier: 25 requests/day, 5 requests/minute
- Premium: higher limits

This implementation handles API response parsing, error mapping,
and graceful degradation when limits are hit.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

import httpx
import structlog

from src.application.interfaces.data_provider import DataProvider, DataProviderError
from src.domain.models.quote import HistoricalBar, Quote

logger = structlog.get_logger(__name__)

ALPHA_VANTAGE_BASE_URL = "https://www.alphavantage.co/query"


class AlphaVantageProvider(DataProvider):
    """Market data provider using the Alpha Vantage REST API."""

    def __init__(self, api_key: str, base_url: str = ALPHA_VANTAGE_BASE_URL) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._client = httpx.AsyncClient(timeout=30.0)

    async def get_quote(self, symbol: str) -> Quote:
        """Fetch a real-time quote from Alpha Vantage GLOBAL_QUOTE endpoint."""
        params = {
            "function": "GLOBAL_QUOTE",
            "symbol": symbol.upper(),
            "apikey": self._api_key,
        }

        data = await self._request(params)

        if "Global Quote" not in data or not data["Global Quote"]:
            raise DataProviderError(
                "alpha_vantage",
                f"No quote data returned for {symbol}",
            )

        gq = data["Global Quote"]
        try:
            return Quote(
                symbol=gq["01. symbol"],
                price=Decimal(gq["05. price"]),
                change=Decimal(gq["09. change"]),
                change_percent=Decimal(gq["10. change percent"].rstrip("%")),
                volume=int(gq["06. volume"]),
                timestamp=datetime.now(UTC),
            )
        except (KeyError, InvalidOperation, ValueError) as e:
            raise DataProviderError(
                "alpha_vantage",
                f"Failed to parse quote for {symbol}: {e}",
            ) from e

    async def get_batch_quotes(self, symbols: list[str]) -> list[Quote]:
        """Fetch quotes for multiple symbols sequentially.

        Alpha Vantage doesn't have a true batch endpoint for GLOBAL_QUOTE,
        so we fetch one at a time respecting rate limits.
        """
        quotes: list[Quote] = []
        for symbol in symbols:
            try:
                quote = await self.get_quote(symbol)
                quotes.append(quote)
            except DataProviderError:
                logger.warning("batch_quote_failed", symbol=symbol)
                continue
        return quotes

    async def get_historical(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[HistoricalBar]:
        """Fetch daily historical data from TIME_SERIES_DAILY_ADJUSTED."""
        params = {
            "function": "TIME_SERIES_DAILY_ADJUSTED",
            "symbol": symbol.upper(),
            "outputsize": "full",
            "apikey": self._api_key,
        }

        data = await self._request(params)

        ts_key = "Time Series (Daily)"
        if ts_key not in data:
            raise DataProviderError(
                "alpha_vantage",
                f"No historical data returned for {symbol}",
            )

        bars: list[HistoricalBar] = []
        for date_str, values in data[ts_key].items():
            bar_date = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=UTC)

            if bar_date < start_date or bar_date > end_date:
                continue

            try:
                bars.append(
                    HistoricalBar(
                        symbol=symbol.upper(),
                        date=bar_date,
                        open=Decimal(values["1. open"]),
                        high=Decimal(values["2. high"]),
                        low=Decimal(values["3. low"]),
                        close=Decimal(values["4. close"]),
                        adjusted_close=Decimal(values["5. adjusted close"]),
                        volume=int(values["6. volume"]),
                    )
                )
            except (KeyError, InvalidOperation, ValueError) as e:
                logger.warning(
                    "bar_parse_failed",
                    symbol=symbol,
                    date=date_str,
                    error=str(e),
                )
                continue

        bars.sort(key=lambda b: b.date)

        logger.info(
            "historical_fetched",
            symbol=symbol,
            bar_count=len(bars),
            provider="alpha_vantage",
        )

        return bars

    async def _request(self, params: dict[str, str]) -> dict:
        """Make an HTTP request to Alpha Vantage with error handling."""
        try:
            response = await self._client.get(self._base_url, params=params)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as e:
            raise DataProviderError(
                "alpha_vantage",
                f"HTTP {e.response.status_code}: {e.response.text}",
            ) from e
        except httpx.RequestError as e:
            raise DataProviderError(
                "alpha_vantage",
                f"Request failed: {e}",
            ) from e

        if "Error Message" in data:
            raise DataProviderError("alpha_vantage", data["Error Message"])

        if "Note" in data:
            raise DataProviderError(
                "alpha_vantage",
                f"Rate limit reached: {data['Note']}",
            )

        return data

    async def close(self) -> None:
        """Close the HTTP client connection."""
        await self._client.aclose()
