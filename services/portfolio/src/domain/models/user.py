"""User domain model and DTOs for the portfolio service."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from pydantic import BaseModel, EmailStr, Field, field_validator


class User(BaseModel):
    """Core user entity representing an authenticated account."""

    id: UUID = Field(default_factory=uuid4)
    email: EmailStr
    hashed_password: str
    display_name: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserCreate(BaseModel):
    """DTO for user registration requests."""

    email: EmailStr
    password: str
    display_name: str | None = None

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserResponse(BaseModel):
    """DTO for user responses (excludes sensitive fields)."""

    id: UUID
    email: EmailStr
    display_name: str | None
    created_at: datetime
