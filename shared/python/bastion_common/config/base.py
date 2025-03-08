"""Base configuration for all Bastion services.

Uses Pydantic Settings for type-safe configuration from environment variables.
Each service extends BaseServiceSettings with its own specific settings.

Usage:
    class MarketDataSettings(BaseServiceSettings):
        alpha_vantage_api_key: str = ""
        market_data_provider: str = "mock"

        model_config = SettingsConfigDict(env_prefix="")
"""

from __future__ import annotations

from enum import Enum

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


class BaseServiceSettings(BaseSettings):
    """Base settings shared by all Bastion microservices."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Service identity
    service_name: str = "bastion-service"
    service_version: str = "0.1.0"

    # Environment
    environment: Environment = Environment.DEVELOPMENT
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql+asyncpg://bastion:bastion@localhost:5432/bastion"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    @property
    def is_development(self) -> bool:
        return self.environment == Environment.DEVELOPMENT

    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION

    @property
    def is_testing(self) -> bool:
        return self.environment == Environment.TESTING

    @property
    def json_logs(self) -> bool:
        """Use JSON logs in non-development environments."""
        return not self.is_development
