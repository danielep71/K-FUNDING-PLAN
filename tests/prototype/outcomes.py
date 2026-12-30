"""The checks of the results and the outcome of each indicator: CALC-11.

A prototype: the contract rules, and a comment names the step that each part
applies. The checks read the results and never the functions that gave them.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from balances import ASSETS, DEBT, MONTHS, ZERO, Month, ProjectionError, Row, number
from ratios import Case, Ratios
from scenario import BORROWERS, POOLS, RUN, collateral_left

ORDER = ("BREACH", "NOT CALCULATED", "WARNING", "WITHIN LIMIT")


@dataclass(frozen=True)
class Outcome:
    """The outcome of an indicator over the plan."""

    outcome: str
    first_month: int
    months_in_breach: int
    worst: Decimal | None


def differences(case: Case, results: Mapping[int, Ratios]) -> Iterator[tuple[str, int, Decimal]]:
    """Steps 1 to 6: the check, the month and the amount by which it fails."""
    for month in case.months[1:]:
        yield "balance", month.number, balance(month) - balance(case.months[0])
        yield from (("negative balance", month.number, min(ZERO, value))
                    for item, value in month.balances.items() if item != "equity")
        yield "cash and shortfall", month.number, (
            month.balances["cash"] - month.cash_shortfall - month.cash_position)
        yield "cash or shortfall", month.number, min(month.balances["cash"],
                                                     month.cash_shortfall)
        yield "buffer bridge", month.number, results[month.number].buffer_difference
        before = case.months[month.number - 1]
        yield "reserve bridge", month.number, (month.net_reserve - before.net_reserve
                                               - sum(month.reserve_changes.values(), ZERO))
    yield from stocks(case.months)
    yield from collateral(case)
    yield from issuance(case)
    yield from (("undrawn lines", month, min(ZERO, case.stress.undrawn[item, month]))
                for item in BORROWERS for month in RUN)


def balance(month: Month) -> Decimal:
    """Step 1, by step 15 of CALC-02, from the closing balances alone."""
    return (sum((value if item in ASSETS else -value
                 for item, value in month.balances.items()), ZERO)
            + month.result_outside_cash - month.cash_shortfall)


def stocks(months: Sequence[Month]) -> Iterator[tuple[str, int, Decimal]]:
    """Step 2: month 36 less month 0 is the sum of the movements."""
    for item in months[0].balances:
        if item != "cash":
            moved = sum((month.movements[item].cash + month.movements[item].non_cash
                         - month.impairment.get(item, ZERO) for month in months[1:]), ZERO)
            yield f"stock of {item}", MONTHS, (months[-1].balances[item]
                                               - months[0].balances[item] - moved)
    yield "stock of the cash position", MONTHS, (
        months[-1].cash_position - months[0].cash_position
        - sum((month.net_cash_flow for month in months[1:]), ZERO))


def collateral(case: Case) -> Iterator[tuple[str, int, Decimal]]:
    """Step 4: nothing is pledged twice, nor above what there is."""
    for month in RUN:
        yield from ((f"collateral {name}", month, min(ZERO, held.free))
                    for name, held in case.months[month].classes.items())
        yield from ((f"collateral {source}", month, min(ZERO, collateral_left(
            case.bank, case.issuance, case.actions, source, "", month)))
            for source in ("OTHER", "RETAINED"))
        yield from ((f"assets of {pool}", month, min(ZERO, case.issuance.free[pool, month]))
                    for pool in POOLS.values())


def issuance(case: Case) -> Iterator[tuple[str, int, Decimal]]:
    """Step 5."""
    found = case.issuance
    for channel in DEBT:
        for month in RUN:
            key = channel, month
            yield f"issuance of {channel}", month, min(ZERO, found.planned[key]
                                                       - found.placed[key])
        for year in range(1, MONTHS // 12 + 1):
            placed = sum((found.placed[channel, month]
                          for month in range(12 * year - 11, 12 * year + 1)), ZERO)
            yield f"capacity of {channel}", 12 * year, min(ZERO, found.capacity[channel, year]
                                                           - placed)


def check(case: Case, results: Mapping[int, Ratios]) -> Decimal:
    """Step 7: the largest difference, which must be within the tolerance."""
    largest = ZERO
    for name, month, difference in differences(case, results):
        if abs(difference) > case.bank.tolerance:
            raise ProjectionError("CHECK FAILED", f"month {month}: {name} differs by {difference}")
        largest = max(largest, abs(difference))
    return largest


def indicators(month: Month, result: Ratios) -> dict[str, Decimal | None]:
    """The value of each indicator of DS-18. The funding cost comes with #14 (step 10)."""
    return {"LCR": result.lcr, "NSFR": result.nsfr, "SURVIVAL DAYS": result.survival_days,
            "LOAN TO DEPOSIT": result.loan_to_deposit, "WHOLESALE SHARE": result.wholesale_share,
            "ENCUMBRANCE": result.encumbrance, "TOP 10 DEPOSITORS": result.top_10_depositors,
            "MREL ON TREA MARGIN": result.mrel_margin, "LIQUIDITY RESERVE": month.net_reserve,
            "FUNDING COST": None}


def judge(limits: Row, value: Decimal | None) -> str:
    """Steps 8 and 10."""
    if value is None:
        return "NOT CALCULATED"
    sign = 1 if limits["direction"] == "MINIMUM" else -1
    if sign * value < sign * number(limits, "limit"):
        return "BREACH"
    return "WARNING" if sign * value < sign * number(limits, "warning") else "WITHIN LIMIT"


def judge_month(limits: Row, month: Month, result: Ratios) -> str:
    """Step 9: with a cash shortfall the LCR is a breach whatever its value."""
    name = limits["indicator"]
    if name == "LCR" and month.cash_shortfall:
        return "BREACH"
    return judge(limits, indicators(month, result)[name])


def outcomes(before: Case, after: Case, results_before: Mapping[int, Ratios],
             results_after: Mapping[int, Ratios]) -> dict[str, Outcome]:
    """Steps 8 to 11."""
    found = {}
    for limits in after.bank.tables["limits.csv"]:
        name = limits["indicator"]
        monthly, values = [], []
        for month in RUN:
            value = indicators(after.months[month], results_after[month])[name]
            outcome = judge_month(limits, after.months[month], results_after[month])
            # Step 9: an LCR that is good only with the actions is at least a warning.
            alone = judge_month(limits, before.months[month], results_before[month])
            if name == "LCR" and outcome == "WITHIN LIMIT" and alone == "BREACH":
                outcome = "WARNING"
            monthly.append(outcome)
            values += [value] if value is not None else []
        worst = min(monthly, key=ORDER.index)
        extreme = min if limits["direction"] == "MINIMUM" else max
        found[name] = Outcome(worst, monthly.index(worst) + 1, monthly.count("BREACH"),
                              extreme(values) if values else None)
    return found
