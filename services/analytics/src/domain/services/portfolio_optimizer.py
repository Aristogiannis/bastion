"""Markowitz mean-variance portfolio optimizer.

Computes the efficient frontier — the set of portfolios that
offer the highest expected return for each level of risk.

Uses scipy.optimize to find:
1. Minimum variance portfolio
2. Maximum Sharpe ratio portfolio
3. A range of portfolios along the efficient frontier
"""

from __future__ import annotations

import numpy as np
import structlog
from scipy import optimize

from src.domain.models.optimization import (
    EfficientFrontier,
    OptimalPortfolio,
    OptimizationConstraints,
)

logger = structlog.get_logger(__name__)

TRADING_DAYS_PER_YEAR = 252


class PortfolioOptimizer:
    """Markowitz mean-variance portfolio optimizer."""

    def optimize(
        self,
        symbols: list[str],
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
        constraints: OptimizationConstraints | None = None,
        num_portfolios: int = 50,
    ) -> EfficientFrontier:
        """Compute the efficient frontier.

        Args:
            symbols: List of asset symbols.
            expected_returns: Annualized expected returns per asset.
            cov_matrix: Annualized covariance matrix (N x N).
            constraints: Min/max weight constraints.
            num_portfolios: Number of points on the frontier.

        Returns:
            EfficientFrontier with min-var and max-Sharpe portfolios.
        """
        if constraints is None:
            constraints = OptimizationConstraints()

        n = len(symbols)
        if n < 2:
            raise ValueError("Need at least 2 assets for optimization")

        # Find minimum variance portfolio
        min_var = self._minimize_variance(
            n, cov_matrix, constraints
        )
        min_var_port = self._build_portfolio(
            symbols, min_var, expected_returns, cov_matrix,
            constraints.risk_free_rate,
        )

        # Find maximum Sharpe ratio portfolio
        max_sharpe = self._maximize_sharpe(
            n, expected_returns, cov_matrix, constraints
        )
        max_sharpe_port = self._build_portfolio(
            symbols, max_sharpe, expected_returns, cov_matrix,
            constraints.risk_free_rate,
        )

        # Generate efficient frontier points
        min_ret = float(expected_returns @ min_var)
        max_ret = float(np.max(expected_returns))
        target_returns = np.linspace(min_ret, max_ret, num_portfolios)

        portfolios: list[OptimalPortfolio] = []
        for target in target_returns:
            try:
                weights = self._efficient_return(
                    n, expected_returns, cov_matrix, target, constraints
                )
                port = self._build_portfolio(
                    symbols, weights, expected_returns, cov_matrix,
                    constraints.risk_free_rate,
                )
                portfolios.append(port)
            except Exception:
                continue  # Skip infeasible points

        logger.info(
            "efficient_frontier_computed",
            n_assets=n,
            n_portfolios=len(portfolios),
            min_var_vol=round(min_var_port.volatility, 4),
            max_sharpe=round(max_sharpe_port.sharpe_ratio, 4),
        )

        return EfficientFrontier(
            symbols=symbols,
            portfolios=portfolios,
            min_variance_portfolio=min_var_port,
            max_sharpe_portfolio=max_sharpe_port,
        )

    def _minimize_variance(
        self,
        n: int,
        cov_matrix: np.ndarray,
        constraints: OptimizationConstraints,
    ) -> np.ndarray:
        """Find the minimum variance portfolio."""
        init = np.ones(n) / n

        def portfolio_variance(w: np.ndarray) -> float:
            return float(w @ cov_matrix @ w)

        bounds = [(constraints.min_weight, constraints.max_weight)] * n
        cons = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

        result = optimize.minimize(
            portfolio_variance,
            init,
            method="SLSQP",
            bounds=bounds,
            constraints=cons,
        )

        if not result.success:
            logger.warning("min_variance_optimization_failed", message=result.message)
            return init

        return result.x

    def _maximize_sharpe(
        self,
        n: int,
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
        constraints: OptimizationConstraints,
    ) -> np.ndarray:
        """Find the maximum Sharpe ratio portfolio."""
        init = np.ones(n) / n

        def neg_sharpe(w: np.ndarray) -> float:
            ret = float(w @ expected_returns)
            vol = float(np.sqrt(w @ cov_matrix @ w))
            if vol == 0:
                return 0.0
            return -(ret - constraints.risk_free_rate) / vol

        bounds = [(constraints.min_weight, constraints.max_weight)] * n
        cons = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

        result = optimize.minimize(
            neg_sharpe,
            init,
            method="SLSQP",
            bounds=bounds,
            constraints=cons,
        )

        if not result.success:
            logger.warning("max_sharpe_optimization_failed", message=result.message)
            return init

        return result.x

    def _efficient_return(
        self,
        n: int,
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
        target_return: float,
        constraints: OptimizationConstraints,
    ) -> np.ndarray:
        """Find minimum variance portfolio for a target return."""
        init = np.ones(n) / n

        def portfolio_variance(w: np.ndarray) -> float:
            return float(w @ cov_matrix @ w)

        bounds = [(constraints.min_weight, constraints.max_weight)] * n
        cons = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
            {
                "type": "eq",
                "fun": lambda w: float(w @ expected_returns) - target_return,
            },
        ]

        result = optimize.minimize(
            portfolio_variance,
            init,
            method="SLSQP",
            bounds=bounds,
            constraints=cons,
        )

        if not result.success:
            raise RuntimeError(f"Optimization failed: {result.message}")

        return result.x

    @staticmethod
    def _build_portfolio(
        symbols: list[str],
        weights: np.ndarray,
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
        risk_free_rate: float,
    ) -> OptimalPortfolio:
        """Convert raw weights into an OptimalPortfolio."""
        ret = float(weights @ expected_returns)
        vol = float(np.sqrt(weights @ cov_matrix @ weights))
        sharpe = (ret - risk_free_rate) / vol if vol > 0 else 0.0

        return OptimalPortfolio(
            weights={
                s: round(float(w), 4) for s, w in zip(symbols, weights)
            },
            expected_return=round(ret, 6),
            volatility=round(vol, 6),
            sharpe_ratio=round(sharpe, 4),
        )
