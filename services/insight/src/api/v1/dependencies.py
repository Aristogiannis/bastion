"""FastAPI dependency functions for the v1 API layer."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.config import Settings, get_settings
from src.infrastructure.database import get_session


async def get_db_session(
    session: AsyncSession = Depends(get_session),
) -> AsyncIterator[AsyncSession]:
    """Provide a database session to route handlers."""
    yield session


def get_app_settings() -> Settings:
    """Provide the application settings to route handlers."""
    return get_settings()
