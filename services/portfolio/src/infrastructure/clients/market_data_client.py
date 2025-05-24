"""HTTP client adapter for the market-data service.

Implements the ``PriceService`` port using ``httpx`` to call the
market-data REST API.  Includes a simple circuit breaker to avoid
cascading failures when the market-data service is unreachable.
"""

from __future__ import annotations

import asyncio
import time
from decimal import Decimal, InvalidOperation

import httpx
import structlog

from src.application.interfaces.price_service import PriceService

logger = structlog.get_logger(__name__)


class _CircuitBreaker:
    """Minimal async circuit breaker.

    States:
    - CLOSED   -- requests flow normally.
    - OPEN     -- all requests are short-circuited immediately.
    - HALF_OPEN -- one probe request is allowed through to check recovery.

    Parameters
    ----------
    failure_threshold:
        Number of consecutive failures before opening the circuit.
    recovery_timeout:
        Seconds to wait in OPEN state before transitioning to HALF_OPEN.
    """

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
    ) -> None:
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._state = self.CLOSED
        self._failure_count = 0
        self._last_failure_time: float = 0.0
        self._lock = asyncio.Lock()

    @property
    def state(self) -> str:
        return self._state

    async def allow_request(self) -> bool:
        """Return ``True`` if the current state allows a request."""
        async with self._lock:
            if self._state == self.CLOSED:
                return True
            if self._state == self.OPEN:
                if time.monotonic() - self._last_failure_time >= self._recovery_timeout:
                    self._state = self.HALF_OPEN
                    return True
                return False
            # HALF_OPEN -- allow a single probe
            return True

    async def record_success(self) -> None:
        """Record a successful call, resetting the breaker."""
        async with self._lock:
            self._failure_count = 0
            self._state = self.CLOSED

    async def record_failure(self) -> None:
        """Record a failed call, potentially opening the circuit."""
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()
            if self._failure_count >= self._failure_threshold:
                self._state = self.OPEN
                await logger.awarning(
                    "circuit_breaker_opened",
                    failure_count=self._failure_count,
                )


class MarketDataClient(PriceService):
    """Calls the market-data service over HTTP for live price data.

    Parameters
    ----------
    base_url:
        Root URL of the market-data service (e.g. ``http://market-data:8000``).
    timeout:
        HTTP request timeout in seconds.
    failure_threshold:
        Circuit breaker failure threshold.
    recovery_timeout:
        Circuit breaker recovery timeout in seconds.
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 5.0,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(timeout),
        )
        self._breaker = _CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
        )

    async def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._client.aclose()

    # ------------------------------------------------------------------
    # PriceService interface
    # ------------------------------------------------------------------

    async def get_price(self, symbol: str) -> Decimal | None:
        """Fetch a single price from GET /api/v1/quotes/{symbol}.

        Returns ``None`` on any error (connection failure, timeout,
        non-200 response, or open circuit breaker).
        """
        if not await self._breaker.allow_request():
            await logger.awarning(
                "circuit_breaker_rejected",
                symbol=symbol,
            )
            return None

        try:
            response = await self._client.get(f"/api/v1/quotes/{symbol}")
            if response.status_code != 200:
                await self._breaker.record_failure()
                await logger.awarning(
                    "market_data_bad_status",
                    symbol=symbol,
                    status=response.status_code,
                )
                return None

            data = response.json()
            price = Decimal(str(data["price"]))
            await self._breaker.record_success()
            return price

        except (httpx.HTTPError, KeyError, InvalidOperation, ValueError) as exc:
            await self._breaker.record_failure()
            await logger.awarning(
                "market_data_request_failed",
                symbol=symbol,
                error=str(exc),
            )
            return None

    async def get_prices(self, symbols: list[str]) -> dict[str, Decimal]:
        """Fetch prices for multiple symbols via GET /api/v1/quotes/batch.

        Falls back to individual requests if the batch endpoint fails.
        Symbols that are unavailable are omitted from the result.
        """
        if not symbols:
            return {}

        if not await self._breaker.allow_request():
            await logger.awarning("circuit_breaker_rejected_batch")
            return {}

        # Try the batch endpoint first
        try:
            response = await self._client.get(
                "/api/v1/quotes/batch",
                params={"symbols": ",".join(symbols)},
            )
            if response.status_code == 200:
                data = response.json()
                prices: dict[str, Decimal] = {}
                for quote in data.get("quotes", []):
                    try:
                        prices[quote["symbol"]] = Decimal(str(quote["price"]))
                    except (KeyError, InvalidOperation, ValueError):
                        continue
                await self._breaker.record_success()
                return prices

            await self._breaker.record_failure()
        except httpx.HTTPError as exc:
            await self._breaker.record_failure()
            await logger.awarning(
                "market_data_batch_failed",
                error=str(exc),
            )

        # Fall back to individual requests
        results: dict[str, Decimal] = {}
        for symbol in symbols:
            price = await self.get_price(symbol)
            if price is not None:
                results[symbol] = price
        return results
