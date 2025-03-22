"""Shared pytest fixtures for the insight service test suite."""

from __future__ import annotations

import pytest


@pytest.fixture
def anyio_backend():
    """Use asyncio as the async backend for tests."""
    return "asyncio"


# TODO: async database session fixture
# - Create a test database engine with an in-memory or test-specific URL
# - Yield an AsyncSession wrapped in a transaction that rolls back after each test

# TODO: FastAPI test client fixture
# - Override the get_session dependency with the test session
# - Return an httpx.AsyncClient bound to the app

# TODO: mock AI provider fixture
# - Return an AI provider that serves deterministic test responses
# - Useful for unit-testing use cases without external API calls

# TODO: settings override fixture
# - Return Settings with environment=TESTING and mock AI provider
