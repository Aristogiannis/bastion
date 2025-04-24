"""FastAPI dependency functions for the v1 API layer.

Each dependency is a thin factory that wires infrastructure implementations
to the application use-case classes.  Route handlers receive fully-constructed
use cases via ``Annotated[T, Depends(...)]`` -- they never touch
infrastructure directly.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.interfaces.data_provider import DataProvider
from src.application.use_cases.get_historical_data import GetHistoricalDataUseCase
from src.application.use_cases.get_quote import GetQuoteUseCase
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.database import get_session
from src.infrastructure.persistence.postgres_price_repo import PostgresPriceRepository
from src.infrastructure.persistence.redis_price_cache import RedisPriceCache
from src.infrastructure.providers.provider_factory import DataProviderFactory


# ------------------------------------------------------------------
# Infrastructure dependencies
# ------------------------------------------------------------------

async def get_db_session(
    session: AsyncSession = Depends(get_session),
) -> AsyncSession:
    """Provide a database session to route handlers."""
    return session


def get_app_settings() -> Settings:
    """Provide the application settings to route handlers."""
    return get_settings()


def get_data_provider(
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> DataProvider:
    """Create a DataProvider using the configured provider type.

    The provider type and API key are read from application settings.
    The factory handles fallback to mock when no API key is available.
    """
    return DataProviderFactory.create(
        provider_type=settings.market_data_provider,
        api_key=settings.alpha_vantage_api_key,
    )


def get_price_cache(request: Request) -> RedisPriceCache:
    """Retrieve the RedisPriceCache from application state.

    The cache is initialised during the application lifespan and stored
    on ``app.state.price_cache``.
    """
    return request.app.state.price_cache


def get_price_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PostgresPriceRepository:
    """Create a PostgresPriceRepository bound to the current DB session."""
    return PostgresPriceRepository(session=session)


# ------------------------------------------------------------------
# Use-case dependencies
# ------------------------------------------------------------------

def get_quote_use_case(
    provider: Annotated[DataProvider, Depends(get_data_provider)],
    cache: Annotated[RedisPriceCache, Depends(get_price_cache)],
) -> GetQuoteUseCase:
    """Wire a GetQuoteUseCase with the current provider and cache."""
    return GetQuoteUseCase(provider=provider, cache=cache)


def get_historical_use_case(
    provider: Annotated[DataProvider, Depends(get_data_provider)],
    repository: Annotated[PostgresPriceRepository, Depends(get_price_repository)],
) -> GetHistoricalDataUseCase:
    """Wire a GetHistoricalDataUseCase with the current provider and repository."""
    return GetHistoricalDataUseCase(provider=provider, repository=repository)
