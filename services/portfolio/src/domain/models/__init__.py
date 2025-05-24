# Domain value objects and entities
#
# This package contains the core domain models for the portfolio service:
# - User accounts and authentication
# - Portfolio (named collection of holdings)
# - Holding (position in an asset within a portfolio)
# - Transaction (buy/sell/dividend records)
# - Portfolio valuation (point-in-time enriched snapshot)
# - Portfolio events (domain events for inter-service communication)

from src.domain.models.holding import Holding, HoldingDetail
from src.domain.models.portfolio import (
    Portfolio,
    PortfolioCreate,
    PortfolioSummary,
    PortfolioUpdate,
)
from src.domain.models.transaction import (
    Transaction,
    TransactionCreate,
    TransactionDetail,
    TransactionType,
)
from src.domain.models.user import User, UserCreate, UserResponse
from src.domain.services.portfolio_valuation import PortfolioValuation
from src.domain.events.portfolio_events import (
    PortfolioUpdatedEvent,
    TransactionRecordedEvent,
)

__all__ = [
    # Holdings
    "Holding",
    "HoldingDetail",
    # Portfolio
    "Portfolio",
    "PortfolioCreate",
    "PortfolioSummary",
    "PortfolioUpdate",
    # Transactions
    "Transaction",
    "TransactionCreate",
    "TransactionDetail",
    "TransactionType",
    # Users
    "User",
    "UserCreate",
    "UserResponse",
    # Valuation
    "PortfolioValuation",
    # Events
    "PortfolioUpdatedEvent",
    "TransactionRecordedEvent",
]
