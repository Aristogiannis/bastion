"""Unit tests for the Holding domain model and DTOs."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from src.domain.models.holding import Holding, HoldingDetail


class TestHolding:
    """Tests for the core Holding entity."""

    def test_holding_creation_with_valid_data(self) -> None:
        """Holding can be created with all required fields."""
        holding_id = uuid4()
        portfolio_id = uuid4()
        now = datetime.now(timezone.utc)

        holding = Holding(
            id=holding_id,
            portfolio_id=portfolio_id,
            symbol="AAPL",
            quantity=Decimal("100"),
            avg_cost_basis=Decimal("150.00"),
            updated_at=now,
        )

        assert holding.id == holding_id
        assert holding.portfolio_id == portfolio_id
        assert holding.symbol == "AAPL"
        assert holding.quantity == Decimal("100")
        assert holding.avg_cost_basis == Decimal("150.00")
        assert holding.updated_at == now

    def test_holding_defaults(self) -> None:
        """Holding defaults quantity and avg_cost_basis to zero."""
        holding = Holding(
            portfolio_id=uuid4(),
            symbol="MSFT",
        )

        assert holding.quantity == Decimal("0")
        assert holding.avg_cost_basis == Decimal("0")
        assert holding.id is not None
        assert holding.updated_at is not None

    def test_symbol_normalization_uppercase(self) -> None:
        """Holding symbol is normalized to uppercase."""
        holding = Holding(
            portfolio_id=uuid4(),
            symbol="goog",
        )

        assert holding.symbol == "GOOG"

    def test_symbol_normalization_strips_whitespace(self) -> None:
        """Holding symbol is stripped of leading/trailing whitespace."""
        holding = Holding(
            portfolio_id=uuid4(),
            symbol="  tsla  ",
        )

        assert holding.symbol == "TSLA"


class TestHoldingDetail:
    """Tests for the HoldingDetail response DTO."""

    def test_holding_detail_with_market_data(self) -> None:
        """HoldingDetail accepts all market data enrichment fields."""
        detail = HoldingDetail(
            id=uuid4(),
            symbol="NVDA",
            quantity=Decimal("50"),
            avg_cost_basis=Decimal("200.00"),
            current_price=Decimal("800.00"),
            market_value=Decimal("40000.00"),
            unrealized_pnl=Decimal("30000.00"),
            weight=Decimal("0.4500"),
        )

        assert detail.current_price == Decimal("800.00")
        assert detail.market_value == Decimal("40000.00")
        assert detail.unrealized_pnl == Decimal("30000.00")
        assert detail.weight == Decimal("0.4500")

    def test_holding_detail_without_market_data(self) -> None:
        """HoldingDetail defaults market data fields to None."""
        detail = HoldingDetail(
            id=uuid4(),
            symbol="AMZN",
            quantity=Decimal("10"),
            avg_cost_basis=Decimal("180.00"),
        )

        assert detail.current_price is None
        assert detail.market_value is None
        assert detail.unrealized_pnl is None
        assert detail.weight is None

    def test_holding_detail_partial_market_data(self) -> None:
        """HoldingDetail can have some market fields set and others None."""
        detail = HoldingDetail(
            id=uuid4(),
            symbol="META",
            quantity=Decimal("25"),
            avg_cost_basis=Decimal("300.00"),
            current_price=Decimal("500.00"),
            market_value=Decimal("12500.00"),
            # unrealized_pnl and weight intentionally omitted
        )

        assert detail.current_price == Decimal("500.00")
        assert detail.market_value == Decimal("12500.00")
        assert detail.unrealized_pnl is None
        assert detail.weight is None
