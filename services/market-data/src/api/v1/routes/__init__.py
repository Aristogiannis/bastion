"""V1 API route modules."""

from src.api.v1.routes.health import router as health_router
from src.api.v1.routes.historical import router as historical_router
from src.api.v1.routes.market import router as market_router
from src.api.v1.routes.quotes import router as quotes_router

__all__ = [
    "health_router",
    "historical_router",
    "market_router",
    "quotes_router",
]
