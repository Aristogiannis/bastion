"""Service-specific configuration for the Analytics service."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import SettingsConfigDict

from bastion_common.config.base import BaseServiceSettings


class Settings(BaseServiceSettings):
    """Analytics service settings.

    Extends the shared BaseServiceSettings with inter-service
    communication configuration for portfolio and market data access.
    """

    model_config = SettingsConfigDict(env_prefix="")

    service_name: str = "analytics"

    # Inter-service communication
    portfolio_service_url: str = "http://localhost:8001"
    market_data_service_url: str = "http://localhost:8000"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
