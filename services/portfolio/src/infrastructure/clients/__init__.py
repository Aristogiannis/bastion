"""HTTP client adapters for external service communication.

Each client implements a domain port interface and handles transport
concerns (HTTP, retries, circuit breaking) transparently.
"""

from src.infrastructure.clients.market_data_client import MarketDataClient

__all__ = [
    "MarketDataClient",
]
