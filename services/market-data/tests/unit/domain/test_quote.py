"""Unit tests for Quote, HistoricalBar, and BatchQuote domain models."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from src.domain.models.quote import BatchQuote, HistoricalBar, Quote


class TestQuote:
    """Tests for the Quote value object."""

    def test_create_quote_with_valid_data(self) -> None:
        quote = Quote(
            symbol="AAPL",
            price=Decimal("185.50"),
            change=Decimal("2.30"),
            change_percent=Decimal("1.2500"),
            volume=32_000_000,
        )

        assert quote.symbol == "AAPL"
        assert quote.price == Decimal("185.50")
        assert quote.change == Decimal("2.30")
        assert quote.change_percent == Decimal("1.2500")
        assert quote.volume == 32_000_000
        assert quote.timestamp is not None

    def test_symbol_normalized_to_uppercase(self) -> None:
        quote = Quote(symbol="aapl", price=Decimal("185.50"))
        assert quote.symbol == "AAPL"

    def test_symbol_strips_whitespace(self) -> None:
        quote = Quote(symbol="  msft  ", price=Decimal("420.30"))
        assert quote.symbol == "MSFT"

    def test_defaults_for_optional_fields(self) -> None:
        quote = Quote(symbol="TSLA", price=Decimal("245.60"))
        assert quote.change == Decimal("0")
        assert quote.change_percent == Decimal("0")
        assert quote.volume == 0

    def test_quote_is_immutable(self) -> None:
        quote = Quote(symbol="AAPL", price=Decimal("185.50"))
        with pytest.raises(Exception):
            quote.price = Decimal("190.00")  # type: ignore[misc]


class TestHistoricalBar:
    """Tests for the HistoricalBar value object."""

    def _make_bar(self, **overrides: object) -> HistoricalBar:
        defaults: dict[str, object] = {
            "symbol": "AAPL",
            "date": datetime(2024, 1, 15, tzinfo=UTC),
            "open": Decimal("184.00"),
            "high": Decimal("186.50"),
            "low": Decimal("183.00"),
            "close": Decimal("185.50"),
            "adjusted_close": Decimal("185.50"),
            "volume": 45_000_000,
        }
        defaults.update(overrides)
        return HistoricalBar(**defaults)  # type: ignore[arg-type]

    def test_create_historical_bar(self) -> None:
        bar = self._make_bar()

        assert bar.symbol == "AAPL"
        assert bar.open == Decimal("184.00")
        assert bar.high == Decimal("186.50")
        assert bar.low == Decimal("183.00")
        assert bar.close == Decimal("185.50")

    def test_ohlc_invariant_high_gte_low(self) -> None:
        bar = self._make_bar()
        assert bar.high >= bar.low

    def test_ohlc_invariant_high_gte_open_and_close(self) -> None:
        bar = self._make_bar()
        assert bar.high >= bar.open
        assert bar.high >= bar.close

    def test_ohlc_invariant_low_lte_open_and_close(self) -> None:
        bar = self._make_bar()
        assert bar.low <= bar.open
        assert bar.low <= bar.close

    def test_rejects_high_less_than_low(self) -> None:
        with pytest.raises(ValueError, match="High.*must be >= Low"):
            self._make_bar(high=Decimal("180.00"), low=Decimal("183.00"))

    def test_rejects_high_less_than_open(self) -> None:
        with pytest.raises(ValueError, match="High.*must be >= Open"):
            self._make_bar(
                open=Decimal("187.00"),
                high=Decimal("186.50"),
                low=Decimal("183.00"),
                close=Decimal("185.50"),
            )

    def test_rejects_low_greater_than_close(self) -> None:
        with pytest.raises(ValueError, match="Low.*must be <= Open"):
            self._make_bar(
                open=Decimal("184.00"),
                high=Decimal("190.00"),
                low=Decimal("185.00"),
                close=Decimal("184.50"),
            )

    def test_symbol_normalized_to_uppercase(self) -> None:
        bar = self._make_bar(symbol="aapl")
        assert bar.symbol == "AAPL"


class TestBatchQuote:
    """Tests for the BatchQuote collection."""

    def test_batch_quote_with_multiple_quotes(self) -> None:
        q1 = Quote(symbol="AAPL", price=Decimal("185.50"))
        q2 = Quote(symbol="MSFT", price=Decimal("420.30"))
        batch = BatchQuote(quotes=[q1, q2])

        assert len(batch.quotes) == 2
        assert batch.symbols == ["AAPL", "MSFT"]

    def test_batch_quote_empty(self) -> None:
        batch = BatchQuote(quotes=[])
        assert len(batch.quotes) == 0
        assert batch.symbols == []

    def test_batch_quote_timestamp(self) -> None:
        batch = BatchQuote(
            quotes=[Quote(symbol="AAPL", price=Decimal("185.50"))],
        )
        assert batch.timestamp is not None
