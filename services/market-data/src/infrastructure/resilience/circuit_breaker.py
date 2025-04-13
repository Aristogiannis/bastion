"""Circuit breaker for protecting against cascading failures.

Implements the Circuit Breaker pattern (popularized by Michael Nygard
in "Release It!") to prevent repeated calls to a failing dependency.

States:
  CLOSED  -> Normal operation. Failures are counted.
  OPEN    -> Dependency assumed down. Calls fail fast without executing.
  HALF_OPEN -> After recovery timeout, allow limited calls to test recovery.

Transitions:
  CLOSED -> OPEN: When failure count reaches threshold.
  OPEN -> HALF_OPEN: After recovery_timeout elapses.
  HALF_OPEN -> CLOSED: When a call succeeds.
  HALF_OPEN -> OPEN: When a call fails.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import TypeVar

import structlog

logger = structlog.get_logger(__name__)

T = TypeVar("T")


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreakerOpen(Exception):
    """Raised when the circuit breaker is open and calls are rejected."""

    def __init__(self, name: str, retry_after: float) -> None:
        self.name = name
        self.retry_after = retry_after
        super().__init__(
            f"Circuit breaker '{name}' is open. Retry after {retry_after:.1f}s"
        )


@dataclass
class CircuitBreaker:
    """Circuit breaker with configurable thresholds and recovery.

    Args:
        name: Identifier for this circuit (for logging/metrics).
        failure_threshold: Number of consecutive failures before opening.
        recovery_timeout: Seconds to wait before transitioning to half-open.
        half_open_max_calls: Max calls allowed in half-open state.

    Usage:
        breaker = CircuitBreaker(name="alpha_vantage", failure_threshold=5)
        result = await breaker.call(fetch_quote, "AAPL")
    """

    name: str = "default"
    failure_threshold: int = 5
    recovery_timeout: float = 60.0
    half_open_max_calls: int = 3

    _state: CircuitState = field(default=CircuitState.CLOSED, init=False)
    _failure_count: int = field(default=0, init=False)
    _success_count: int = field(default=0, init=False)
    _last_failure_time: float = field(default=0.0, init=False)
    _half_open_calls: int = field(default=0, init=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)

    @property
    def state(self) -> CircuitState:
        """Current state, with automatic OPEN -> HALF_OPEN transition."""
        if self._state == CircuitState.OPEN:
            elapsed = time.monotonic() - self._last_failure_time
            if elapsed >= self.recovery_timeout:
                self._state = CircuitState.HALF_OPEN
                self._half_open_calls = 0
                logger.info(
                    "circuit_half_open",
                    circuit=self.name,
                    elapsed=round(elapsed, 1),
                )
        return self._state

    async def call(
        self,
        func: Callable[..., Awaitable[T]],
        *args: object,
        **kwargs: object,
    ) -> T:
        """Execute a function through the circuit breaker.

        Args:
            func: Async function to call.
            *args, **kwargs: Arguments passed to func.

        Returns:
            The return value of func.

        Raises:
            CircuitBreakerOpen: If the circuit is open.
        """
        async with self._lock:
            current_state = self.state

            if current_state == CircuitState.OPEN:
                retry_after = self.recovery_timeout - (
                    time.monotonic() - self._last_failure_time
                )
                raise CircuitBreakerOpen(self.name, max(0.0, retry_after))

            if (
                current_state == CircuitState.HALF_OPEN
                and self._half_open_calls >= self.half_open_max_calls
            ):
                raise CircuitBreakerOpen(self.name, self.recovery_timeout)

            if current_state == CircuitState.HALF_OPEN:
                self._half_open_calls += 1

        try:
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise

    async def _on_success(self) -> None:
        """Record a successful call."""
        async with self._lock:
            self._failure_count = 0
            self._success_count += 1
            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.CLOSED
                logger.info("circuit_closed", circuit=self.name)

    async def _on_failure(self) -> None:
        """Record a failed call and potentially open the circuit."""
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()

            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.OPEN
                logger.warning(
                    "circuit_opened",
                    circuit=self.name,
                    reason="half_open_failure",
                )
            elif self._failure_count >= self.failure_threshold:
                self._state = CircuitState.OPEN
                logger.warning(
                    "circuit_opened",
                    circuit=self.name,
                    failure_count=self._failure_count,
                    threshold=self.failure_threshold,
                )

    async def reset(self) -> None:
        """Manually reset the circuit breaker to closed state."""
        async with self._lock:
            self._state = CircuitState.CLOSED
            self._failure_count = 0
            self._half_open_calls = 0
            logger.info("circuit_manually_reset", circuit=self.name)
