"""Abstract repository interface for User persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.user import User


class UserRepository(ABC):
    """Defines the contract for user data access.

    Infrastructure implementations provide the concrete adapters
    (e.g. PostgresUserRepository).
    """

    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> User | None:
        """Retrieve a user by their unique identifier."""

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None:
        """Retrieve a user by their email address."""

    @abstractmethod
    async def save(self, user: User) -> User:
        """Persist a new or updated user entity."""

    @abstractmethod
    async def exists_by_email(self, email: str) -> bool:
        """Check whether a user with the given email already exists."""
