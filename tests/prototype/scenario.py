"""The scenario, the issuance and the actions: CALC-03, CALC-04 and CALC-05.

A prototype: the contracts rule, and a comment names the step that each part
applies. `apply_stress` writes the movements under stress into the plan of a Bank,
so that balances.py projects them; the other two functions read that Bank.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from decimal import Decimal

from balances import DEBT, MONTHS, ZERO, Bank, Flow, ProjectionError, Row, number
from deposits import Plan, term_deposits

ONE = Decimal(1)
CUSTOMER_DEPOSITS = ("household_deposits", "corporate_deposits", "government_deposits",
                     "other_financial_corporations_deposits")
PLANNED = ("repo_funding", "central_bank_repo", "central_bank_deposits", "interbank_funding",
           "short_term_unsecured_debt", "short_term_secured_debt")
BORROWERS = ("household_loans", "corporate_loans", "other_financial_corporations_loans",
             "government_loans", "credit_institution_loans")
POOLS = {"covered_bonds": "COVER POOL", "asset_backed_securities": "SECURITISATION",
         "other_secured_debt": "OTHER"}
# The items that each action can have, and the order in which they take the collateral.
ACTION_ITEMS = {
    "ADDITIONAL REPO": ("repo_funding",),
    "CENTRAL BANK FUNDING": ("central_bank_repo", "central_bank_deposits"),
    "TERM DEPOSITS": CUSTOMER_DEPOSITS,
    "INSTITUTIONAL LOAN": ("interbank_funding", "other_financial_corporations_deposits"),
}
Series = dict[tuple[str, int], Decimal]
RUN = range(1, MONTHS + 1)


def yes(row: Row, name: str) -> bool:
    return row[name] == "true"


# ---------------------------------------------------------------------------
# CALC-03: scenario and stress
# ---------------------------------------------------------------------------

@dataclass
class Stress:
    """The outputs of CALC-03, with the undrawn lines of CALC-07 that step 9 needs."""

    scenario: Row
    acute: int
    extra_haircut: Decimal
    maturities: Series = field(default_factory=dict)  # planned items, months 1 to 37
    balances: Series = field(default_factory=dict)  # planned items
    run_off: Series = field(default_factory=dict)
    renewal_change: Series = field(default_factory=dict)
    drawings: Series = field(default_factory=dict)
    drawings_not_possible: Series = field(default_factory=dict)
    undrawn: Series = field(default_factory=dict)
    margins: Decimal = ZERO


def apply_stress(bank: Bank, name: str) -> Stress:
    """Steps 1 to 11, written into the plan of the bank."""
    rows = {row["scenario_id"]: row for row in bank.tables["scenarios.csv"]}
    if name not in rows:
        raise ProjectionError("INVALID INPUT", f"{name} is not a scenario of the file")
    scenario = rows[name]
    stress = Stress(scenario, int(scenario["acute_months"]), number(scenario, "extra_haircut"))
    factors = {row["item"]: row for row in bank.tables["scenario_items.csv"]
               if row["scenario_id"] == name}
    for item in CUSTOMER_DEPOSITS:
        stress_deposits(bank, stress, item, factors[item])
    for item in PLANNED:
        stress_planned(bank, stress, item, number(factors[item], "renewal_rate"))
    for item in BORROWERS:
        draw_lines(bank, stress, item, number(factors[item], "extra_drawings"))
    # Step 10: the margins leave in month 1 and do not come back.
    stress.margins = number(scenario, "downgrade_notches") * number(scenario, "margin_per_notch")
    add(bank, "other_assets", 1, "cash_changes", stress.margins)
    # Step 11: months 1 to 36, not month 0.
    for (_, month), row in bank.reserve.items():
        if month:
            row["haircut"] = str(min(ONE, number(row, "haircut") + stress.extra_haircut))
    return stress


def add(bank: Bank, item: str, month: int, name: str, amount: Decimal) -> None:
    row = bank.plan[item, month]
    row[name] = str(number(row, name) + amount)


def stress_deposits(bank: Bank, stress: Stress, item: str, factors: Row) -> None:
    """Steps 2 and 3."""
    plan = []
    for month in RUN:
        row = bank.plan[item, month]
        renewal = number(row, "estimated_renewal_rate")
        if month <= stress.acute:
            renewal = min(renewal, number(factors, "renewal_rate"))
        plan.append(Plan(number(row, "new_term_deposits"), number(row, "maturities"),
                         number(row, "planned_renewal_rate"), renewal))
    opening = number(bank.items[item], "opening_term_deposits")
    leaving = (number(bank.items[item], "opening_balance") * number(factors, "run_off_rate")
               / stress.acute)
    for month, result in zip(RUN, term_deposits(opening, plan), strict=True):
        stress.renewal_change[item, month] = result.renewal_change
        stress.run_off[item, month] = leaving if month <= stress.acute else ZERO
        add(bank, item, month, "new_business", result.renewal_change)
        bank.plan[item, month]["maturities"] = str(result.maturities)
        add(bank, item, month, "early_repayments", stress.run_off[item, month])


def stress_planned(bank: Bank, stress: Stress, item: str, renewal: Decimal) -> None:
    """Steps 4 to 8, for an item with a planned balance."""
    left = planned = stressed = number(bank.items[item], "opening_balance")
    gap = ZERO
    back = int(bank.settings["repo_return_months"])
    for month in range(1, MONTHS + 2):
        after_plan = month > MONTHS
        row = bank.items[item] if after_plan else bank.plan[item, month]
        due = number(row, "maturities_after_plan" if after_plan else "maturities")
        if due > planned:
            raise ProjectionError("INVALID INPUT", f"month {month}: the plan of {item} has {due} "
                                                   f"that fall due, and a balance of {planned}")
        # Step 5: the opening stock falls due in full, the rest in the share kept.
        taken = planned - left
        kept = (stressed - left) / taken if taken else ZERO
        of_opening = min(due, left)
        due_stressed = of_opening + (due - of_opening) * kept
        stress.maturities[item, month] = due_stressed
        if after_plan:
            break
        # Step 4: the movements of the plan alone, by step 3 of CALC-02.
        target = number(row, "planned_balance")
        new = max(ZERO, target - (planned - due))
        early = max(ZERO, planned - due - target)
        early_opening = min(early, left - of_opening)
        early_stressed = early_opening + (early - early_opening) * kept
        left = max(ZERO, left - due - early)
        if month <= stress.acute:
            # Step 6.
            renewed = min(new, due) * due_stressed / due if due else ZERO
            stressed += (renewal * (renewed + max(ZERO, new - due)) - due_stressed
                         - early_stressed)
            gap = target - stressed
        else:
            # Step 7.
            share = max(ZERO, 1 - Decimal(month - stress.acute) / back) if back else ZERO
            stressed = max(left, target - gap * share)
        planned = target
        stress.balances[item, month] = stressed
        # Step 8.
        bank.plan[item, month]["planned_balance"] = str(stressed)
        bank.plan[item, month]["maturities"] = str(due_stressed)


def draw_lines(bank: Bank, stress: Stress, item: str, amount: Decimal) -> None:
    """Step 9, with steps 1 and 2 of CALC-07; DV-07 on the plan alone."""
    lines = {int(row["month"]): row for row in bank.tables["credit_line_plan.csv"]
             if row["item"] == item}
    undrawn = number(bank.items[item], "opening_undrawn_lines")
    alone = {}
    for month in RUN:
        row = lines[month]
        undrawn += (number(row, "new_lines") + number(row, "reopened_lines")
                    - number(row, "drawings") - number(row, "closed_lines"))
        if undrawn < 0 or number(row, "drawings") > number(bank.plan[item, month],
                                                           "new_business"):
            raise ProjectionError("INVALID INPUT", f"month {month}: the drawings of {item} exceed "
                                                   "its undrawn lines or its new business")
        alone[month] = undrawn
    drawn = ZERO
    for month in RUN:
        asked = amount / stress.acute if month <= stress.acute else ZERO
        extra = min(asked, min(alone[later] for later in range(month, MONTHS + 1)) - drawn)
        drawn += extra
        stress.drawings[item, month] = extra
        stress.drawings_not_possible[item, month] = asked - extra
        stress.undrawn[item, month] = alone[month] - drawn
        add(bank, item, month, "new_business", extra)


# ---------------------------------------------------------------------------
# CALC-04: issuance channels and pools
# ---------------------------------------------------------------------------

@dataclass
class Issuance:
    planned: Series = field(default_factory=dict)
    capacity: dict[tuple[str, int], Decimal] = field(default_factory=dict)  # channel, year
    placed: Series = field(default_factory=dict)
    retained: Series = field(default_factory=dict)
    # By pool and month: the assets free after the issues, and the net assets that they use.
    free: Series = field(default_factory=dict)
    used: Series = field(default_factory=dict)
    # By pool and month, the value of the issues that the bank keeps, after their haircut.
    value: Series = field(default_factory=dict)

    def retained_value(self, month: int) -> Decimal:
        """Step 10."""
        return sum((self.value[pool, month] for pool in POOLS.values()), ZERO)


def channel_capacity(terms: Row) -> Decimal:
    """Steps 1 and 2. The data contract refuses an enabled channel that lacks a limit."""
    if not yes(terms, "enabled"):
        return ZERO
    return min(number(terms, "annual_ceiling"), number(terms, "past_issuance_maximum"),
               number(terms, "issuance_windows") * number(terms, "largest_ticket"),
               number(terms, "market_size") * number(terms, "market_share"))


def issue(bank: Bank, stress: Stress) -> Issuance:
    """Steps 1 to 11. The issuance placed is written into the bank."""
    result = Issuance()
    access = {row["channel"]: row for row in bank.tables["scenario_channels.csv"]
              if row["scenario_id"] == stress.scenario["scenario_id"]}
    pools = {row["pool"]: row for row in bank.tables["collateral_pools.csv"]}
    due, early = bank.security_flows()
    for channel in DEBT:
        pool = pools.get(POOLS.get(channel, ""))
        issue_channel(bank, stress, result, channel, access[channel], pool,
                      {month: due[channel, month] + early[channel, month] for month in RUN})
    bank.issued = result.placed
    return result


def issue_channel(bank: Bank, stress: Stress, result: Issuance, channel: str, access: Row,
                  pool: Row | None, ending: dict[int, Decimal]) -> None:
    free = left = kept = ZERO
    before = per_unit = None
    if pool is not None:
        # Steps 6 and 7: the assets for each unit, under stress for an issue of the plan and
        # before the stress for a security of DS-05.
        free = number(pool, "available_amount") * (1 - number(access, "capacity_cut"))
        cover = 1 + number(pool, "overcollateralisation")
        haircut = number(pool, "haircut")
        before = cover / (1 - haircut) if haircut < 1 else ZERO
        haircut = min(ONE, haircut + stress.extra_haircut)
        per_unit = cover / (1 - haircut) if haircut < 1 else None
    available = free
    back: dict[int, Decimal] = {}  # assets that an issue of the plan releases when it ends
    for month in RUN:
        year = (month - 1) // 12 + 1
        terms = bank.channels[channel, year]
        if (month - 1) % 12 == 0:
            left = result.capacity[channel, year] = channel_capacity(terms)
        planned = result.planned[channel, month] = number(bank.plan[channel, month],
                                                          "new_business")
        # Step 4, then the limits of step 8.
        asked = (planned * number(access, "access_after_reopening")
                 if month > int(access["closure_months"]) else ZERO)
        placed = min(asked, number(terms, "largest_ticket"), left)
        retained = ZERO
        if pool is not None:
            released = ending[month] * (before or ZERO) + back.get(month, ZERO)
            free += released
            if per_unit is None or not yes(terms, "enabled"):
                placed = ZERO
            else:
                placed = min(placed, free / per_unit)
                free = max(ZERO, free - placed * per_unit)
                retained = min(number(bank.plan[channel, month], "retained_issuance"),
                               free / per_unit)
                free = max(ZERO, free - retained * per_unit)
                if terms["original_maturity_years"]:
                    end = month + int(number(terms, "original_maturity_years") * 12)
                    back[end] = back.get(end, ZERO) + placed * per_unit
            kept += retained
            value = (1 - min(ONE, number(pool, "retained_haircut") + stress.extra_haircut)
                     if yes(pool, "retained_eligible") else ZERO)
            key = pool["pool"], month
            result.free[key], result.value[key] = free, kept * value
            result.used[key] = available - free
            result.retained[channel, month] = retained
        left -= placed
        result.placed[channel, month] = placed


# ---------------------------------------------------------------------------
# CALC-05: emergency actions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Action:
    """An action that is used. The collateral is a market value, assets or a value."""

    name: str
    item: str
    requested: Decimal
    cash: Decimal
    source: str
    asset_class: str
    collateral: Decimal
    start: int
    maturity: int
    renewed: bool
    outflow_rate: Decimal

    def next_repayment(self, month: int) -> int:
        """The first repayment month after a month; a renewal has one every maturity."""
        due = self.start + self.maturity
        while self.renewed and due <= month:
            due += self.maturity
        return due

    def alive(self, month: int) -> bool:
        """Step 3."""
        return self.start <= month and (self.renewed or month < self.start + self.maturity)

    def outstanding(self, month: int) -> Decimal:
        return self.cash if self.alive(month) else ZERO

    def pledged(self, month: int) -> Decimal:
        return self.collateral if self.alive(month) else ZERO


def use_actions(bank: Bank, stress: Stress, issuance: Issuance) -> list[Action]:
    """Steps 1 to 8."""
    order = list(ACTION_ITEMS)
    rows = sorted(bank.tables["actions.csv"], key=lambda row: order.index(row["action"]))
    pool = next(row for row in bank.tables["collateral_pools.csv"] if row["pool"] == "OTHER")
    used: list[Action] = []
    for row in rows:
        if row["item"] not in ACTION_ITEMS[row["action"]]:
            raise ProjectionError("INVALID INPUT", f"{row['item']} is not an item of "
                                                   f"{row['action']}")
        if not (yes(row, "enabled") and yes(stress.scenario, "actions_enabled")):
            continue
        source, asset_class = row["collateral_source"], row["asset_class"]
        requested = number(row, "amount") * number(row, "realisation_rate")
        plain = Action(row["action"], row["item"], requested, requested, source, asset_class,
                       ZERO, int(row["start_month"]), int(row["maturity_months"]),
                       yes(row, "renewed"), number(row, "outflow_rate"))
        if not source:
            used.append(plain)
            continue
        # Step 4: the lowest free collateral of its life, less what the others have taken.
        free = min(collateral_left(bank, issuance, used, source, asset_class, month)
                   for month in RUN if plain.alive(month))
        # Step 6.
        if source == "RESERVE":
            haircut = number(bank.reserve[asset_class, plain.start], "haircut")
        elif source == "OTHER":
            haircut = min(ONE, number(pool, "haircut") + stress.extra_haircut)
        else:
            haircut = ZERO
        cash = min(requested, free * (1 - haircut))
        collateral = cash / (1 - haircut) if haircut < 1 else ZERO
        used.append(replace(plain, cash=cash, collateral=collateral))
    return used


def collateral_left(bank: Bank, issuance: Issuance, used: Sequence[Action], source: str,
                    asset_class: str, month: int) -> Decimal:
    """The collateral of a source that is free in a month after the actions given."""
    if source == "RESERVE":
        row = bank.reserve[asset_class, month]
        free = number(row, "market_value") - number(row, "pledged_market_value")
    elif source == "OTHER":
        free = issuance.free["OTHER", month]
    else:
        free = issuance.retained_value(month)
    return free - sum((action.pledged(month) for action in used
                       if (action.source, action.asset_class) == (source, asset_class)), ZERO)


def add_actions(bank: Bank, used: Sequence[Action]) -> None:
    """Step 9: the movements and the pledges of the actions, for the projection after them."""
    for month in RUN:
        for action in used:
            flow = bank.flows.get((action.item, month), Flow())
            due = action.next_repayment(month - 1) == month
            again = action.cash if due and action.renewed else ZERO
            first = action.cash if month == action.start else ZERO
            bank.flows[action.item, month] = Flow(
                flow.collected + first + again, flow.repaid + (action.cash if due else ZERO),
                flow.held + action.outstanding(month - 1))
            if action.source == "RESERVE":
                key = action.asset_class, month
                bank.pledged[key] = bank.pledged.get(key, ZERO) + action.pledged(month)
