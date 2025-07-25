"""Backtesting API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from src.api.v1.dependencies import get_backtest_engine, get_market_data_client
from src.application.dto.risk_dto import (
    BacktestRequest,
    BacktestResponse,
    BacktestSnapshotResponse,
)
from src.application.interfaces.market_data_port import MarketDataPort
from src.domain.models.backtest import BacktestConfig, RebalanceFrequency
from src.domain.services.backtest_engine import BacktestEngine

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.post(
    "/backtest",
    response_model=BacktestResponse,
    summary="Run portfolio backtest",
)
async def run_backtest(
    request: BacktestRequest,
    engine: BacktestEngine = Depends(get_backtest_engine),
    market_data: MarketDataPort = Depends(get_market_data_client),
) -> BacktestResponse:
    """Simulate historical portfolio performance with rebalancing.

    Provide target allocation weights, date range, and rebalancing
    frequency. Returns daily snapshots and summary metrics.
    """
    from datetime import date

    config = BacktestConfig(
        portfolio_id=request.portfolio_id,
        start_date=date.fromisoformat(request.start_date),
        end_date=date.fromisoformat(request.end_date),
        initial_capital=request.initial_capital,
        target_weights=request.target_weights,
        rebalance_frequency=RebalanceFrequency(request.rebalance_frequency),
        transaction_cost_bps=request.transaction_cost_bps,
    )

    # Fetch historical prices for each symbol
    symbols = list(config.target_weights.keys())
    price_data: dict[str, dict[str, float]] = {}

    try:
        for symbol in symbols:
            series = await market_data.get_historical_returns(symbol, days=1000)
            # Build date -> price mapping from prices and dates
            price_data[symbol] = dict(zip(series.dates, series.prices))

        # Fetch benchmark prices
        benchmark_series = await market_data.get_benchmark_returns(days=1000)
        benchmark_data = dict(zip(benchmark_series.dates, benchmark_series.prices))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Market data error: {e}")

    try:
        result = engine.run(config, price_data, benchmark_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return BacktestResponse(
        total_return=result.total_return,
        annualized_return=result.annualized_return,
        volatility=result.volatility,
        sharpe_ratio=result.sharpe_ratio,
        sortino_ratio=result.sortino_ratio,
        max_drawdown=result.max_drawdown,
        benchmark_return=result.benchmark_return,
        alpha=result.alpha,
        beta=result.beta,
        total_trades=result.total_trades,
        total_transaction_costs=result.total_transaction_costs,
        snapshots=[
            BacktestSnapshotResponse(
                date=s.date,
                portfolio_value=s.portfolio_value,
                benchmark_value=s.benchmark_value,
            )
            for s in result.snapshots
        ],
    )
