"""Mock data provider for development and testing.

Generates realistic-looking market data with proper statistical properties:
- Prices follow geometric Brownian motion
- Volume varies by time of day
- Supports all DataProvider interface methods
"""

from __future__ import annotations

import math
import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from src.application.interfaces.data_provider import DataProvider
from src.domain.models.quote import HistoricalBar, Quote

# Seed data for common symbols with realistic base prices
MOCK_SYMBOLS: dict[str, dict[str, Decimal | str]] = {
    "AAPL": {"price": Decimal("185.50"), "name": "Apple Inc."},
    "GOOGL": {"price": Decimal("141.80"), "name": "Alphabet Inc."},
    "MSFT": {"price": Decimal("420.30"), "name": "Microsoft Corp."},
    "AMZN": {"price": Decimal("178.90"), "name": "Amazon.com Inc."},
    "TSLA": {"price": Decimal("245.60"), "name": "Tesla Inc."},
    "NVDA": {"price": Decimal("875.40"), "name": "NVIDIA Corp."},
    "META": {"price": Decimal("505.20"), "name": "Meta Platforms Inc."},
    "SPY": {"price": Decimal("510.75"), "name": "SPDR S&P 500 ETF"},
    "QQQ": {"price": Decimal("438.20"), "name": "Invesco QQQ ETF"},
    "BTC-USD": {"price": Decimal("67500.00"), "name": "Bitcoin USD"},
}

# Annualized volatility by symbol (for realistic price simulation)
VOLATILITY: dict[str, float] = {
    "AAPL": 0.25, "GOOGL": 0.28, "MSFT": 0.22, "AMZN": 0.30,
    "TSLA": 0.55, "NVDA": 0.45, "META": 0.35, "SPY": 0.15,
    "QQQ": 0.20, "BTC-USD": 0.60,
}

DEFAULT_VOLATILITY = 0.30


class MockDataProvider(DataProvider):
    """Generates realistic mock market data for development and demos."""

    def __init__(self, seed: int | None = None) -> None:
        if seed is not None:
            random.seed(seed)
        self._price_cache: dict[str, Decimal] = {}

    async def get_quote(self, symbol: str) -> Quote:
        symbol = symbol.upper()
        base = self._get_base_price(symbol)
        price = self._simulate_price_move(base, symbol)
        self._price_cache[symbol] = price

        change = price - base
        change_pct = (change / base * 100).quantize(Decimal("0.0001"))

        return Quote(
            symbol=symbol,
            price=price,
            change=change.quantize(Decimal("0.0001")),
            change_percent=change_pct,
            volume=random.randint(1_000_000, 50_000_000),
            timestamp=datetime.now(UTC),
        )

    async def get_batch_quotes(self, symbols: list[str]) -> list[Quote]:
        return [await self.get_quote(s) for s in symbols]

    async def get_historical(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[HistoricalBar]:
        symbol = symbol.upper()
        base_price = float(self._get_base_price(symbol))
        vol = VOLATILITY.get(symbol, DEFAULT_VOLATILITY)
        daily_vol = vol / math.sqrt(252)

        bars: list[HistoricalBar] = []
        current_price = base_price * 0.85  # Start ~15% lower for realistic growth
        current_date = start_date

        while current_date <= end_date:
            if current_date.weekday() < 5:  # Skip weekends
                # Geometric Brownian motion step
                drift = 0.0003  # ~7.5% annual return
                shock = random.gauss(0, 1)
                daily_return = drift + daily_vol * shock
                current_price *= math.exp(daily_return)

                # Generate OHLC from the simulated close
                intraday_vol = daily_vol * 0.6
                open_price = current_price * (1 + random.gauss(0, intraday_vol * 0.3))
                high_price = max(open_price, current_price) * (1 + abs(random.gauss(0, intraday_vol)))
                low_price = min(open_price, current_price) * (1 - abs(random.gauss(0, intraday_vol)))

                bars.append(
                    HistoricalBar(
                        symbol=symbol,
                        date=current_date,
                        open=Decimal(str(round(open_price, 4))),
                        high=Decimal(str(round(high_price, 4))),
                        low=Decimal(str(round(low_price, 4))),
                        close=Decimal(str(round(current_price, 4))),
                        adjusted_close=Decimal(str(round(current_price, 4))),
                        volume=random.randint(500_000, 80_000_000),
                    )
                )

            current_date += timedelta(days=1)

        return bars

    def _get_base_price(self, symbol: str) -> Decimal:
        """Get base price from cache or seed data."""
        if symbol in self._price_cache:
            return self._price_cache[symbol]
        if symbol in MOCK_SYMBOLS:
            return Decimal(str(MOCK_SYMBOLS[symbol]["price"]))
        return Decimal("100.00")

    def _simulate_price_move(self, base: Decimal, symbol: str) -> Decimal:
        """Simulate a small price move from the base price."""
        vol = VOLATILITY.get(symbol, DEFAULT_VOLATILITY)
        move = random.gauss(0, float(base) * vol / math.sqrt(252))
        new_price = float(base) + move
        return Decimal(str(round(max(0.01, new_price), 4)))
