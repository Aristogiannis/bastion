"""Service-specific configuration for the Portfolio service."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import SettingsConfigDict

from bastion_common.config.base import BaseServiceSettings


class Settings(BaseServiceSettings):
    """Portfolio service settings.

    Extends the shared BaseServiceSettings with authentication
    and inter-service communication configuration.
    """

    model_config = SettingsConfigDict(env_prefix="")

    service_name: str = "portfolio"

    # JWT authentication
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # Inter-service communication
    market_data_service_url: str = "http://localhost:8000"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
