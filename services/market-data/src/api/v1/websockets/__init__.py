"""WebSocket endpoints for real-time market data streaming."""

from src.api.v1.websockets.price_stream import router

__all__ = ["router"]
