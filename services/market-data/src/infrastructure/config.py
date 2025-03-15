"""Service-specific configuration for the Market Data service."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import SettingsConfigDict

from bastion_common.config.base import BaseServiceSettings


class Settings(BaseServiceSettings):
    """Market Data service settings.

    Extends the shared BaseServiceSettings with provider-specific
    configuration for market data ingestion.
    """

    model_config = SettingsConfigDict(env_prefix="")

    service_name: str = "market-data"

    # Market data provider
    market_data_provider: str = "mock"
    alpha_vantage_api_key: str = ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
