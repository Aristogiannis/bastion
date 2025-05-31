"""Unit tests for the Transaction domain model and DTOs."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.domain.models.transaction import (
    Transaction,
    TransactionCreate,
    TransactionDetail,
    TransactionType,
)


class TestTransactionType:
    """Tests for the TransactionType enum."""

    def test_buy_value(self) -> None:
        assert TransactionType.BUY == "BUY"

    def test_sell_value(self) -> None:
        assert TransactionType.SELL == "SELL"

    def test_dividend_value(self) -> None:
        assert TransactionType.DIVIDEND == "DIVIDEND"

    def test_all_members(self) -> None:
        """TransactionType has exactly BUY, SELL, and DIVIDEND."""
        members = {member.value for member in TransactionType}
        assert members == {"BUY", "SELL", "DIVIDEND"}


class TestTransaction:
    """Tests for the core Transaction entity."""

    def test_transaction_creation_with_valid_data(self) -> None:
        """Transaction can be created with all required fields."""
        txn_id = uuid4()
        portfolio_id = uuid4()
        executed = datetime(2025, 6, 15, 10, 30, tzinfo=timezone.utc)

        txn = Transaction(
            id=txn_id,
            portfolio_id=portfolio_id,
            symbol="AAPL",
            transaction_type=TransactionType.BUY,
            quantity=Decimal("10"),
            price=Decimal("150.00"),
            fees=Decimal("4.95"),
            notes="Buy Apple shares",
            executed_at=executed,
        )

        assert txn.id == txn_id
        assert txn.portfolio_id == portfolio_id
        assert txn.symbol == "AAPL"
        assert txn.transaction_type == TransactionType.BUY
        assert txn.quantity == Decimal("10")
        assert txn.price == Decimal("150.00")
        assert txn.fees == Decimal("4.95")
        assert txn.notes == "Buy Apple shares"
        assert txn.executed_at == executed

    def test_transaction_symbol_normalization(self) -> None:
        """Transaction symbol is uppercased and stripped."""
        txn = Transaction(
            portfolio_id=uuid4(),
            symbol="  aapl  ",
            transaction_type=TransactionType.BUY,
            quantity=Decimal("5"),
            price=Decimal("100"),
            executed_at=datetime.now(timezone.utc),
        )

        assert txn.symbol == "AAPL"

    def test_transaction_default_fees(self) -> None:
        """Fees default to zero when not provided."""
        txn = Transaction(
            portfolio_id=uuid4(),
            symbol="MSFT",
            transaction_type=TransactionType.BUY,
            quantity=Decimal("1"),
            price=Decimal("300"),
            executed_at=datetime.now(timezone.utc),
        )

        assert txn.fees == Decimal("0")

    def test_quantity_must_be_positive(self) -> None:
        """Transaction rejects zero quantity."""
        with pytest.raises(ValidationError, match="greater than 0"):
            Transaction(
                portfolio_id=uuid4(),
                symbol="TSLA",
                transaction_type=TransactionType.BUY,
                quantity=Decimal("0"),
                price=Decimal("200"),
                executed_at=datetime.now(timezone.utc),
            )

    def test_quantity_must_not_be_negative(self) -> None:
        """Transaction rejects negative quantity."""
        with pytest.raises(ValidationError, match="greater than 0"):
            Transaction(
                portfolio_id=uuid4(),
                symbol="TSLA",
                transaction_type=TransactionType.SELL,
                quantity=Decimal("-5"),
                price=Decimal("200"),
                executed_at=datetime.now(timezone.utc),
            )

    def test_price_must_be_positive(self) -> None:
        """Transaction rejects zero price."""
        with pytest.raises(ValidationError, match="greater than 0"):
            Transaction(
                portfolio_id=uuid4(),
                symbol="GOOG",
                transaction_type=TransactionType.BUY,
                quantity=Decimal("1"),
                price=Decimal("0"),
                executed_at=datetime.now(timezone.utc),
            )

    def test_price_must_not_be_negative(self) -> None:
        """Transaction rejects negative price."""
        with pytest.raises(ValidationError, match="greater than 0"):
            Transaction(
                portfolio_id=uuid4(),
                symbol="GOOG",
                transaction_type=TransactionType.BUY,
                quantity=Decimal("1"),
                price=Decimal("-10"),
                executed_at=datetime.now(timezone.utc),
            )


class TestTransactionCreate:
    """Tests for the TransactionCreate DTO."""

    def test_transaction_create_symbol_normalization(self) -> None:
        """TransactionCreate normalizes symbol to uppercase."""
        dto = TransactionCreate(
            symbol="msft",
            transaction_type=TransactionType.SELL,
            quantity=Decimal("3"),
            price=Decimal("400"),
            executed_at=datetime.now(timezone.utc),
        )

        assert dto.symbol == "MSFT"


class TestTransactionDetail:
    """Tests for the TransactionDetail response DTO."""

    def test_total_cost_computation(self) -> None:
        """total_cost = quantity * price + fees."""
        now = datetime.now(timezone.utc)
        detail = TransactionDetail(
            id=uuid4(),
            portfolio_id=uuid4(),
            symbol="NVDA",
            transaction_type=TransactionType.BUY,
            quantity=Decimal("10"),
            price=Decimal("800.50"),
            fees=Decimal("9.99"),
            notes=None,
            executed_at=now,
            created_at=now,
        )

        expected = Decimal("10") * Decimal("800.50") + Decimal("9.99")
        assert detail.total_cost == expected

    def test_total_cost_zero_fees(self) -> None:
        """total_cost with zero fees is just quantity * price."""
        now = datetime.now(timezone.utc)
        detail = TransactionDetail(
            id=uuid4(),
            portfolio_id=uuid4(),
            symbol="AMZN",
            transaction_type=TransactionType.BUY,
            quantity=Decimal("5"),
            price=Decimal("180.00"),
            fees=Decimal("0"),
            notes=None,
            executed_at=now,
            created_at=now,
        )

        assert detail.total_cost == Decimal("900.00")
