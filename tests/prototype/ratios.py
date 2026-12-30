"""The reserve, the memo items and the ratios: CALC-06 to CALC-10.

A prototype: the contracts rule, and a comment names the step that each part
applies. Every function reads one month of a projection, before or after the
actions; a ratio without a denominator is None.
"""

from __future__ import annotations

import calendar
import datetime
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from balances import ASSETS, DEBT, RESERVE, ZERO, Bank, Month, Row, number
from scenario import (
    BORROWERS,
    CUSTOMER_DEPOSITS,
    ONE,
    PLANNED,
    Action,
    Issuance,
    Stress,
    collateral_left,
    yes,
)

HALF = Decimal("0.5")
FUNDING = (*CUSTOMER_DEPOSITS, *PLANNED, *DEBT)
# The items with a guaranteed share: the deposits, those of banks and central banks included.
DEPOSITS = (*CUSTOMER_DEPOSITS, "central_bank_deposits", "interbank_funding")
LIABILITIES = (*FUNDING, "derivative_liabilities", "other_liabilities", "equity")
STABLE_DEPOSITS = CUSTOMER_DEPOSITS[:3]
NOT_HQLA = "NOT HQLA"


@dataclass(frozen=True)
class Case:
    """What the ratios read: one projection of one scenario."""

    bank: Bank
    stress: Stress
    issuance: Issuance
    actions: Sequence[Action]  # none, before the actions
    months: Sequence[Month]


@dataclass(frozen=True)
class Ratios:
    """The results of a month."""

    shortfall: Decimal
    residual_collateral: Decimal
    survival_days: Decimal | None
    guaranteed_deposits: Decimal
    long_debt: Decimal
    buffer: Decimal
    buffer_excess: Decimal
    outflows: Decimal
    inflows: Decimal
    lcr: Decimal | None
    buffer_difference: Decimal
    nsfr: Decimal | None
    loan_to_deposit: Decimal | None
    wholesale_share: Decimal | None
    encumbered: Decimal
    encumbrance: Decimal | None
    top_10_depositors: Decimal | None
    mrel_margin: Decimal | None


def divide(above: Decimal, below: Decimal) -> Decimal | None:
    """A ratio, which has no value when its denominator is zero or negative."""
    return above / below if below > 0 else None


def group(bank: Bank, month: Month, name: str) -> Decimal:
    return sum((month.balances[row["item"]] for row in bank.tables["aggregates.csv"]
                if row["aggregate"] == name), ZERO)


def ratios(case: Case, number_: int) -> Ratios:
    bank, month = case.bank, case.months[number_]
    settings = bank.settings
    # CALC-06, steps 3, 5 and 6.
    residual = residual_collateral(case, number_)
    absorbed = (number(settings, "daily_absorption")
                + number(case.stress.scenario, "extra_daily_absorption"))
    buffer, excess, difference = liquidity_buffer(bank, month)
    outflows, inflows = net_outflows(case, number_)
    # CALC-10, steps 1 to 5.
    loans, deposits = (group(bank, month, name) for name in ("customer_loans",
                                                             "customer_deposits"))
    funding = sum((month.balances[item] for item in FUNDING), ZERO)
    encumbered = encumbered_assets(case, number_)
    share = number(month_row(bank, number_), "top_10_share")
    return Ratios(
        shortfall=max(ZERO, number(settings, "target_reserve") - month.net_reserve),
        residual_collateral=residual,
        survival_days=divide(max(ZERO, month.net_reserve + residual), absorbed),
        guaranteed_deposits=sum((month.balances[item] * number(bank.items[item],
                                                               "guaranteed_share")
                                 for item in DEPOSITS), ZERO),
        long_debt=long_debt(case, number_),
        buffer=buffer, buffer_excess=excess, outflows=outflows, inflows=inflows,
        lcr=divide(buffer, outflows - inflows), buffer_difference=difference,
        nsfr=stable_funding(case, number_),
        loan_to_deposit=divide(loans, deposits),
        wholesale_share=divide(funding - deposits, funding),
        encumbered=encumbered, encumbrance=divide(encumbered, month.total_assets),
        top_10_depositors=divide(share * month.balances["corporate_deposits"], deposits),
        mrel_margin=mrel_margin(case, number_))


def month_row(bank: Bank, month: int) -> Row:
    return next(row for row in bank.tables["month_plan.csv"] if int(row["month"]) == month)


def funding_need(case: Case, month: int) -> Decimal:
    """CALC-06, step 1, on the case before the actions."""
    placed = sum((case.issuance.placed[item, month] for item in DEBT), ZERO)
    return placed - case.months[month].net_cash_flow


