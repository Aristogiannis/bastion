"""Cost basis calculation strategies.

Implements the Strategy pattern for computing realized gains/losses
when selling positions.  Three strategies are provided out of the box:

* **FIFO** -- First In, First Out (sells oldest lots first)
* **LIFO** -- Last In, First Out (sells newest lots first)
* **Average Cost** -- Uses the weighted-average price across all lots
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass
class Lot:
    """An individual purchase lot (a.k.a. tax lot).

    Represents a specific acquisition of shares at a specific price and
    date, used for cost basis tracking.
    """

    quantity: Decimal
    price: Decimal
    date: datetime


@dataclass
class CostBasisResult:
    """Result of a cost basis calculation on a sell event.

    Attributes
    ----------
    realized_gain
        The difference between the sell proceeds and the cost of the
        shares sold (sell_price * sell_qty - cost_of_sold).
    remaining_lots
        The lots that remain after the sale, with quantities adjusted
        for any partially consumed lots.
    cost_of_sold
        The total cost basis of the shares that were sold.
    """

    realized_gain: Decimal
    remaining_lots: list[Lot] = field(default_factory=list)
    cost_of_sold: Decimal = Decimal("0")


class CostBasisStrategy(ABC):
    """Abstract strategy for cost basis calculation."""

    @abstractmethod
    def calculate(
        self, lots: list[Lot], sell_quantity: Decimal
    ) -> CostBasisResult:
        """Calculate cost basis for a sale of *sell_quantity* shares.

        Parameters
        ----------
        lots
            Existing purchase lots (must not be mutated).
        sell_quantity
            Number of shares being sold (positive).

        Returns
        -------
        CostBasisResult
            Contains the cost of shares sold, the remaining lots, and
            realized gain is left to the caller (who knows the sell price).
        """


class FIFOStrategy(CostBasisStrategy):
    """First In, First Out -- sells the oldest lots first."""

    def calculate(
        self, lots: list[Lot], sell_quantity: Decimal
    ) -> CostBasisResult:
        # Sort by date ascending (oldest first)
        sorted_lots = sorted(lots, key=lambda lot: lot.date)
        remaining_qty = sell_quantity
        cost_of_sold = Decimal("0")
        remaining_lots: list[Lot] = []

        for lot in sorted_lots:
            if remaining_qty <= Decimal("0"):
                remaining_lots.append(
                    Lot(quantity=lot.quantity, price=lot.price, date=lot.date)
                )
                continue

            if lot.quantity <= remaining_qty:
                # Consume entire lot
                cost_of_sold += lot.quantity * lot.price
                remaining_qty -= lot.quantity
            else:
                # Partially consume this lot
                cost_of_sold += remaining_qty * lot.price
                leftover = lot.quantity - remaining_qty
                remaining_lots.append(
                    Lot(quantity=leftover, price=lot.price, date=lot.date)
                )
                remaining_qty = Decimal("0")

        return CostBasisResult(
            realized_gain=Decimal("0"),  # Caller sets this
            remaining_lots=remaining_lots,
            cost_of_sold=cost_of_sold,
        )


class LIFOStrategy(CostBasisStrategy):
    """Last In, First Out -- sells the newest lots first."""

    def calculate(
        self, lots: list[Lot], sell_quantity: Decimal
    ) -> CostBasisResult:
        # Sort by date descending (newest first)
        sorted_lots = sorted(lots, key=lambda lot: lot.date, reverse=True)
        remaining_qty = sell_quantity
        cost_of_sold = Decimal("0")
        remaining_lots: list[Lot] = []

        for lot in sorted_lots:
            if remaining_qty <= Decimal("0"):
                remaining_lots.append(
                    Lot(quantity=lot.quantity, price=lot.price, date=lot.date)
                )
                continue

            if lot.quantity <= remaining_qty:
                cost_of_sold += lot.quantity * lot.price
                remaining_qty -= lot.quantity
            else:
                cost_of_sold += remaining_qty * lot.price
                leftover = lot.quantity - remaining_qty
                remaining_lots.append(
                    Lot(quantity=leftover, price=lot.price, date=lot.date)
                )
                remaining_qty = Decimal("0")

        # Restore chronological order for remaining lots
        remaining_lots.sort(key=lambda lot: lot.date)

        return CostBasisResult(
            realized_gain=Decimal("0"),
            remaining_lots=remaining_lots,
            cost_of_sold=cost_of_sold,
        )


class AverageCostStrategy(CostBasisStrategy):
    """Average Cost -- uses the weighted-average price across all lots."""

    def calculate(
        self, lots: list[Lot], sell_quantity: Decimal
    ) -> CostBasisResult:
        total_quantity = sum(lot.quantity for lot in lots)
        if total_quantity == Decimal("0"):
            return CostBasisResult(
                realized_gain=Decimal("0"),
                remaining_lots=[],
                cost_of_sold=Decimal("0"),
            )

        total_cost = sum(lot.quantity * lot.price for lot in lots)
        avg_price = total_cost / total_quantity

        cost_of_sold = sell_quantity * avg_price
        remaining_quantity = total_quantity - sell_quantity

        # Collapse all lots into a single lot at the average price,
        # keeping the earliest date for reference.
        remaining_lots: list[Lot] = []
        if remaining_quantity > Decimal("0"):
            earliest_date = min(lot.date for lot in lots)
            remaining_lots.append(
                Lot(quantity=remaining_quantity, price=avg_price, date=earliest_date)
            )

        return CostBasisResult(
            realized_gain=Decimal("0"),
            remaining_lots=remaining_lots,
            cost_of_sold=cost_of_sold,
        )


class CostBasisCalculator:
    """Facade for cost basis calculations.

    Accepts a pluggable strategy and exposes a single
    ``calculate_on_sell`` method that computes the realized gain or loss.
    """

    def __init__(self, strategy: CostBasisStrategy) -> None:
        self._strategy = strategy

    @property
    def strategy(self) -> CostBasisStrategy:
        """Return the current strategy."""
        return self._strategy

    def calculate_on_sell(
        self,
        lots: list[Lot],
        sell_quantity: Decimal,
        sell_price: Decimal,
    ) -> CostBasisResult:
        """Calculate realized gain/loss for a sell event.

        Parameters
        ----------
        lots
            The existing purchase lots for the position.
        sell_quantity
            Number of shares being sold.
        sell_price
            Price per share at which the shares are sold.

        Returns
        -------
        CostBasisResult
            Includes ``realized_gain``, ``remaining_lots``, and
            ``cost_of_sold``.
        """
        result = self._strategy.calculate(lots, sell_quantity)
        sell_proceeds = sell_quantity * sell_price
        result.realized_gain = sell_proceeds - result.cost_of_sold
        return result
