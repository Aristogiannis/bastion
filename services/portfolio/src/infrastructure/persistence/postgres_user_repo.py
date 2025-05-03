"""PostgreSQL implementation of the UserRepository interface."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.user import User
from src.domain.repositories.user_repository import UserRepository
from src.infrastructure.persistence.orm_models import UserModel


class PostgresUserRepository(UserRepository):
    """Concrete user repository backed by PostgreSQL via SQLAlchemy.

    Handles the mapping between domain ``User`` entities and
    the ``UserModel`` ORM rows.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Domain <-> ORM mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_domain(model: UserModel) -> User:
        """Convert an ORM model to a domain entity."""
        return User(
            id=model.id,
            email=model.email,
            hashed_password=model.hashed_password,
            display_name=model.display_name,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _to_orm(user: User) -> UserModel:
        """Convert a domain entity to an ORM model."""
        return UserModel(
            id=user.id,
            email=user.email,
            hashed_password=user.hashed_password,
            display_name=user.display_name,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    # ------------------------------------------------------------------
    # Repository interface
    # ------------------------------------------------------------------

    async def get_by_id(self, user_id: UUID) -> User | None:
        """Retrieve a user by their unique identifier."""
        stmt = select(UserModel).where(UserModel.id == user_id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def get_by_email(self, email: str) -> User | None:
        """Retrieve a user by their email address."""
        stmt = select(UserModel).where(UserModel.email == email)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def save(self, user: User) -> User:
        """Persist a new or updated user entity."""
        # Check if the user already exists
        existing = await self._session.get(UserModel, user.id)
        if existing:
            existing.email = user.email
            existing.hashed_password = user.hashed_password
            existing.display_name = user.display_name
            existing.updated_at = user.updated_at
            await self._session.flush()
            return self._to_domain(existing)

        model = self._to_orm(user)
        self._session.add(model)
        await self._session.flush()
        await self._session.commit()
        return self._to_domain(model)

    async def exists_by_email(self, email: str) -> bool:
        """Check whether a user with the given email already exists."""
        stmt = select(UserModel.id).where(UserModel.email == email)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None
