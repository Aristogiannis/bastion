"""Correlation and covariance matrix models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CorrelationMatrix(BaseModel):
    """Pairwise correlation between portfolio assets."""

    symbols: list[str]
    matrix: list[list[float]] = Field(
        description="N x N correlation matrix (values -1 to 1)"
    )

    @property
    def size(self) -> int:
        return len(self.symbols)

    def get_pair(self, sym_a: str, sym_b: str) -> float | None:
        """Look up correlation between two symbols."""
        try:
            i = self.symbols.index(sym_a)
            j = self.symbols.index(sym_b)
            return self.matrix[i][j]
        except (ValueError, IndexError):
            return None


class CovarianceMatrix(BaseModel):
    """Covariance matrix for portfolio optimization."""

    symbols: list[str]
    matrix: list[list[float]] = Field(
        description="N x N annualized covariance matrix"
    )
    annualized: bool = True
