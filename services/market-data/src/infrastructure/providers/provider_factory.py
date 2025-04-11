"""Factory for creating the appropriate DataProvider based on configuration.

Uses the Factory pattern to decouple provider selection from consuming code.
The provider type is determined by the MARKET_DATA_PROVIDER environment variable.
"""

from __future__ import annotations

import structlog

from src.application.interfaces.data_provider import DataProvider
from src.infrastructure.providers.alpha_vantage import AlphaVantageProvider
from src.infrastructure.providers.mock_provider import MockDataProvider

logger = structlog.get_logger(__name__)


class DataProviderFactory:
    """Creates DataProvider instances based on configuration."""

    _providers: dict[str, type] = {
        "alpha_vantage": AlphaVantageProvider,
        "mock": MockDataProvider,
    }

    @classmethod
    def create(
        cls,
        provider_type: str,
        api_key: str = "",
    ) -> DataProvider:
        """Create a DataProvider instance.

        Args:
            provider_type: Provider identifier ("alpha_vantage" or "mock").
            api_key: API key for providers that require authentication.

        Returns:
            A configured DataProvider instance.

        Raises:
            ValueError: If provider_type is not recognized.
        """
        if provider_type not in cls._providers:
            raise ValueError(
                f"Unknown provider: {provider_type}. "
                f"Available: {list(cls._providers.keys())}"
            )

        logger.info("data_provider_created", provider=provider_type)

        if provider_type == "alpha_vantage":
            if not api_key:
                logger.warning(
                    "no_api_key_provided",
                    provider=provider_type,
                    fallback="mock",
                )
                return MockDataProvider()
            return AlphaVantageProvider(api_key=api_key)

        return MockDataProvider()

    @classmethod
    def register(cls, name: str, provider_class: type) -> None:
        """Register a new provider type (for extensibility)."""
        cls._providers[name] = provider_class
