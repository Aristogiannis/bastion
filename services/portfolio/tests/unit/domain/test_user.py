"""Unit tests for the User domain model and DTOs."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.domain.models.user import User, UserCreate, UserResponse


class TestUser:
    """Tests for the core User entity."""

    def test_user_creation_with_valid_data(self) -> None:
        """User can be created with all required fields."""
        user_id = uuid4()
        now = datetime.now(timezone.utc)

        user = User(
            id=user_id,
            email="alice@example.com",
            hashed_password="hashed_secret_123",
            display_name="Alice",
            created_at=now,
            updated_at=now,
        )

        assert user.id == user_id
        assert user.email == "alice@example.com"
        assert user.hashed_password == "hashed_secret_123"
        assert user.display_name == "Alice"
        assert user.created_at == now
        assert user.updated_at == now

    def test_user_creation_defaults(self) -> None:
        """User gets auto-generated id and timestamps when not provided."""
        user = User(
            email="bob@example.com",
            hashed_password="hashed_pw",
        )

        assert user.id is not None
        assert user.display_name is None
        assert user.created_at is not None
        assert user.updated_at is not None


class TestUserCreate:
    """Tests for the UserCreate registration DTO."""

    def test_valid_user_create(self) -> None:
        """UserCreate accepts a valid email and password."""
        dto = UserCreate(
            email="charlie@example.com",
            password="securepass123",
            display_name="Charlie",
        )

        assert dto.email == "charlie@example.com"
        assert dto.password == "securepass123"
        assert dto.display_name == "Charlie"

    def test_password_minimum_length_rejects_short(self) -> None:
        """Password shorter than 8 characters raises a validation error."""
        with pytest.raises(ValidationError, match="Password must be at least 8 characters"):
            UserCreate(email="short@example.com", password="1234567")

    def test_password_minimum_length_accepts_exactly_eight(self) -> None:
        """Password of exactly 8 characters is accepted."""
        dto = UserCreate(email="exact@example.com", password="12345678")
        assert dto.password == "12345678"

    def test_password_minimum_length_accepts_longer(self) -> None:
        """Password longer than 8 characters is accepted."""
        dto = UserCreate(email="long@example.com", password="a_very_long_password")
        assert dto.password == "a_very_long_password"


class TestUserResponse:
    """Tests for the UserResponse DTO."""

    def test_user_response_excludes_hashed_password(self) -> None:
        """UserResponse has no hashed_password field."""
        user_id = uuid4()
        now = datetime.now(timezone.utc)

        response = UserResponse(
            id=user_id,
            email="diana@example.com",
            display_name="Diana",
            created_at=now,
        )

        dumped = response.model_dump()
        assert "hashed_password" not in dumped
        assert response.id == user_id
        assert response.email == "diana@example.com"
        assert response.display_name == "Diana"
        assert response.created_at == now

    def test_user_response_allows_none_display_name(self) -> None:
        """UserResponse accepts None for display_name."""
        response = UserResponse(
            id=uuid4(),
            email="eve@example.com",
            display_name=None,
            created_at=datetime.now(timezone.utc),
        )

        assert response.display_name is None
