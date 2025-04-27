"""Unit tests for the CircuitBreaker resilience pattern."""

from __future__ import annotations

import time
from unittest.mock import AsyncMock, patch

import pytest

from src.infrastructure.resilience.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpen,
    CircuitState,
)


@pytest.mark.asyncio
class TestCircuitBreaker:
    """Tests for CircuitBreaker state transitions and behaviour."""

    def _make_breaker(self, **overrides: object) -> CircuitBreaker:
        defaults: dict[str, object] = {
            "name": "test",
            "failure_threshold": 3,
            "recovery_timeout": 5.0,
        }
        defaults.update(overrides)
        return CircuitBreaker(**defaults)  # type: ignore[arg-type]

    async def test_initial_state_is_closed(self) -> None:
        breaker = self._make_breaker()
        assert breaker.state == CircuitState.CLOSED

    async def test_stays_closed_on_success(self) -> None:
        breaker = self._make_breaker()
        func = AsyncMock(return_value="ok")

        result = await breaker.call(func)

        assert result == "ok"
        assert breaker.state == CircuitState.CLOSED

    async def test_opens_after_n_failures(self) -> None:
        breaker = self._make_breaker(failure_threshold=3)
        func = AsyncMock(side_effect=RuntimeError("boom"))

        for _ in range(3):
            with pytest.raises(RuntimeError, match="boom"):
                await breaker.call(func)

        assert breaker.state == CircuitState.OPEN

    async def test_open_circuit_rejects_calls(self) -> None:
        breaker = self._make_breaker(failure_threshold=2)
        failing = AsyncMock(side_effect=RuntimeError("fail"))

        # Open the circuit
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await breaker.call(failing)

        assert breaker.state == CircuitState.OPEN

        # Subsequent calls are rejected immediately
        with pytest.raises(CircuitBreakerOpen):
            await breaker.call(AsyncMock(return_value="ok"))

    async def test_transitions_to_half_open_after_recovery_timeout(self) -> None:
        breaker = self._make_breaker(failure_threshold=2, recovery_timeout=1.0)
        failing = AsyncMock(side_effect=RuntimeError("fail"))

        # Open the circuit
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await breaker.call(failing)

        assert breaker.state == CircuitState.OPEN

        # Fast-forward past recovery_timeout by patching time.monotonic
        original_time = time.monotonic()
        with patch("src.infrastructure.resilience.circuit_breaker.time.monotonic") as mock_time:
            mock_time.return_value = original_time + 2.0
            assert breaker.state == CircuitState.HALF_OPEN

    async def test_half_open_success_transitions_to_closed(self) -> None:
        breaker = self._make_breaker(failure_threshold=2, recovery_timeout=1.0)
        failing = AsyncMock(side_effect=RuntimeError("fail"))

        # Open the circuit
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await breaker.call(failing)

        # Transition to HALF_OPEN
        original_time = time.monotonic()
        with patch("src.infrastructure.resilience.circuit_breaker.time.monotonic") as mock_time:
            mock_time.return_value = original_time + 2.0
            assert breaker.state == CircuitState.HALF_OPEN

            # Successful call in HALF_OPEN should close the circuit
            success = AsyncMock(return_value="recovered")
            result = await breaker.call(success)

            assert result == "recovered"
            assert breaker.state == CircuitState.CLOSED

    async def test_half_open_failure_transitions_back_to_open(self) -> None:
        breaker = self._make_breaker(failure_threshold=2, recovery_timeout=1.0)
        failing = AsyncMock(side_effect=RuntimeError("fail"))

        # Open the circuit
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await breaker.call(failing)

        # Transition to HALF_OPEN
        original_time = time.monotonic()
        with patch("src.infrastructure.resilience.circuit_breaker.time.monotonic") as mock_time:
            mock_time.return_value = original_time + 2.0
            assert breaker.state == CircuitState.HALF_OPEN

            # Failed call in HALF_OPEN should re-open the circuit
            with pytest.raises(RuntimeError, match="fail"):
                await breaker.call(failing)

            assert breaker.state == CircuitState.OPEN

    async def test_failure_count_resets_on_success(self) -> None:
        breaker = self._make_breaker(failure_threshold=3)
        failing = AsyncMock(side_effect=RuntimeError("fail"))
        success = AsyncMock(return_value="ok")

        # Two failures (below threshold)
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await breaker.call(failing)

        # A success resets the counter
        await breaker.call(success)
        assert breaker.state == CircuitState.CLOSED

        # Two more failures still don't trip it (counter was reset)
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await breaker.call(failing)

        assert breaker.state == CircuitState.CLOSED
