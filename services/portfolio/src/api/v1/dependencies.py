"""FastAPI dependency functions for the v1 API layer."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.interfaces.price_service import PriceService
from src.application.use_cases.authenticate_user import (
    LoginUserUseCase,
    RefreshTokenUseCase,
    RegisterUserUseCase,
)
from src.application.use_cases.create_portfolio import (
    CreatePortfolioUseCase,
    DeletePortfolioUseCase,
    GetPortfoliosUseCase,
    UpdatePortfolioUseCase,
)
from src.application.use_cases.get_portfolio_performance import (
    GetPortfolioPerformanceUseCase,
)
from src.application.use_cases.record_transaction import RecordTransactionUseCase
from src.domain.repositories.holding_repository import HoldingRepository
from src.domain.repositories.portfolio_repository import PortfolioRepository
from src.domain.repositories.transaction_repository import TransactionRepository
from src.domain.repositories.user_repository import UserRepository
from src.domain.services.cost_basis_calculator import (
    CostBasisCalculator,
    FIFOStrategy,
)
from src.domain.services.portfolio_valuation import PortfolioValuationService
from src.infrastructure.auth.jwt_service import JWTService
from src.infrastructure.auth.password_hasher import PasswordHasher
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.database import get_session
from src.infrastructure.persistence.postgres_holding_repo import (
    PostgresHoldingRepository,
)
from src.infrastructure.persistence.postgres_portfolio_repo import (
    PostgresPortfolioRepository,
)
from src.infrastructure.persistence.postgres_transaction_repo import (
    PostgresTransactionRepository,
)
from src.infrastructure.persistence.postgres_user_repo import PostgresUserRepository


async def get_db_session(
    session: AsyncSession = Depends(get_session),
) -> AsyncIterator[AsyncSession]:
    """Provide a database session to route handlers."""
    yield session


def get_app_settings() -> Settings:
    """Provide the application settings to route handlers."""
    return get_settings()


# ------------------------------------------------------------------
# Infrastructure dependencies
# ------------------------------------------------------------------


def get_password_hasher() -> PasswordHasher:
    """Provide a PasswordHasher instance."""
    return PasswordHasher()


def get_jwt_service(
    settings: Settings = Depends(get_app_settings),
) -> JWTService:
    """Provide a JWTService configured from application settings."""
    return JWTService(
        jwt_secret=settings.jwt_secret,
        jwt_algorithm=settings.jwt_algorithm,
        access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
        refresh_token_expire_days=settings.jwt_refresh_token_expire_days,
    )


async def get_user_repository(
    session: AsyncSession = Depends(get_session),
) -> UserRepository:
    """Provide a UserRepository backed by PostgreSQL."""
    return PostgresUserRepository(session)


async def get_portfolio_repository(
    session: AsyncSession = Depends(get_session),
) -> PortfolioRepository:
    """Provide a PortfolioRepository backed by PostgreSQL."""
    return PostgresPortfolioRepository(session)


async def get_holding_repository(
    session: AsyncSession = Depends(get_session),
) -> HoldingRepository:
    """Provide a HoldingRepository backed by PostgreSQL."""
    return PostgresHoldingRepository(session)


# ------------------------------------------------------------------
# Use-case dependencies (auth)
# ------------------------------------------------------------------


async def get_register_use_case(
    repo: UserRepository = Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
) -> RegisterUserUseCase:
    """Provide the RegisterUserUseCase with its dependencies."""
    return RegisterUserUseCase(user_repository=repo, password_hasher=hasher)


async def get_login_use_case(
    repo: UserRepository = Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
    jwt_svc: JWTService = Depends(get_jwt_service),
) -> LoginUserUseCase:
    """Provide the LoginUserUseCase with its dependencies."""
    return LoginUserUseCase(
        user_repository=repo,
        password_hasher=hasher,
        jwt_service=jwt_svc,
    )


async def get_refresh_use_case(
    jwt_svc: JWTService = Depends(get_jwt_service),
) -> RefreshTokenUseCase:
    """Provide the RefreshTokenUseCase with its dependencies."""
    return RefreshTokenUseCase(jwt_service=jwt_svc)


# ------------------------------------------------------------------
# Use-case dependencies (portfolio)
# ------------------------------------------------------------------


async def get_create_portfolio_use_case(
    repo: PortfolioRepository = Depends(get_portfolio_repository),
) -> CreatePortfolioUseCase:
    """Provide the CreatePortfolioUseCase with its dependencies."""
    return CreatePortfolioUseCase(portfolio_repository=repo)


async def get_portfolios_use_case(
    repo: PortfolioRepository = Depends(get_portfolio_repository),
) -> GetPortfoliosUseCase:
    """Provide the GetPortfoliosUseCase with its dependencies."""
    return GetPortfoliosUseCase(portfolio_repository=repo)


async def get_update_portfolio_use_case(
    repo: PortfolioRepository = Depends(get_portfolio_repository),
) -> UpdatePortfolioUseCase:
    """Provide the UpdatePortfolioUseCase with its dependencies."""
    return UpdatePortfolioUseCase(portfolio_repository=repo)


async def get_delete_portfolio_use_case(
    repo: PortfolioRepository = Depends(get_portfolio_repository),
) -> DeletePortfolioUseCase:
    """Provide the DeletePortfolioUseCase with its dependencies."""
    return DeletePortfolioUseCase(portfolio_repository=repo)


# ------------------------------------------------------------------
# Infrastructure dependencies (transactions)
# ------------------------------------------------------------------


async def get_transaction_repository(
    session: AsyncSession = Depends(get_session),
) -> TransactionRepository:
    """Provide a TransactionRepository backed by PostgreSQL."""
    return PostgresTransactionRepository(session)


def get_cost_basis_calculator() -> CostBasisCalculator:
    """Provide a CostBasisCalculator with the default FIFO strategy."""
    return CostBasisCalculator(strategy=FIFOStrategy())


# ------------------------------------------------------------------
# Use-case dependencies (transactions)
# ------------------------------------------------------------------


async def get_record_transaction_use_case(
    txn_repo: TransactionRepository = Depends(get_transaction_repository),
    holding_repo: HoldingRepository = Depends(get_holding_repository),
    calculator: CostBasisCalculator = Depends(get_cost_basis_calculator),
) -> RecordTransactionUseCase:
    """Provide the RecordTransactionUseCase with its dependencies."""
    return RecordTransactionUseCase(
        transaction_repository=txn_repo,
        holding_repository=holding_repo,
        cost_basis_calculator=calculator,
    )


# ------------------------------------------------------------------
# Infrastructure dependencies (pricing / valuation)
# ------------------------------------------------------------------


def get_price_service(request: Request) -> PriceService:
    """Provide the PriceService from application state.

    The ``MarketDataClient`` is created once during application lifespan
    and stored on ``app.state.price_service``.
    """
    return request.app.state.price_service


async def get_valuation_service(
    holding_repo: HoldingRepository = Depends(get_holding_repository),
    price_service: PriceService = Depends(get_price_service),
) -> PortfolioValuationService:
    """Provide a PortfolioValuationService with its dependencies."""
    return PortfolioValuationService(
        holding_repository=holding_repo,
        price_service=price_service,
    )


# ------------------------------------------------------------------
# Use-case dependencies (performance)
# ------------------------------------------------------------------


async def get_performance_use_case(
    portfolio_repo: PortfolioRepository = Depends(get_portfolio_repository),
    holding_repo: HoldingRepository = Depends(get_holding_repository),
    price_service: PriceService = Depends(get_price_service),
) -> GetPortfolioPerformanceUseCase:
    """Provide the GetPortfolioPerformanceUseCase with its dependencies."""
    return GetPortfolioPerformanceUseCase(
        portfolio_repository=portfolio_repo,
        holding_repository=holding_repo,
        price_service=price_service,
    )
