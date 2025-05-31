"""Portfolio CRUD API routes."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from bastion_common.middleware.error_handler import AuthorizationError, NotFoundError

from src.api.middleware.auth_middleware import get_current_user
from src.api.v1.dependencies import (
    get_create_portfolio_use_case,
    get_delete_portfolio_use_case,
    get_holding_repository,
    get_performance_use_case,
    get_portfolio_repository,
    get_portfolios_use_case,
    get_update_portfolio_use_case,
)
from src.application.use_cases.create_portfolio import (
    CreatePortfolioUseCase,
    DeletePortfolioUseCase,
    GetPortfoliosUseCase,
    UpdatePortfolioUseCase,
)
from src.application.use_cases.get_portfolio_performance import (
    GetPortfolioPerformanceUseCase,
    PerformanceResponse,
)
from src.domain.models.holding import HoldingDetail
from src.domain.models.portfolio import PortfolioCreate, PortfolioSummary, PortfolioUpdate
from src.domain.models.user import User
from src.domain.repositories.holding_repository import HoldingRepository
from src.domain.repositories.portfolio_repository import PortfolioRepository

router = APIRouter(prefix="/portfolios", tags=["portfolios"])


# ------------------------------------------------------------------
# Helper
# ------------------------------------------------------------------


async def _get_owned_portfolio(
    portfolio_id: UUID,
    user: User,
    repo: PortfolioRepository,
):
    """Fetch a portfolio and verify the user owns it.

    Raises NotFoundError / AuthorizationError as appropriate.
    """
    portfolio = await repo.get_by_id(portfolio_id)
    if portfolio is None:
        raise NotFoundError(f"Portfolio {portfolio_id} not found")
    if portfolio.user_id != user.id:
        raise AuthorizationError("You do not own this portfolio")
    return portfolio


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@router.get("/", response_model=list[PortfolioSummary])
async def list_portfolios(
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetPortfoliosUseCase, Depends(get_portfolios_use_case)],
) -> list[PortfolioSummary]:
    """List all portfolios for the authenticated user."""
    portfolios = await use_case.execute(current_user.id)
    return [
        PortfolioSummary(
            id=p.id,
            name=p.name,
            description=p.description,
            benchmark=p.benchmark,
            created_at=p.created_at,
        )
        for p in portfolios
    ]


@router.post("/", response_model=PortfolioSummary, status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    body: PortfolioCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[CreatePortfolioUseCase, Depends(get_create_portfolio_use_case)],
) -> PortfolioSummary:
    """Create a new portfolio for the authenticated user."""
    portfolio = await use_case.execute(body, current_user.id)
    return PortfolioSummary(
        id=portfolio.id,
        name=portfolio.name,
        description=portfolio.description,
        benchmark=portfolio.benchmark,
        created_at=portfolio.created_at,
    )


@router.get("/{portfolio_id}", response_model=PortfolioSummary)
async def get_portfolio(
    portfolio_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    repo: Annotated[PortfolioRepository, Depends(get_portfolio_repository)],
) -> PortfolioSummary:
    """Retrieve a single portfolio by ID (must be owned by the user)."""
    portfolio = await _get_owned_portfolio(portfolio_id, current_user, repo)
    return PortfolioSummary(
        id=portfolio.id,
        name=portfolio.name,
        description=portfolio.description,
        benchmark=portfolio.benchmark,
        created_at=portfolio.created_at,
    )


@router.put("/{portfolio_id}", response_model=PortfolioSummary)
async def update_portfolio(
    portfolio_id: UUID,
    body: PortfolioUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[UpdatePortfolioUseCase, Depends(get_update_portfolio_use_case)],
) -> PortfolioSummary:
    """Update a portfolio (must be owned by the user)."""
    portfolio = await use_case.execute(portfolio_id, body, current_user.id)
    return PortfolioSummary(
        id=portfolio.id,
        name=portfolio.name,
        description=portfolio.description,
        benchmark=portfolio.benchmark,
        created_at=portfolio.created_at,
    )


@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_portfolio(
    portfolio_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[DeletePortfolioUseCase, Depends(get_delete_portfolio_use_case)],
) -> Response:
    """Delete a portfolio (must be owned by the user)."""
    await use_case.execute(portfolio_id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{portfolio_id}/holdings", response_model=list[HoldingDetail])
async def list_holdings(
    portfolio_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    portfolio_repo: Annotated[PortfolioRepository, Depends(get_portfolio_repository)],
    holding_repo: Annotated[HoldingRepository, Depends(get_holding_repository)],
) -> list[HoldingDetail]:
    """List all holdings for a portfolio (must be owned by the user)."""
    await _get_owned_portfolio(portfolio_id, current_user, portfolio_repo)

    holdings = await holding_repo.get_by_portfolio_id(portfolio_id)
    return [
        HoldingDetail(
            id=h.id,
            symbol=h.symbol,
            quantity=h.quantity,
            avg_cost_basis=h.avg_cost_basis,
        )
        for h in holdings
    ]


@router.get("/{portfolio_id}/performance", response_model=PerformanceResponse)
async def get_portfolio_performance(
    portfolio_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    portfolio_repo: Annotated[PortfolioRepository, Depends(get_portfolio_repository)],
    use_case: Annotated[
        GetPortfolioPerformanceUseCase, Depends(get_performance_use_case)
    ],
    period: Annotated[
        Literal["1d", "1w", "1m", "3m", "6m", "1y", "ytd", "all"],
        Query(description="Performance reporting period"),
    ] = "1m",
) -> PerformanceResponse:
    """Return performance metrics for a portfolio over the given period.

    Requires authentication and verifies portfolio ownership before
    delegating to the performance use case.
    """
    await _get_owned_portfolio(portfolio_id, current_user, portfolio_repo)
    return await use_case.execute(portfolio_id, period)
