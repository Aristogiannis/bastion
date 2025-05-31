"""Unit tests for the Portfolio domain model and DTOs."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.domain.models.portfolio import Portfolio, PortfolioCreate, PortfolioUpdate


class TestPortfolio:
    """Tests for the core Portfolio entity."""

    def test_portfolio_creation_with_valid_data(self) -> None:
        """Portfolio can be created with all required fields."""
        portfolio_id = uuid4()
        user_id = uuid4()
        now = datetime.now(timezone.utc)

        portfolio = Portfolio(
            id=portfolio_id,
            user_id=user_id,
            name="My Portfolio",
            description="A test portfolio",
            benchmark="QQQ",
            created_at=now,
            updated_at=now,
        )

        assert portfolio.id == portfolio_id
        assert portfolio.user_id == user_id
        assert portfolio.name == "My Portfolio"
        assert portfolio.description == "A test portfolio"
        assert portfolio.benchmark == "QQQ"
        assert portfolio.created_at == now
        assert portfolio.updated_at == now

    def test_portfolio_name_min_length(self) -> None:
        """Portfolio name must have at least 1 character."""
        with pytest.raises(ValidationError):
            Portfolio(
                user_id=uuid4(),
                name="",
            )

    def test_portfolio_name_max_length(self) -> None:
        """Portfolio name must be at most 100 characters."""
        with pytest.raises(ValidationError):
            Portfolio(
                user_id=uuid4(),
                name="A" * 101,
            )

    def test_portfolio_name_blank_after_strip(self) -> None:
        """Portfolio name that is only whitespace is rejected."""
        with pytest.raises(ValidationError, match="must not be blank"):
            Portfolio(
                user_id=uuid4(),
                name="   ",
            )

    def test_portfolio_name_stripped(self) -> None:
        """Portfolio name is stripped of leading/trailing whitespace."""
        portfolio = Portfolio(
            user_id=uuid4(),
            name="  Growth Fund  ",
        )
        assert portfolio.name == "Growth Fund"

    def test_portfolio_benchmark_normalization_uppercase(self) -> None:
        """Benchmark is normalized to uppercase."""
        portfolio = Portfolio(
            user_id=uuid4(),
            name="Test",
            benchmark="spy",
        )
        assert portfolio.benchmark == "SPY"

    def test_portfolio_benchmark_normalization_strips_whitespace(self) -> None:
        """Benchmark has whitespace stripped before uppercasing."""
        portfolio = Portfolio(
            user_id=uuid4(),
            name="Test",
            benchmark="  qqq  ",
        )
        assert portfolio.benchmark == "QQQ"

    def test_portfolio_default_benchmark(self) -> None:
        """Default benchmark is SPY when not specified."""
        portfolio = Portfolio(
            user_id=uuid4(),
            name="Test",
        )
        assert portfolio.benchmark == "SPY"


class TestPortfolioCreate:
    """Tests for the PortfolioCreate DTO."""

    def test_portfolio_create_defaults(self) -> None:
        """PortfolioCreate defaults benchmark to SPY and description to None."""
        dto = PortfolioCreate(name="New Portfolio")

        assert dto.name == "New Portfolio"
        assert dto.description is None
        assert dto.benchmark == "SPY"

    def test_portfolio_create_custom_benchmark(self) -> None:
        """PortfolioCreate accepts a custom benchmark."""
        dto = PortfolioCreate(name="Tech Fund", benchmark="QQQ")
        assert dto.benchmark == "QQQ"

    def test_portfolio_create_with_description(self) -> None:
        """PortfolioCreate accepts an optional description."""
        dto = PortfolioCreate(
            name="Income Fund",
            description="Focused on dividend stocks",
        )
        assert dto.description == "Focused on dividend stocks"


class TestPortfolioUpdate:
    """Tests for the PortfolioUpdate DTO."""

    def test_portfolio_update_all_fields_optional(self) -> None:
        """PortfolioUpdate can be created with no fields at all."""
        dto = PortfolioUpdate()

        assert dto.name is None
        assert dto.description is None
        assert dto.benchmark is None

    def test_portfolio_update_partial_name_only(self) -> None:
        """PortfolioUpdate can supply only a name."""
        dto = PortfolioUpdate(name="Renamed Portfolio")

        assert dto.name == "Renamed Portfolio"
        assert dto.description is None
        assert dto.benchmark is None

    def test_portfolio_update_partial_benchmark_only(self) -> None:
        """PortfolioUpdate can supply only a benchmark."""
        dto = PortfolioUpdate(benchmark="DIA")

        assert dto.name is None
        assert dto.benchmark == "DIA"

    def test_portfolio_update_name_validation(self) -> None:
        """PortfolioUpdate rejects an empty name if provided."""
        with pytest.raises(ValidationError):
            PortfolioUpdate(name="")
