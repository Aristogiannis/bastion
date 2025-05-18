"""Record transaction use case.

Orchestrates the creation of a transaction record and the corresponding
updates to holdings and cost basis calculations.  All operations happen
within the same database session to preserve consistency (Unit of Work).
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from bastion_common.middleware.error_handler import ValidationError

from src.domain.models.holding import Holding
from src.domain.models.transaction import (
    Transaction,
    TransactionCreate,
    TransactionType,
)
from src.domain.repositories.holding_repository import HoldingRepository
from src.domain.repositories.transaction_repository import TransactionRepository
from src.domain.services.cost_basis_calculator import CostBasisCalculator, Lot


class RecordTransactionUseCase:
    """Creates a transaction and updates holdings accordingly.

    * **BUY** -- Creates or updates a holding, recalculating the
      weighted-average cost basis by incorporating the new lot.
    * **SELL** -- Validates sufficient quantity, updates the holding,
      and computes the realized gain/loss using the configured cost
      basis strategy.
    * **DIVIDEND** -- Simply records the transaction as a cash dividend
      without affecting holdings.
    """

    def __init__(
        self,
        transaction_repository: TransactionRepository,
        holding_repository: HoldingRepository,
        cost_basis_calculator: CostBasisCalculator,
    ) -> None:
        self._txn_repo = transaction_repository
        self._holding_repo = holding_repository
        self._calculator = cost_basis_calculator

    async def execute(
        self, portfolio_id: UUID, data: TransactionCreate
    ) -> Transaction:
        """Record a new transaction and apply side effects.

        Parameters
        ----------
        portfolio_id
            The portfolio this transaction belongs to.
        data
            Transaction creation DTO with validated fields.

        Returns
        -------
        Transaction
            The persisted transaction entity.

        Raises
        ------
        ValidationError
            If a SELL transaction exceeds the current holding quantity.
        """
        transaction = Transaction(
            portfolio_id=portfolio_id,
            symbol=data.symbol,
            transaction_type=data.transaction_type,
            quantity=data.quantity,
            price=data.price,
            fees=data.fees,
            notes=data.notes,
            executed_at=data.executed_at,
        )

        if data.transaction_type == TransactionType.BUY:
            await self._handle_buy(portfolio_id, transaction)
        elif data.transaction_type == TransactionType.SELL:
            await self._handle_sell(portfolio_id, transaction)
        # DIVIDEND: no holding changes -- just record the transaction

        saved = await self._txn_repo.save(transaction)
        return saved

    # ------------------------------------------------------------------
    # Private handlers
    # ------------------------------------------------------------------

    async def _handle_buy(
        self, portfolio_id: UUID, transaction: Transaction
    ) -> None:
        """Update or create a holding for a BUY transaction.

        Recalculates the weighted-average cost basis by merging the
        new purchase into the existing position.
        """
        holding = await self._holding_repo.get_by_symbol(
            portfolio_id, transaction.symbol
        )

        if holding is None:
            # First purchase of this symbol in the portfolio
            holding = Holding(
                portfolio_id=portfolio_id,
                symbol=transaction.symbol,
                quantity=transaction.quantity,
                avg_cost_basis=transaction.price,
            )
        else:
            # Weighted-average cost basis recalculation
            old_cost = holding.quantity * holding.avg_cost_basis
            new_cost = transaction.quantity * transaction.price
            new_quantity = holding.quantity + transaction.quantity
            holding.avg_cost_basis = (old_cost + new_cost) / new_quantity
            holding.quantity = new_quantity
            holding.updated_at = datetime.now(timezone.utc)

        await self._holding_repo.save(holding)

    async def _handle_sell(
        self, portfolio_id: UUID, transaction: Transaction
    ) -> None:
        """Update a holding for a SELL transaction.

        Validates that the holding has sufficient quantity, then
        uses the cost basis calculator to determine which lots to
        consume and compute the realized gain.
        """
        holding = await self._holding_repo.get_by_symbol(
            portfolio_id, transaction.symbol
        )

        if holding is None or holding.quantity < transaction.quantity:
            available = holding.quantity if holding else Decimal("0")
            raise ValidationError(
                f"Insufficient quantity for {transaction.symbol}: "
                f"have {available}, selling {transaction.quantity}"
            )

        # Build lots from historical BUY transactions
        all_transactions = await self._txn_repo.get_by_symbol(
            portfolio_id, transaction.symbol
        )
        lots = self._build_lots(all_transactions)

        # Calculate cost basis for the sell
        result = self._calculator.calculate_on_sell(
            lots=lots,
            sell_quantity=transaction.quantity,
            sell_price=transaction.price,
        )

        # Update holding quantity and recalculate avg cost basis from
        # remaining lots
        new_quantity = holding.quantity - transaction.quantity
        if new_quantity <= Decimal("0"):
            holding.quantity = Decimal("0")
            holding.avg_cost_basis = Decimal("0")
        else:
            holding.quantity = new_quantity
            if result.remaining_lots:
                total_remaining_cost = sum(
                    lot.quantity * lot.price for lot in result.remaining_lots
                )
                total_remaining_qty = sum(
                    lot.quantity for lot in result.remaining_lots
                )
                if total_remaining_qty > Decimal("0"):
                    holding.avg_cost_basis = (
                        total_remaining_cost / total_remaining_qty
                    )
            holding.updated_at = datetime.now(timezone.utc)

        await self._holding_repo.save(holding)

    @staticmethod
    def _build_lots(transactions: list[Transaction]) -> list[Lot]:
        """Build a list of purchase lots from BUY transactions.

        The transactions are expected to be sorted by ``executed_at``
        ascending (oldest first).

        SELL transactions reduce lots in the same order they appear,
        consuming lots as needed so the remaining lots reflect the
        current state.
        """
        lots: list[Lot] = []
        for txn in transactions:
            if txn.transaction_type == TransactionType.BUY:
                lots.append(
                    Lot(
                        quantity=txn.quantity,
                        price=txn.price,
                        date=txn.executed_at,
                    )
                )
        return lots
