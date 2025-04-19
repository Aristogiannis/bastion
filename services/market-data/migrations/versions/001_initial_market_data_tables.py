"""Create initial market data tables (historical_prices, symbols).

Revision ID: 001_a1b2c3d4e5f6
Revises: -
Create Date: 2026-02-22
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# Revision identifiers used by Alembic.
revision: str = "001_a1b2c3d4e5f6"
down_revision: str | None = None
branch_labels: tuple[str, ...] | None = None
depends_on: tuple[str, ...] | None = None


def upgrade() -> None:
    """Create the historical_prices and symbols tables."""

    # -- symbols table --------------------------------------------------
    op.create_table(
        "symbols",
        sa.Column("symbol", sa.String(10), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("asset_type", sa.String(20), nullable=False),
        sa.Column("exchange", sa.String(20), nullable=True),
        sa.Column("sector", sa.String(100), nullable=True),
        sa.Column("industry", sa.String(100), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )

    # -- historical_prices table ----------------------------------------
    op.create_table(
        "historical_prices",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(10), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("open", sa.Numeric(12, 4), nullable=False),
        sa.Column("high", sa.Numeric(12, 4), nullable=False),
        sa.Column("low", sa.Numeric(12, 4), nullable=False),
        sa.Column("close", sa.Numeric(12, 4), nullable=False),
        sa.Column("adjusted_close", sa.Numeric(12, 4), nullable=False),
        sa.Column("volume", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("symbol", "date", name="uq_historical_prices_symbol_date"),
    )

    # Composite index for the most common query pattern: fetch bars for
    # a symbol ordered by date descending (newest first).
    op.create_index(
        "ix_historical_prices_symbol_date_desc",
        "historical_prices",
        ["symbol", sa.text("date DESC")],
    )


def downgrade() -> None:
    """Drop the historical_prices and symbols tables."""
    op.drop_index(
        "ix_historical_prices_symbol_date_desc",
        table_name="historical_prices",
    )
    op.drop_table("historical_prices")
    op.drop_table("symbols")
