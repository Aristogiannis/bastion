"""Add portfolios and holdings tables.

Revision ID: 002_add_portfolios_holdings
Revises: 001_initial_portfolio
Create Date: 2026-02-22
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision = "002_add_portfolios_holdings"
down_revision = "001_initial_portfolio"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create portfolios and holdings tables with FKs and indexes."""

    # --- portfolios ---
    op.create_table(
        "portfolios",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column(
            "benchmark",
            sa.String(10),
            nullable=False,
            server_default="SPY",
        ),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index("ix_portfolios_user_id", "portfolios", ["user_id"])

    # --- holdings ---
    op.create_table(
        "holdings",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "portfolio_id",
            UUID(as_uuid=True),
            sa.ForeignKey("portfolios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("symbol", sa.String(10), nullable=False),
        sa.Column(
            "quantity",
            sa.Numeric(16, 8),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "avg_cost_basis",
            sa.Numeric(12, 4),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index("ix_holdings_portfolio_id", "holdings", ["portfolio_id"])
    op.create_unique_constraint(
        "uq_holdings_portfolio_symbol",
        "holdings",
        ["portfolio_id", "symbol"],
    )


def downgrade() -> None:
    """Drop holdings and portfolios tables."""
    op.drop_constraint(
        "uq_holdings_portfolio_symbol", "holdings", type_="unique"
    )
    op.drop_index("ix_holdings_portfolio_id", table_name="holdings")
    op.drop_table("holdings")

    op.drop_index("ix_portfolios_user_id", table_name="portfolios")
    op.drop_table("portfolios")
