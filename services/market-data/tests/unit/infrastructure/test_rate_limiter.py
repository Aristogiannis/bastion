"""Unit tests for the TokenBucketRateLimiter resilience pattern."""

from __future__ import annotations

import time
from unittest.mock import patch

import pytest

from src.infrastructure.resilience.rate_limiter import (
    RateLimitExceeded,
    TokenBucketRateLimiter,
)


@pytest.mark.asyncio
class TestTokenBucketRateLimiter:
    """Tests for TokenBucketRateLimiter token management and blocking."""

    async def test_acquire_returns_true_when_tokens_available(self) -> None:
        limiter = TokenBucketRateLimiter(rate=10.0, capacity=5.0)

        result = await limiter.acquire()

        assert result is True
        assert limiter.available_tokens == pytest.approx(4.0, abs=0.1)

    async def test_acquire_multiple_tokens(self) -> None:
        limiter = TokenBucketRateLimiter(rate=10.0, capacity=5.0)

        for _ in range(5):
            assert await limiter.acquire() is True

    async def test_non_blocking_acquire_raises_when_exhausted(self) -> None:
        limiter = TokenBucketRateLimiter(rate=1.0, capacity=2.0)

        # Consume all tokens
        await limiter.acquire()
        await limiter.acquire()

        with pytest.raises(RateLimitExceeded):
            await limiter.acquire(block=False)

    async def test_rate_limit_exceeded_has_retry_after(self) -> None:
        limiter = TokenBucketRateLimiter(rate=1.0, capacity=1.0)
        await limiter.acquire()

        with pytest.raises(RateLimitExceeded) as exc_info:
            await limiter.acquire(block=False)

        assert exc_info.value.retry_after > 0

    async def test_tokens_regenerate_over_time(self) -> None:
        limiter = TokenBucketRateLimiter(rate=10.0, capacity=5.0)

        # Exhaust all tokens
        for _ in range(5):
            await limiter.acquire()

        # Simulate time passing (1 second at rate=10 -> 10 tokens, capped at 5)
        original_time = time.monotonic()
        with patch(
            "src.infrastructure.resilience.rate_limiter.time.monotonic"
        ) as mock_time:
            mock_time.return_value = original_time + 1.0

            # Should succeed because tokens have regenerated
            result = await limiter.acquire(block=False)
            assert result is True

    async def test_capacity_is_the_max(self) -> None:
        limiter = TokenBucketRateLimiter(rate=100.0, capacity=3.0)

        # Even after a long time, tokens cannot exceed capacity
        original_time = time.monotonic()
        with patch(
            "src.infrastructure.resilience.rate_limiter.time.monotonic"
        ) as mock_time:
            mock_time.return_value = original_time + 100.0

            # Refill is capped at capacity
            result = await limiter.acquire(tokens=3.0, block=False)
            assert result is True

            # Now bucket should be nearly empty
            with pytest.raises(RateLimitExceeded):
                await limiter.acquire(tokens=1.0, block=False)

    async def test_blocking_acquire_waits_for_tokens(self) -> None:
        # Use a very high rate so the sleep is nearly instant
        limiter = TokenBucketRateLimiter(rate=1000.0, capacity=1.0)

        # Exhaust tokens
        await limiter.acquire()

        # Blocking acquire should eventually succeed (rate is fast enough)
        result = await limiter.acquire(block=True)
        assert result is True

    async def test_initial_tokens_equal_capacity(self) -> None:
        limiter = TokenBucketRateLimiter(rate=5.0, capacity=10.0)
        assert limiter.available_tokens == pytest.approx(10.0)
