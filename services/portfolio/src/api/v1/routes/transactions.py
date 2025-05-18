"""Transaction recording API routes."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from bastion_common.middleware.error_handler import AuthorizationError, NotFoundError

from src.api.middleware.auth_middleware import get_current_user
from src.api.v1.dependencies import (
    get_portfolio_repository,
    get_record_transaction_use_case,
    get_transaction_repository,
)
from src.application.use_cases.record_transaction import RecordTransactionUseCase
from src.domain.models.transaction import TransactionCreate, TransactionDetail
from src.domain.models.user import User
from src.domain.repositories.portfolio_repository import PortfolioRepository
from src.domain.repositories.transaction_repository import TransactionRepository

router = APIRouter(
    prefix="/portfolios/{portfolio_id}/transactions",
    tags=["transactions"],
)


# ------------------------------------------------------------------
# Helper
# ------------------------------------------------------------------


async def _validate_portfolio_ownership(
    portfolio_id: UUID,
    user: User,
    repo: PortfolioRepository,
) -> None:
    """Ensure the portfolio exists and is owned by the authenticated user."""
    portfolio = await repo.get_by_id(portfolio_id)
    if portfolio is None:
        raise NotFoundError(f"Portfolio {portfolio_id} not found")
    if portfolio.user_id != user.id:
        raise AuthorizationError("You do not own this portfolio")


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@router.post("/", response_model=TransactionDetail, status_code=status.HTTP_201_CREATED)
async def record_transaction(
    portfolio_id: UUID,
    body: TransactionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    portfolio_repo: Annotated[PortfolioRepository, Depends(get_portfolio_repository)],
    use_case: Annotated[
        RecordTransactionUseCase, Depends(get_record_transaction_use_case)
    ],
) -> TransactionDetail:
    """Record a new transaction (BUY, SELL, or DIVIDEND) in the portfolio."""
    await _validate_portfolio_ownership(portfolio_id, current_user, portfolio_repo)

    transaction = await use_case.execute(portfolio_id, body)

    return TransactionDetail(
        id=transaction.id,
        portfolio_id=transaction.portfolio_id,
        symbol=transaction.symbol,
        transaction_type=transaction.transaction_type,
        quantity=transaction.quantity,
        price=transaction.price,
        fees=transaction.fees,
        notes=transaction.notes,
        executed_at=transaction.executed_at,
        created_at=transaction.created_at,
    )


@router.get("/", response_model=list[TransactionDetail])
async def list_transactions(
    portfolio_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    portfolio_repo: Annotated[PortfolioRepository, Depends(get_portfolio_repository)],
    txn_repo: Annotated[TransactionRepository, Depends(get_transaction_repository)],
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[TransactionDetail]:
    """List transactions for a portfolio with pagination."""
    await _validate_portfolio_ownership(portfolio_id, current_user, portfolio_repo)

    transactions = await txn_repo.get_by_portfolio_id(
        portfolio_id, limit=limit, offset=offset
    )

    return [
        TransactionDetail(
            id=t.id,
            portfolio_id=t.portfolio_id,
            symbol=t.symbol,
            transaction_type=t.transaction_type,
            quantity=t.quantity,
            price=t.price,
            fees=t.fees,
            notes=t.notes,
            executed_at=t.executed_at,
            created_at=t.created_at,
        )
        for t in transactions
    ]
