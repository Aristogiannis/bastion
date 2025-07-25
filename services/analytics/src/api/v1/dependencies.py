"""FastAPI dependency functions for the v1 API layer.

Wires together domain services, infrastructure adapters, and
application layer components using FastAPI's Depends() system.
"""

from __future__ import annotations

from functools import lru_cache

import redis.asyncio as aioredis
from fastapi import Depends

from src.application.interfaces.market_data_port import MarketDataPort
from src.application.interfaces.portfolio_port import PortfolioPort
from src.application.queries.get_correlation import GetCorrelationQuery
from src.application.queries.get_risk_metrics import GetRiskMetricsQuery
from src.domain.services.backtest_engine import BacktestEngine
from src.domain.services.correlation_service import CorrelationService
from src.domain.services.portfolio_optimizer import PortfolioOptimizer
from src.domain.services.risk_calculator import RiskCalculationService
from src.domain.services.var_strategies import (
    HistoricalVaR,
    MonteCarloVaR,
    ParametricVaR,
)
from src.infrastructure.clients.market_data_client import MarketDataClient
from src.infrastructure.clients.portfolio_client import PortfolioClient
from src.infrastructure.config import Settings, get_settings


# ── Settings ──────────────────────────────────────────

def get_app_settings() -> Settings:
    return get_settings()


# ── Infrastructure adapters ───────────────────────────

_redis_pool: aioredis.Redis | None = None


def set_redis_pool(pool: aioredis.Redis) -> None:  # type: ignore[type-arg]
    global _redis_pool
    _redis_pool = pool


def get_redis() -> aioredis.Redis:  # type: ignore[type-arg]
    if _redis_pool is None:
        raise RuntimeError("Redis pool not initialized")
    return _redis_pool


def get_market_data_client(
    settings: Settings = Depends(get_app_settings),
) -> MarketDataPort:
    return MarketDataClient(settings.market_data_service_url)


def get_portfolio_client(
    settings: Settings = Depends(get_app_settings),
) -> PortfolioPort:
    return PortfolioClient(settings.portfolio_service_url)


# ── Domain services ───────────────────────────────────

def get_risk_calculator() -> RiskCalculationService:
    return RiskCalculationService(
        var_strategies=[
            HistoricalVaR(),
            ParametricVaR(),
            MonteCarloVaR(num_simulations=10000, seed=42),
        ]
    )


def get_correlation_service() -> CorrelationService:
    return CorrelationService()


def get_backtest_engine() -> BacktestEngine:
    return BacktestEngine()


def get_optimizer() -> PortfolioOptimizer:
    return PortfolioOptimizer()


# ── Application layer (queries/commands) ──────────────

def get_risk_query(
    calculator: RiskCalculationService = Depends(get_risk_calculator),
    market_data: MarketDataPort = Depends(get_market_data_client),
    portfolio: PortfolioPort = Depends(get_portfolio_client),
    redis: aioredis.Redis = Depends(get_redis),  # type: ignore[type-arg]
) -> GetRiskMetricsQuery:
    return GetRiskMetricsQuery(calculator, market_data, portfolio, redis)


def get_correlation_query(
    corr_service: CorrelationService = Depends(get_correlation_service),
    market_data: MarketDataPort = Depends(get_market_data_client),
    portfolio: PortfolioPort = Depends(get_portfolio_client),
) -> GetCorrelationQuery:
    return GetCorrelationQuery(corr_service, market_data, portfolio)
