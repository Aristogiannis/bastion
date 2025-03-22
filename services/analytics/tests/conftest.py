"""Shared pytest fixtures for the analytics service test suite."""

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

# TODO: mock inter-service client fixtures
# - Return mock portfolio service client with deterministic test data
# - Return mock market data service client with deterministic test data
# - Useful for unit-testing use cases without network calls

# TODO: settings override fixture
# - Return Settings with environment=TESTING and mock service URLs
