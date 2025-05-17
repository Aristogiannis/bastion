"""Add transactions and portfolio_snapshots tables.

Revision ID: 003_add_transactions_snapshots
Revises: 002_add_portfolios_holdings
Create Date: 2026-02-22
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision = "003_add_transactions_snapshots"
down_revision = "002_add_portfolios_holdings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create transactions and portfolio_snapshots tables."""

    # --- transactions ---
    op.create_table(
        "transactions",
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
        sa.Column("transaction_type", sa.String(10), nullable=False),
        sa.Column("quantity", sa.Numeric(16, 8), nullable=False),
        sa.Column("price", sa.Numeric(12, 4), nullable=False),
        sa.Column(
            "fees",
            sa.Numeric(10, 4),
            nullable=False,
            server_default="0",
        ),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column(
            "executed_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_transactions_portfolio_executed",
        "transactions",
        ["portfolio_id", sa.text("executed_at DESC")],
    )

    # --- portfolio_snapshots ---
    op.create_table(
        "portfolio_snapshots",
        sa.Column(
            "id",
            sa.BigInteger,
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "portfolio_id",
            UUID(as_uuid=True),
            sa.ForeignKey("portfolios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("total_value", sa.Numeric(16, 4), nullable=False),
        sa.Column("total_cost", sa.Numeric(16, 4), nullable=False),
        sa.Column("daily_pnl", sa.Numeric(16, 4), nullable=False),
        sa.Column("snapshot_date", sa.Date, nullable=False),
        sa.Column("holdings_json", JSONB, nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_unique_constraint(
        "uq_snapshots_portfolio_date",
        "portfolio_snapshots",
        ["portfolio_id", "snapshot_date"],
    )


def downgrade() -> None:
    """Drop portfolio_snapshots and transactions tables."""
    op.drop_constraint(
        "uq_snapshots_portfolio_date", "portfolio_snapshots", type_="unique"
    )
    op.drop_table("portfolio_snapshots")

    op.drop_index(
        "ix_transactions_portfolio_executed", table_name="transactions"
    )
    op.drop_table("transactions")
