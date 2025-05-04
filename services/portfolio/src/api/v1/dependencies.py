"""FastAPI dependency functions for the v1 API layer."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.use_cases.authenticate_user import (
    LoginUserUseCase,
    RefreshTokenUseCase,
    RegisterUserUseCase,
)
from src.domain.repositories.user_repository import UserRepository
from src.infrastructure.auth.jwt_service import JWTService
from src.infrastructure.auth.password_hasher import PasswordHasher
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.database import get_session
from src.infrastructure.persistence.postgres_user_repo import PostgresUserRepository


async def get_db_session(
    session: AsyncSession = Depends(get_session),
) -> AsyncIterator[AsyncSession]:
    """Provide a database session to route handlers."""
    yield session


def get_app_settings() -> Settings:
    """Provide the application settings to route handlers."""
    return get_settings()


# ------------------------------------------------------------------
# Infrastructure dependencies
# ------------------------------------------------------------------


def get_password_hasher() -> PasswordHasher:
    """Provide a PasswordHasher instance."""
    return PasswordHasher()


def get_jwt_service(
    settings: Settings = Depends(get_app_settings),
) -> JWTService:
    """Provide a JWTService configured from application settings."""
    return JWTService(
        jwt_secret=settings.jwt_secret,
        jwt_algorithm=settings.jwt_algorithm,
        access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
        refresh_token_expire_days=settings.jwt_refresh_token_expire_days,
    )


async def get_user_repository(
    session: AsyncSession = Depends(get_session),
) -> UserRepository:
    """Provide a UserRepository backed by PostgreSQL."""
    return PostgresUserRepository(session)


# ------------------------------------------------------------------
# Use-case dependencies
# ------------------------------------------------------------------


async def get_register_use_case(
    repo: UserRepository = Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
) -> RegisterUserUseCase:
    """Provide the RegisterUserUseCase with its dependencies."""
    return RegisterUserUseCase(user_repository=repo, password_hasher=hasher)


async def get_login_use_case(
    repo: UserRepository = Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
    jwt_svc: JWTService = Depends(get_jwt_service),
) -> LoginUserUseCase:
    """Provide the LoginUserUseCase with its dependencies."""
    return LoginUserUseCase(
        user_repository=repo,
        password_hasher=hasher,
        jwt_service=jwt_svc,
    )


async def get_refresh_use_case(
    jwt_svc: JWTService = Depends(get_jwt_service),
) -> RefreshTokenUseCase:
    """Provide the RefreshTokenUseCase with its dependencies."""
    return RefreshTokenUseCase(jwt_service=jwt_svc)
