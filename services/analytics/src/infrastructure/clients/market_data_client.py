"""HTTP adapter for the market-data service."""

from __future__ import annotations

import httpx
import structlog

from src.application.interfaces.market_data_port import MarketDataPort
from src.domain.models.risk_metrics import ReturnSeries

logger = structlog.get_logger(__name__)

BENCHMARK_SYMBOL = "SPY"


class MarketDataClient(MarketDataPort):
    """HTTP client implementing the MarketDataPort interface."""

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    async def get_historical_returns(
        self,
        symbol: str,
        days: int = 252,
    ) -> ReturnSeries:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self._base_url}/api/v1/historical/{symbol}",
                params={"days": days},
            )
            resp.raise_for_status()
            bars = resp.json()

        if not bars:
            return ReturnSeries(symbol=symbol, dates=[], returns=[])

        # Bars are sorted by date ascending
        dates: list[str] = []
        prices: list[float] = []
        returns: list[float] = []

        for i, bar in enumerate(bars):
            dates.append(bar["date"])
            close = bar["close"]
            prices.append(close)
            if i > 0:
                prev = bars[i - 1]["close"]
                ret = (close - prev) / prev if prev != 0 else 0.0
                returns.append(ret)

        # Remove the first date (no return for it)
        return ReturnSeries(
            symbol=symbol,
            dates=dates[1:],
            returns=returns,
            prices=prices[1:],
        )

    async def get_benchmark_returns(self, days: int = 252) -> ReturnSeries:
        return await self.get_historical_returns(BENCHMARK_SYMBOL, days)
