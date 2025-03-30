"""Standardized health check framework for all Bastion services.

Provides a consistent health check response format that Docker Compose
and Kubernetes can use for readiness and liveness probes.

Usage:
    checker = HealthChecker(service_name="market-data", version="1.0.0")
    checker.add_check("database", check_database)
    checker.add_check("redis", check_redis)

    @app.get("/api/v1/health")
    async def health():
        return await checker.run()
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class CheckResult:
    """Result of a single health check component."""

    status: HealthStatus
    latency_ms: float = 0.0
    details: str | None = None


HealthCheckFn = Callable[[], Awaitable[CheckResult]]


@dataclass
class HealthChecker:
    """Orchestrates health checks for a service.

    Aggregates individual component checks (database, redis, external APIs)
    into an overall service health status.
    """

    service_name: str
    version: str
    _checks: dict[str, HealthCheckFn] = field(default_factory=dict)
    _start_time: float = field(default_factory=time.time)

    def add_check(self, name: str, check_fn: HealthCheckFn) -> None:
        """Register a health check function for a component."""
        self._checks[name] = check_fn

    async def run(self) -> dict[str, Any]:
        """Execute all health checks and return aggregated status."""
        checks: dict[str, dict[str, Any]] = {}
        overall_status = HealthStatus.HEALTHY

        for name, check_fn in self._checks.items():
            start = time.perf_counter()
            try:
                result = await check_fn()
                elapsed_ms = (time.perf_counter() - start) * 1000
                result.latency_ms = round(elapsed_ms, 2)
            except Exception as e:
                elapsed_ms = (time.perf_counter() - start) * 1000
                result = CheckResult(
                    status=HealthStatus.UNHEALTHY,
                    latency_ms=round(elapsed_ms, 2),
                    details=str(e),
                )

            checks[name] = {
                "status": result.status.value,
                "latency_ms": result.latency_ms,
            }
            if result.details:
                checks[name]["details"] = result.details

            if result.status == HealthStatus.UNHEALTHY:
                overall_status = HealthStatus.UNHEALTHY
            elif (
                result.status == HealthStatus.DEGRADED
                and overall_status != HealthStatus.UNHEALTHY
            ):
                overall_status = HealthStatus.DEGRADED

        uptime_seconds = round(time.time() - self._start_time)

        return {
            "status": overall_status.value,
            "service": self.service_name,
            "version": self.version,
            "uptime_seconds": uptime_seconds,
            "checks": checks,
        }