def funding_gap(case: Case, month: int) -> Decimal:
    """CALC-06, step 2: what the issuance of the month does not fund."""
    return funding_need(case, month) - sum((case.issuance.placed[item, month] for item in DEBT),
                                           ZERO)


def residual_collateral(case: Case, month: int) -> Decimal:
    """CALC-06, step 5."""
    pool = next(row for row in case.bank.tables["collateral_pools.csv"] if row["pool"] == "OTHER")
    haircut = min(ONE, number(pool, "haircut") + case.stress.extra_haircut)
    other, retained = (collateral_left(case.bank, case.issuance, case.actions, source, "", month)
                       for source in ("OTHER", "RETAINED"))
    return other * (1 - haircut) + retained


# ---------------------------------------------------------------------------
# CALC-07: memo items. The undrawn lines are in scenario.py.
# ---------------------------------------------------------------------------

def years_after(date: datetime.date, years: int) -> datetime.date:
    """The same day of a later year, 28 February for a 29 February."""
    last = calendar.monthrange(date.year + years, date.month)[1]
    return date.replace(year=date.year + years, day=min(date.day, last))


def outstanding(bank: Bank, row: Row, month: int) -> bool:
    """A security of DS-05 leaves in the month of its maturity or early repayment."""
    end = row["early_repayment_month"] or (
        bank.months_after_start(row["maturity_date"]) if row["maturity_date"] else "")
    return not end or month < int(end)


