"""Term deposits under stress: step 2 of CALC-03, for one customer deposit item.

A prototype beside balances.py: it shows the rule with numbers before the VBA code
exists, and it validates no rule. A term deposit that is not renewed leaves once, so
the maturities of the later months fall with the term deposits that are left.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from decimal import Decimal

ZERO = Decimal(0)


@dataclasses.dataclass(frozen=True)
class Plan:
    """One month of the plan of the bank, with the renewal of the scenario."""

    new: Decimal  # DS-04.new_term_deposits, renewals included
    maturities: Decimal
    planned_renewal: Decimal
    renewal: Decimal  # the estimate or, in the acute phase, the lower of it and the scenario


@dataclasses.dataclass(frozen=True)
class Stressed:
    maturities: Decimal
    renewal_change: Decimal
    balance: Decimal


def term_deposits(opening: Decimal, plan: Sequence[Plan]) -> list[Stressed]:
    """The term deposits month by month. The plan must have passed DV-12 and DV-13."""
    opening_left = planned = balance = opening
    months = []
    for month in plan:
        # The opening stock falls due first; what the plan took later, in the share kept.
        of_opening = min(opening_left, month.maturities)
        taken = planned - opening_left
        kept = (balance - opening_left) / taken if taken else ZERO
        maturities = of_opening + (month.maturities - of_opening) * kept
        change = maturities * month.renewal - month.maturities * month.planned_renewal
        opening_left -= of_opening
        planned += month.new - month.maturities
        balance += month.new + change - maturities
        months.append(Stressed(maturities, change, balance))
    return months
