"""Service-specific configuration for the Insight service."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import SettingsConfigDict

from bastion_common.config.base import BaseServiceSettings


class Settings(BaseServiceSettings):
    """Insight service settings.

    Extends the shared BaseServiceSettings with AI provider
    and inter-service communication configuration.
    """

    model_config = SettingsConfigDict(env_prefix="")

    service_name: str = "insight"

    # AI provider
    ai_provider: str = "mock"
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Inter-service communication
    portfolio_service_url: str = "http://localhost:8001"
    analytics_service_url: str = "http://localhost:8002"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
