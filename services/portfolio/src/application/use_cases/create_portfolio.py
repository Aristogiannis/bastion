"""Portfolio CRUD use cases."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from bastion_common.middleware.error_handler import AuthorizationError, NotFoundError

from src.domain.models.portfolio import Portfolio, PortfolioCreate, PortfolioUpdate
from src.domain.repositories.portfolio_repository import PortfolioRepository


class CreatePortfolioUseCase:
    """Creates a new portfolio for a user.

    Accepts a PortfolioCreate DTO and the authenticated user's ID,
    builds the aggregate root, and persists it.
    """

    def __init__(self, portfolio_repository: PortfolioRepository) -> None:
        self._repo = portfolio_repository

    async def execute(self, dto: PortfolioCreate, user_id: UUID) -> Portfolio:
        """Create and persist a new portfolio.

        Returns the saved portfolio entity with generated ID and timestamps.
        """
        portfolio = Portfolio(
            user_id=user_id,
            name=dto.name,
            description=dto.description,
            benchmark=dto.benchmark,
        )
        return await self._repo.save(portfolio)


class GetPortfoliosUseCase:
    """Retrieves all portfolios for a given user."""

    def __init__(self, portfolio_repository: PortfolioRepository) -> None:
        self._repo = portfolio_repository

    async def execute(self, user_id: UUID) -> list[Portfolio]:
        """Return all portfolios belonging to the user."""
        return await self._repo.get_by_user_id(user_id)


class UpdatePortfolioUseCase:
    """Updates an existing portfolio.

    Validates that the portfolio exists and that the requesting user
    is the owner before applying changes.
    """

    def __init__(self, portfolio_repository: PortfolioRepository) -> None:
        self._repo = portfolio_repository

    async def execute(
        self, portfolio_id: UUID, dto: PortfolioUpdate, user_id: UUID
    ) -> Portfolio:
        """Update portfolio fields and persist.

        Raises
        ------
        NotFoundError
            If the portfolio does not exist.
        AuthorizationError
            If the requesting user does not own the portfolio.
        """
        portfolio = await self._repo.get_by_id(portfolio_id)
        if portfolio is None:
            raise NotFoundError(f"Portfolio {portfolio_id} not found")

        if portfolio.user_id != user_id:
            raise AuthorizationError("You do not own this portfolio")

        if dto.name is not None:
            portfolio.name = dto.name
        if dto.description is not None:
            portfolio.description = dto.description
        if dto.benchmark is not None:
            portfolio.benchmark = dto.benchmark

        portfolio.updated_at = datetime.now(timezone.utc)
        return await self._repo.update(portfolio)


class DeletePortfolioUseCase:
    """Deletes a portfolio after verifying user ownership."""

    def __init__(self, portfolio_repository: PortfolioRepository) -> None:
        self._repo = portfolio_repository

    async def execute(self, portfolio_id: UUID, user_id: UUID) -> None:
        """Delete the portfolio.

        Raises
        ------
        NotFoundError
            If the portfolio does not exist.
        AuthorizationError
            If the requesting user does not own the portfolio.
        """
        portfolio = await self._repo.get_by_id(portfolio_id)
        if portfolio is None:
            raise NotFoundError(f"Portfolio {portfolio_id} not found")

        if portfolio.user_id != user_id:
            raise AuthorizationError("You do not own this portfolio")

        await self._repo.delete(portfolio_id)
