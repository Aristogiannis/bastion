"""Backtesting engine for historical portfolio simulation.

Simulates portfolio performance over a historical period with
configurable rebalancing frequency and transaction costs.
Tracks daily snapshots, drawdowns, and computes summary metrics.
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import structlog

from src.domain.models.backtest import (
    BacktestConfig,
    BacktestResult,
    BacktestSnapshot,
    DrawdownPeriod,
    RebalanceFrequency,
)

logger = structlog.get_logger(__name__)

TRADING_DAYS_PER_YEAR = 252


class BacktestEngine:
    """Simulates portfolio performance over historical data."""

    def run(
        self,
        config: BacktestConfig,
        price_data: dict[str, dict[str, float]],
        benchmark_data: dict[str, float] | None = None,
    ) -> BacktestResult:
        """Run a backtest simulation.

        Args:
            config: Backtest configuration (weights, dates, rebalancing).
            price_data: {symbol: {date_str: close_price}} for each asset.
            benchmark_data: {date_str: close_price} for the benchmark.

        Returns:
            Complete BacktestResult with snapshots and metrics.
        """
        symbols = list(config.target_weights.keys())
        dates = self._get_trading_dates(price_data, symbols, config)

        if len(dates) < 2:
            raise ValueError("Not enough data for backtesting")

        # Initialize portfolio
        cash = config.initial_capital
        positions: dict[str, float] = {s: 0.0 for s in symbols}
        total_trades = 0
        total_costs = 0.0
        turnover = 0.0

        # Allocate initial positions
        cash, positions, trades, costs = self._rebalance(
            cash, positions, config.target_weights,
            {s: price_data[s][dates[0]] for s in symbols},
            config.transaction_cost_bps,
        )
        total_trades += trades
        total_costs += costs

        snapshots: list[BacktestSnapshot] = []
        portfolio_values: list[float] = []
        benchmark_values: list[float] = []

        bench_initial = benchmark_data.get(dates[0], 100.0) if benchmark_data else 100.0

        last_rebalance_date = dates[0]

        for dt in dates:
            prices = {s: price_data[s].get(dt, 0.0) for s in symbols}
            pos_values = {s: positions[s] * prices[s] for s in symbols}
            pv = cash + sum(pos_values.values())
            portfolio_values.append(pv)

            bench_price = benchmark_data.get(dt, bench_initial) if benchmark_data else bench_initial
            bv = config.initial_capital * (bench_price / bench_initial)
            benchmark_values.append(bv)

            snapshots.append(BacktestSnapshot(
                date=dt,
                portfolio_value=round(pv, 2),
                benchmark_value=round(bv, 2),
                cash=round(cash, 2),
                positions={s: round(v, 2) for s, v in pos_values.items()},
            ))

            # Check if rebalancing is needed
            if self._should_rebalance(
                dt, last_rebalance_date, config.rebalance_frequency
            ):
                prev_pv = pv
                cash, positions, trades, costs = self._rebalance(
                    cash, positions, config.target_weights,
                    prices, config.transaction_cost_bps,
                )
                total_trades += trades
                total_costs += costs
                turnover += abs(pv - prev_pv + costs) / max(pv, 1)
                last_rebalance_date = dt

        # Compute returns
        pv_arr = np.array(portfolio_values)
        daily_returns = np.diff(pv_arr) / pv_arr[:-1]

        total_return = (pv_arr[-1] / pv_arr[0]) - 1
        n_days = len(daily_returns)
        ann_return = (1 + total_return) ** (TRADING_DAYS_PER_YEAR / max(n_days, 1)) - 1
        volatility = float(np.std(daily_returns, ddof=1)) * np.sqrt(TRADING_DAYS_PER_YEAR)

        daily_rf = 0.04 / TRADING_DAYS_PER_YEAR
        excess = daily_returns - daily_rf
        sharpe = (
            float(np.mean(excess)) / float(np.std(excess, ddof=1))
            * np.sqrt(TRADING_DAYS_PER_YEAR)
            if np.std(excess, ddof=1) > 0
            else 0.0
        )

        downside = excess[excess < 0]
        downside_std = float(np.std(downside, ddof=1)) if len(downside) > 1 else volatility / np.sqrt(TRADING_DAYS_PER_YEAR)
        sortino = (
            float(np.mean(excess)) / downside_std
            * np.sqrt(TRADING_DAYS_PER_YEAR)
            if downside_std > 0
            else 0.0
        )

        # Drawdown
        drawdowns, max_dd, max_dd_dur = self._compute_drawdowns(pv_arr, dates)
        calmar = ann_return / abs(max_dd) if abs(max_dd) > 1e-10 else 0.0

        # Benchmark comparison
        bench_arr = np.array(benchmark_values)
        bench_return = (bench_arr[-1] / bench_arr[0]) - 1 if len(bench_arr) > 1 else 0.0
        bench_daily = np.diff(bench_arr) / bench_arr[:-1] if len(bench_arr) > 1 else np.array([0.0])

        min_len = min(len(daily_returns), len(bench_daily))
        r, b = daily_returns[-min_len:], bench_daily[-min_len:]
        cov_rb = np.cov(r, b, ddof=1) if min_len > 1 else np.zeros((2, 2))
        beta = float(cov_rb[0, 1] / cov_rb[1, 1]) if cov_rb[1, 1] > 0 else 0.0
        ann_bench = (1 + bench_return) ** (TRADING_DAYS_PER_YEAR / max(min_len, 1)) - 1
        alpha = ann_return - beta * ann_bench

        tracking_err = float(np.std(r - b, ddof=1)) * np.sqrt(TRADING_DAYS_PER_YEAR) if min_len > 1 else 0.0
        info_ratio = (ann_return - ann_bench) / tracking_err if tracking_err > 0 else 0.0

        logger.info(
            "backtest_complete",
            portfolio_id=config.portfolio_id,
            days=len(dates),
            total_return=round(total_return, 4),
            sharpe=round(sharpe, 3),
        )

        return BacktestResult(
            config=config,
            snapshots=snapshots,
            total_return=round(total_return, 6),
            annualized_return=round(ann_return, 6),
            volatility=round(volatility, 6),
            sharpe_ratio=round(sharpe, 4),
            sortino_ratio=round(sortino, 4),
            max_drawdown=round(max_dd, 6),
            max_drawdown_duration_days=max_dd_dur,
            calmar_ratio=round(calmar, 4),
            benchmark_return=round(bench_return, 6),
            alpha=round(alpha, 6),
            beta=round(beta, 4),
            information_ratio=round(info_ratio, 4),
            tracking_error=round(tracking_err, 6),
            total_trades=total_trades,
            total_transaction_costs=round(total_costs, 2),
            turnover=round(turnover, 4),
            drawdowns=drawdowns,
        )

    def _rebalance(
        self,
        cash: float,
        positions: dict[str, float],
        target_weights: dict[str, float],
        prices: dict[str, float],
        cost_bps: float,
    ) -> tuple[dict[str, float], int, float]:
        """Rebalance portfolio to target weights.

        Returns: (new_cash, new_positions, num_trades, total_costs)
        """
        total_value = cash + sum(
            positions[s] * prices.get(s, 0) for s in positions
        )

        new_positions = {}
        new_cash = total_value
        trades = 0
        costs = 0.0

        for symbol, target_w in target_weights.items():
            price = prices.get(symbol, 0)
            if price <= 0:
                new_positions[symbol] = positions.get(symbol, 0)
                continue

            target_value = total_value * target_w
            current_value = positions.get(symbol, 0) * price
            diff = target_value - current_value

            if abs(diff) > 1.0:  # Minimum trade threshold
                shares_delta = diff / price
                cost = abs(diff) * cost_bps / 10000
                new_positions[symbol] = positions.get(symbol, 0) + shares_delta
                new_cash -= (diff + cost)
                costs += cost
                trades += 1
            else:
                new_positions[symbol] = positions.get(symbol, 0)

        return new_cash, new_positions, trades, costs

    @staticmethod
    def _should_rebalance(
        current: str,
        last_rebalance: str,
        frequency: RebalanceFrequency,
    ) -> bool:
        if frequency == RebalanceFrequency.NONE:
            return False

        curr = date.fromisoformat(current)
        last = date.fromisoformat(last_rebalance)
        days_since = (curr - last).days

        thresholds = {
            RebalanceFrequency.DAILY: 1,
            RebalanceFrequency.WEEKLY: 7,
            RebalanceFrequency.MONTHLY: 30,
            RebalanceFrequency.QUARTERLY: 90,
            RebalanceFrequency.ANNUALLY: 365,
        }

        return days_since >= thresholds.get(frequency, 30)

    @staticmethod
    def _get_trading_dates(
        price_data: dict[str, dict[str, float]],
        symbols: list[str],
        config: BacktestConfig,
    ) -> list[str]:
        """Get sorted list of trading dates common to all symbols."""
        date_sets = [set(price_data[s].keys()) for s in symbols if s in price_data]
        if not date_sets:
            return []

        common = date_sets[0]
        for ds in date_sets[1:]:
            common &= ds

        start = config.start_date.isoformat()
        end = config.end_date.isoformat()

        return sorted(d for d in common if start <= d <= end)

    @staticmethod
    def _compute_drawdowns(
        values: np.ndarray, dates: list[str]
    ) -> tuple[list[DrawdownPeriod], float, int]:
        """Identify all drawdown periods and find the maximum."""
        peak = np.maximum.accumulate(values)
        dd = (values - peak) / peak

        max_dd = float(np.min(dd))

        # Find drawdown periods
        drawdowns: list[DrawdownPeriod] = []
        in_drawdown = False
        peak_idx = 0
        trough_idx = 0
        trough_val = float("inf")

        for i, d in enumerate(dd):
            if d < 0:
                if not in_drawdown:
                    in_drawdown = True
                    peak_idx = i - 1 if i > 0 else 0
                    trough_val = values[i]
                    trough_idx = i
                elif values[i] < trough_val:
                    trough_val = values[i]
                    trough_idx = i
            elif in_drawdown:
                drawdowns.append(DrawdownPeriod(
                    peak_date=dates[peak_idx],
                    trough_date=dates[trough_idx],
                    recovery_date=dates[i],
                    peak_value=round(float(values[peak_idx]), 2),
                    trough_value=round(float(trough_val), 2),
                    drawdown_percent=round(
                        float((trough_val - values[peak_idx]) / values[peak_idx]), 6
                    ),
                    duration_days=i - peak_idx,
                ))
                in_drawdown = False

        # Handle ongoing drawdown at end
        if in_drawdown:
            drawdowns.append(DrawdownPeriod(
                peak_date=dates[peak_idx],
                trough_date=dates[trough_idx],
                recovery_date=None,
                peak_value=round(float(values[peak_idx]), 2),
                trough_value=round(float(trough_val), 2),
                drawdown_percent=round(
                    float((trough_val - values[peak_idx]) / values[peak_idx]), 6
                ),
                duration_days=len(dates) - 1 - peak_idx,
            ))

        max_dd_dur = max((d.duration_days for d in drawdowns), default=0)

        # Sort by severity (most negative first)
        drawdowns.sort(key=lambda d: d.drawdown_percent)

        return drawdowns, max_dd, max_dd_dur
