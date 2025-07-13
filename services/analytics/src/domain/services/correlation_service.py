"""Correlation and covariance matrix computation service.

Computes pairwise correlations between portfolio holdings
using historical return data. Used for diversification analysis
and as input to portfolio optimization.
"""

from __future__ import annotations

import numpy as np
import structlog

from src.domain.models.correlation import CorrelationMatrix, CovarianceMatrix

logger = structlog.get_logger(__name__)

TRADING_DAYS_PER_YEAR = 252


class CorrelationService:
    """Computes correlation and covariance matrices for asset returns."""

    def compute_correlation(
        self,
        symbols: list[str],
        returns_matrix: dict[str, list[float]],
    ) -> CorrelationMatrix:
        """Compute pairwise Pearson correlation matrix.

        Args:
            symbols: Ordered list of symbols.
            returns_matrix: Symbol -> list of daily returns.

        Returns:
            CorrelationMatrix with values in [-1, 1].
        """
        matrix = self._build_aligned_matrix(symbols, returns_matrix)

        corr = np.corrcoef(matrix)

        # Handle NaN (e.g. zero-variance series) -> replace with 0
        corr = np.nan_to_num(corr, nan=0.0)

        logger.info(
            "correlation_computed",
            n_assets=len(symbols),
            avg_correlation=round(float(np.mean(corr[np.triu_indices_from(corr, k=1)])), 4)
            if len(symbols) > 1
            else 0.0,
        )

        return CorrelationMatrix(
            symbols=symbols,
            matrix=corr.tolist(),
        )

    def compute_covariance(
        self,
        symbols: list[str],
        returns_matrix: dict[str, list[float]],
        annualize: bool = True,
    ) -> CovarianceMatrix:
        """Compute covariance matrix (optionally annualized).

        Args:
            symbols: Ordered list of symbols.
            returns_matrix: Symbol -> list of daily returns.
            annualize: If True, scale by 252 trading days.

        Returns:
            CovarianceMatrix for use in optimization.
        """
        matrix = self._build_aligned_matrix(symbols, returns_matrix)

        cov = np.cov(matrix, ddof=1)

        if annualize:
            cov *= TRADING_DAYS_PER_YEAR

        cov = np.nan_to_num(cov, nan=0.0)

        return CovarianceMatrix(
            symbols=symbols,
            matrix=cov.tolist(),
            annualized=annualize,
        )

    @staticmethod
    def _build_aligned_matrix(
        symbols: list[str],
        returns_matrix: dict[str, list[float]],
    ) -> np.ndarray:
        """Build an (n_assets x n_observations) numpy matrix.

        All return series must have the same length (pre-aligned).
        """
        if not symbols:
            raise ValueError("At least one symbol is required")

        arrays = []
        expected_len = None

        for sym in symbols:
            if sym not in returns_matrix:
                raise ValueError(f"Missing returns for symbol: {sym}")
            arr = returns_matrix[sym]
            if expected_len is None:
                expected_len = len(arr)
            elif len(arr) != expected_len:
                raise ValueError(
                    f"Return series length mismatch for {sym}: "
                    f"expected {expected_len}, got {len(arr)}"
                )
            arrays.append(arr)

        return np.array(arrays)
