"""Token bucket rate limiter for controlling API request rates.

Implements the token bucket algorithm to enforce rate limits on
external API calls (e.g., Alpha Vantage: 5 requests/minute).

The bucket starts full and tokens are consumed per request.
Tokens regenerate at a fixed rate. If no tokens are available,
the request is blocked or rejected.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field


class RateLimitExceeded(Exception):
    """Raised when a rate limit is exceeded and the caller should wait."""

    def __init__(self, retry_after: float) -> None:
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded. Retry after {retry_after:.1f}s")


@dataclass
class TokenBucketRateLimiter:
    """Token bucket rate limiter.

    Args:
        rate: Number of tokens added per second.
        capacity: Maximum number of tokens the bucket can hold.

    Example:
        # 5 requests per minute
        limiter = TokenBucketRateLimiter(rate=5/60, capacity=5)
        await limiter.acquire()  # Blocks if no tokens available
    """

    rate: float
    capacity: float
    _tokens: float = field(init=False)
    _last_refill: float = field(init=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)

    def __post_init__(self) -> None:
        self._tokens = self.capacity
        self._last_refill = time.monotonic()

    async def acquire(self, tokens: float = 1.0, block: bool = True) -> bool:
        """Acquire tokens from the bucket.

        Args:
            tokens: Number of tokens to consume (default 1).
            block: If True, wait until tokens are available.
                   If False, raise RateLimitExceeded immediately.

        Returns:
            True if tokens were acquired.

        Raises:
            RateLimitExceeded: If block=False and no tokens available.
        """
        async with self._lock:
            self._refill()

            if self._tokens >= tokens:
                self._tokens -= tokens
                return True

            if not block:
                wait_time = (tokens - self._tokens) / self.rate
                raise RateLimitExceeded(retry_after=wait_time)

        # Block until tokens are available
        wait_time = (tokens - self._tokens) / self.rate
        await asyncio.sleep(wait_time)

        async with self._lock:
            self._refill()
            self._tokens -= tokens
            return True

    @property
    def available_tokens(self) -> float:
        """Current number of available tokens (without refilling)."""
        return self._tokens

    def _refill(self) -> None:
        """Add tokens based on elapsed time since last refill."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last_refill = now
