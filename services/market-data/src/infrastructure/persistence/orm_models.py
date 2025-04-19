"""SQLAlchemy 2.0 ORM models for market data persistence.

Maps domain entities to PostgreSQL tables. These models are internal
to the infrastructure layer and should not leak into domain or
application code.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, Index, Numeric, String, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Shared declarative base for all market-data ORM models."""

    pass


class HistoricalPriceModel(Base):
    """ORM model for the ``historical_prices`` table.

    Stores daily OHLCV bars keyed by (symbol, date).
    """

    __tablename__ = "historical_prices"

    __table_args__ = (
        UniqueConstraint("symbol", "date", name="uq_historical_prices_symbol_date"),
        Index("ix_historical_prices_symbol_date_desc", "symbol", text("date DESC")),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )
    symbol: Mapped[str] = mapped_column(String(10), nullable=False)
    date: Mapped[datetime] = mapped_column(Date, nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    adjusted_close: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default="now()",
    )

    def __repr__(self) -> str:
        return (
            f"<HistoricalPriceModel(symbol={self.symbol!r}, "
            f"date={self.date}, close={self.close})>"
        )


class SymbolModel(Base):
    """ORM model for the ``symbols`` table.

    Represents a tradeable financial instrument with metadata.
    """

    __tablename__ = "symbols"

    symbol: Mapped[str] = mapped_column(String(10), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(20), nullable=False)
    exchange: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sector: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default="now()",
    )

    def __repr__(self) -> str:
        return (
            f"<SymbolModel(symbol={self.symbol!r}, "
            f"name={self.name!r}, active={self.is_active})>"
        )