def issues(case: Case, month: int) -> Sequence[tuple[int, Row, Decimal, int | None]]:
    """The issues of the plan outstanding: month, terms, amount and month in which they end."""
    found = []
    for (channel, start), amount in case.issuance.placed.items():
        terms = case.bank.channels[channel, (start - 1) // 12 + 1]
        years = terms["original_maturity_years"]
        end = start + int(Decimal(years) * 12) if years else None
        if amount and start <= month and (end is None or month < end):
            found.append((start, terms, amount, end))
    return found


def long_debt(case: Case, month: int) -> Decimal:
    """Step 4."""
    total = ZERO
    for row in case.bank.securities:
        dates = [row[name] for name in ("maturity_date", "first_call_date") if row[name]]
        limit = years_after(datetime.date.fromisoformat(row["issue_date"]), 3)
        if outstanding(case.bank, row, month) and (not dates or min(dates) >= limit.isoformat()):
            total += number(row, "carrying_amount")
    for _, terms, amount, _ in issues(case, month):
        years = [Decimal(terms[name]) for name in ("original_maturity_years", "first_call_years")
                 if terms[name]]
        if not years or min(years) >= 3:
            total += amount
    return total


# ---------------------------------------------------------------------------
# CALC-08: LCR and liquidity buffer
# ---------------------------------------------------------------------------

def capped(level_1: Decimal, covered: Decimal, level_2a: Decimal, level_2b: Decimal) -> Decimal:
    """Step 3: the liquidity buffer after the three caps."""
    return min(level_1 + covered + level_2a + level_2b, level_1 * 100 / 30,
               (level_1 + covered) * 100 / 60, (level_1 + covered + level_2a) * 100 / 85)


def liquidity_buffer(bank: Bank, month: Month) -> tuple[Decimal, Decimal, Decimal]:
    """Steps 1 to 3 and 13: the buffer, the excess over the caps and the buffer difference."""
    cash = max(ZERO, month.cash_position - month.cash_outside)
    amounts, bridge = {}, max(ZERO, month.cash_outside - month.cash_position)
    for name, held in month.classes.items():
        haircut = number(bank.classes[name], "buffer_haircut")
        admitted = name != NOT_HQLA and haircut < 1
        amounts[name] = held.free * (1 - haircut) if admitted else ZERO
        if admitted and held.weight:
            bridge += held.free * (1 - haircut - held.weight)
        else:
            bridge += amounts[name] - held.free * held.weight
    buffer = capped(cash + amounts["LEVEL 1"], amounts["LEVEL 1 COVERED BONDS"],
                    amounts["LEVEL 2A"], amounts["LEVEL 2B"])
    excess = cash + sum(amounts.values(), ZERO) - buffer
    return buffer, excess, buffer - month.net_reserve - (bridge - excess)


def outflow_rate(row: Row) -> Decimal:
    """Step 4: the rate of an item, weighted by its guaranteed and operational shares."""
    guaranteed, operational = number(row, "guaranteed_share"), number(row, "operational_share")
    return (guaranteed * number(row, "guaranteed_outflow_rate")
            + operational * number(row, "operational_outflow_rate")
            + (1 - guaranteed - operational) * number(row, "outflow_rate"))


def net_outflows(case: Case, month: int) -> tuple[Decimal, Decimal]:
    """Steps 4 to 10: the total outflows, and the inflows that count."""
    bank, items = case.bank, case.bank.items
    balances = case.months[month].balances
    due, early = bank.debt_flows()
    total = ZERO
    for item in CUSTOMER_DEPOSITS:
        added = sum((action.outstanding(month) for action in case.actions
                     if action.item == item), ZERO)
        total += (balances[item] - added) * outflow_rate(items[item])
    for item in PLANNED:
        total += case.stress.maturities[item, month + 1] * outflow_rate(items[item])
    for item in DEBT:
        total += ((due[item, month + 1] + early[item, month + 1])
                  * number(items[item], "outflow_rate"))
    for action in case.actions:
        if action.next_repayment(month) == month + 1:
            total += action.outstanding(month) * action.outflow_rate
    for item in BORROWERS:
        total += case.stress.undrawn[item, month] * number(items[item], "undrawn_outflow_rate")
    row = month_row(bank, month)
    total += number(row, "other_outflows_30_days")
    return total, min(number(row, "inflows_30_days"), number(bank.settings, "inflow_cap") * total)


# ---------------------------------------------------------------------------
# CALC-09: NSFR
# ---------------------------------------------------------------------------

def stable_funding(case: Case, number_: int) -> Decimal | None:
    bank, month = case.bank, case.months[number_]
    alive = [action for action in case.actions if action.alive(number_)]

    def factor(item: str) -> Decimal:
        return number(bank.items[item], "stable_funding_factor")

    def by_maturity(action: Action) -> Decimal:
        """Steps 1, 2 and 4: the factor that follows the residual maturity of the action."""
        residual = action.next_repayment(number_) - number_
        return ONE if residual >= 12 else HALF if residual >= 6 else ZERO

    # Step 3.
    available = sum((month.balances[item] * factor(item) for item in LIABILITIES), ZERO)
    for action in alive:
        own = factor(action.item)
        cash = by_maturity(action)
        if cash < 1 and action.item in STABLE_DEPOSITS:
            cash = own
        available += action.cash * (cash - own)
    # Step 5.
    required = sum((month.balances[item] * factor(item) for item in ASSETS if item != RESERVE),
                   ZERO)
    for name, held in month.classes.items():
        own = number(bank.classes[name], "stable_funding_factor")
        carrying = month.class_balances[name]
        required += carrying * own
        for action in alive:
            if (action.source, action.asset_class) == ("RESERVE", name) and held.market_value:
                share = action.collateral / held.market_value
                required += carrying * share * (max(own, by_maturity(action)) - own)
    required += sum((case.stress.undrawn[item, number_]
                     * number(bank.items[item], "undrawn_stable_funding_factor")
                     for item in BORROWERS), ZERO)
    return divide(available, required)


# ---------------------------------------------------------------------------
# CALC-10: other indicators
# ---------------------------------------------------------------------------

def encumbered_assets(case: Case, number_: int) -> Decimal:
    """Step 3."""
    month = case.months[number_]
    total = number(case.bank.settings, "other_encumbered_assets") + case.stress.margins
    for name, held in month.classes.items():
        if held.market_value:
            total += month.class_balances[name] * held.pledged / held.market_value
    total += sum((used for (_, at), used in case.issuance.used.items() if at == number_), ZERO)
    return total + sum((action.pledged(number_) for action in case.actions
                        if action.source == "OTHER"), ZERO)


def mrel_margin(case: Case, number_: int) -> Decimal | None:
    """Steps 6 to 9."""
    bank, settings = case.bank, case.bank.settings
    grown = (group(bank, case.months[number_], "customer_loans")
             - group(bank, case.months[0], "customer_loans"))
    exposure = number(settings, "trea") + grown * number(settings, "rwa_density")
    start = datetime.date.fromisoformat(settings["reference_date"])

    def limit(month: int) -> str:
        """The day from which a maturity is one year after a month-end or more."""
        year, index = divmod(start.year * 12 + start.month - 1 + month, 12)
        end = datetime.date(year, index + 1, calendar.monthrange(year, index + 1)[1])
        return years_after(end, 1).isoformat()

    eligible = number(settings, "eligible_resources")
    for row in bank.securities:
        due = row["maturity_date"] or "9999"
        gone = due < limit(number_) or not outstanding(bank, row, number_)
        if yes(row, "mrel_eligible") and due >= limit(0) and gone:
            eligible -= number(row, "carrying_amount")
    for _, terms, amount, end in issues(case, number_):
        if end is None or end - number_ >= 12:
            eligible += amount * number(terms, "mrel_eligible_share")
    ratio = divide(eligible, exposure)
    return None if ratio is None else ratio - number(settings, "mrel_trea_target")
