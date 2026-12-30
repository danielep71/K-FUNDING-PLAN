#!/usr/bin/env python3
"""Project the monthly balances and the liquidity of a bank, as CALC-02 says.

A prototype of docs/methodology/CALCULATION_CONTRACTS.md, CALC-02, in LIQUIDITY
ONLY mode. The contract rules: a comment names the step that each part applies,
and tests/prototype/README.md lists the steps and what is left out. It is not
the product, whose engine is in VBA. Run alone it projects the plan of the bank,
with no scenario, no limit on the issuance and no action: engine.py adds them.

It reads a folder with the files of the data contract, by default the synthetic
bank, and, with --stress, a file of movements to add to the plan. It prints one
row per month and the lowest net liquidity reserve. The exit code is 0 when the
projection is complete, and 1 otherwise.

Examples:
    python tests/prototype/balances.py
    python tests/prototype/balances.py --stress tests/prototype/stress.csv
"""

from __future__ import annotations

import argparse
import copy
import csv
import datetime
import io
import sys
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import check_data_contract  # noqa: E402

BANK = ROOT / "tests/datasets/synthetic-bank"
MONTHS = 36
ZERO = Decimal(0)
Row = Mapping[str, str]
Amounts = dict[str, Decimal]

LOANS = ("household_loans", "corporate_loans", "other_financial_corporations_loans",
         "government_loans", "credit_institution_loans", "central_bank_loans",
         "reverse_repo_loans")
RESERVE = "reserve_securities"
SECURITIES = (RESERVE, "other_securities")
ASSETS = ("cash", *LOANS, *SECURITIES, "derivative_assets", "equity_instruments", "other_assets")
DEBT = ("additional_tier_1", "tier_2", "other_subordinated_debt", "senior_non_preferred",
        "senior_holdco", "senior_preferred", "covered_bonds", "asset_backed_securities",
        "other_secured_debt")
# The fields of DS-04 that a stress can change.
STRESSED = ("planned_balance", "new_business", "maturities", "early_repayments", "cash_changes")

STRESS_COLUMNS = ("item", "month", "field", "change")


class ProjectionError(Exception):
    """A status other than COMPLETE, with the reason, the month and the item."""

    def __init__(self, status: str, reason: str) -> None:
        super().__init__(f"{status}: {reason}")
        self.status = status


@dataclass
class Movements:
    """The movements of an item in a month, before the net impairment."""

    new_business: Decimal = ZERO
    maturities: Decimal = ZERO
    early_repayments: Decimal = ZERO
    cash_changes: Decimal = ZERO
    # Non-cash changes with the sign of the balance: the effect on equity is the same for an
    # asset and the opposite for a liability. A transfer between two items has none.
    non_cash_result: Decimal = ZERO
    non_cash_equity: Decimal = ZERO
    transfers: Decimal = ZERO

    @property
    def non_cash(self) -> Decimal:
        return self.non_cash_result + self.non_cash_equity + self.transfers

    @property
    def cash(self) -> Decimal:
        """The movements that move cash, with the sign of the balance."""
        return self.new_business - self.maturities - self.early_repayments + self.cash_changes


@dataclass(frozen=True)
class Flow:
    """What the emergency actions do to an item in a month (step 14)."""

    collected: Decimal = ZERO
    repaid: Decimal = ZERO
    # The part of the opening balance that the actions brought.
    held: Decimal = ZERO


@dataclass
class ReserveClass:
    """A class of reserve securities at the end of a month, at market value."""

    free: Decimal
    pledged: Decimal
    weight: Decimal

    @property
    def market_value(self) -> Decimal:
        return self.free + self.pledged


@dataclass
class Month:
    """The state at the end of a month, and the flows that led to it."""

    number: int
    balances: Amounts
    gross: Amounts
    allowance: Amounts
    classes: dict[str, ReserveClass]
    class_balances: Amounts
    cash_position: Decimal
    cash_outside: Decimal
    movements: dict[str, Movements] = field(default_factory=dict)
    impairment: Amounts = field(default_factory=dict)
    net_cash_flow: Decimal = ZERO
    reserve_changes: Amounts = field(default_factory=dict)
    # Zero in every month: the mode is LIQUIDITY ONLY and there is no result yet (step 13).
    result_outside_cash: Decimal = ZERO

    @property
    def cash_shortfall(self) -> Decimal:
        return max(ZERO, -self.cash_position)

    @property
    def capacity(self) -> Decimal:
        """Step 17: the free market value that can become cash in time."""
        return sum((item.free * item.weight for item in self.classes.values()), ZERO)

    @property
    def net_reserve(self) -> Decimal:
        """Step 18."""
        return self.cash_position - self.cash_outside + self.capacity

    @property
    def total_assets(self) -> Decimal:
        return sum((self.balances[item] for item in ASSETS), ZERO)

    @property
    def total_funding(self) -> Decimal:
        """Total liabilities and equity."""
        return sum((value for item, value in self.balances.items() if item not in ASSETS), ZERO)

    @property
    def balance_difference(self) -> Decimal:
        """Step 15."""
        return (self.total_assets + self.result_outside_cash - self.total_funding
                - self.cash_shortfall)


def number(row: Row, name: str) -> Decimal:
    """An amount; an empty cell is a movement that the item does not have, zero by rule."""
    return Decimal(row[name]) if row.get(name) else ZERO


def is_amount(text: str) -> bool:
    try:
        return Decimal(text).is_finite()
    except InvalidOperation:
        return False


class Bank:
    """The input files, read once and indexed by their keys."""

    def __init__(self, files: Mapping[str, bytes]) -> None:
        datasets, problems = check_data_contract.load(ROOT)
        if problems:
            raise ProjectionError("INVALID INPUT", problems[0])
        findings = check_data_contract.validate_set(files, datasets)
        if findings:
            # When something is wrong and something else is missing, wrong comes first (DV-02).
            order = sorted(findings, key=lambda found: check_data_contract.outcome(
                found[1].code) != "INVALID INPUT")
            name, finding = order[0]
            raise ProjectionError(check_data_contract.outcome(finding.code), f"{name}: {finding}")
        # A file can leave out an optional column: its cells are then empty.
        empty = {dataset.source: {field.name: "" for field in dataset.fields}
                 for dataset in datasets}
        tables = {name: [empty[name] | row
                         for row in csv.DictReader(io.StringIO(data.decode("utf-8")))]
                  for name, data in files.items()}
        self.tables = tables
        # What engine.py adds: the issuance placed, the effects of the actions by item and
        # month, and the market value that they pledge by class and month.
        self.issued: dict[tuple[str, int], Decimal] | None = None
        self.flows: dict[tuple[str, int], Flow] = {}
        self.pledged: dict[tuple[str, int], Decimal] = {}
        self.settings: Row = tables["plan_settings.csv"][0]
        self.items = {row["item"]: row for row in tables["balance_items.csv"]}
        self.plan = {(row["item"], int(row["month"])): dict(row)
                     for row in tables["item_plan.csv"]}
        self.classes = {row["asset_class"]: row for row in tables["reserve_classes.csv"]}
        self.reserve = {(row["asset_class"], int(row["month"])): dict(row)
                        for row in tables["reserve_plan.csv"]}
        self.outside = {int(row["month"]): number(row, "cash_outside_reserve")
                        for row in tables["month_plan.csv"]}
        self.channels = {(row["channel"], int(row["plan_year"])): row
                         for row in tables["channels.csv"]}
        self.transfers = tables["transfers.csv"]
        self.securities = tables["debt_securities.csv"]
        self.tolerance = number(self.settings, "monthly_tolerance")
        self.check_dates()
        self.check_securities()
        self.check_term_deposits()

    def copy(self) -> Bank:
        """The same bank, whose plan can change without a change of this one."""
        twin = copy.copy(self)
        twin.plan = {key: dict(row) for key, row in self.plan.items()}
        twin.reserve = {key: dict(row) for key, row in self.reserve.items()}
        twin.flows, twin.pledged = dict(self.flows), dict(self.pledged)
        return twin

    def check_dates(self) -> None:
        """DV-03: the plan starts at the end of a month."""
        date = datetime.date.fromisoformat(self.settings["reference_date"])
        if (date + datetime.timedelta(days=1)).day != 1:
            raise ProjectionError("INVALID INPUT", f"the reference date {date} is not the last "
                                                   "day of a month")

    def check_securities(self) -> None:
        """DV-06: the securities add up to their item, and end once and inside their life."""
        start = self.settings["reference_date"]
        held: dict[str, list[Decimal]] = {item: [] for item in DEBT}
        for row in self.securities:
            held[row["item"]].append(number(row, "carrying_amount"))
            name, due, early = (row["security_id"], row["maturity_date"],
                                row["early_repayment_month"])
            if row["issue_date"] > start or (due and due <= start):
                raise ProjectionError("INVALID INPUT", f"{name} of {row['item']} is not "
                                                       f"outstanding on {start}")
            if due and early and int(early) >= self.months_after_start(due):
                raise ProjectionError("INVALID INPUT", f"{name} of {row['item']} has an early "
                                      f"repayment in month {early}, not before its maturity on "
                                      f"{due}")
        for item, amounts in held.items():
            difference = sum(amounts, ZERO) - number(self.items[item], "opening_balance")
            if abs(difference) > (len(amounts) + 1) * number(self.settings, "amount_step") / 2:
                raise ProjectionError("INVALID INPUT", f"the securities of {item} differ from "
                                                       f"its opening balance by {difference}")

    def check_term_deposits(self) -> None:
        """DV-12 and DV-13: no renewal above the new ones, no maturity above what there is."""
        for item, row in self.items.items():
            if not row["opening_term_deposits"]:
                continue
            held = number(row, "opening_term_deposits")
            for month in range(1, MONTHS + 1):
                plan = self.plan[item, month]
                new, due = number(plan, "new_term_deposits"), number(plan, "maturities")
                if due * number(plan, "planned_renewal_rate") > new:
                    raise ProjectionError("INVALID INPUT", f"month {month}: {item} renews more "
                                                           "than its new term deposits")
                if due > held:
                    raise ProjectionError("INVALID INPUT", f"month {month}: {due} of {item} fall "
                                                           f"due, and the term deposits are {held}")
                held += new - due

    def stress(self, movements: Sequence[Row]) -> None:
        """Add the movements of a stress to the plan of the items."""
        for row in movements:
            if not all(row.get(name) for name in STRESS_COLUMNS) or not is_amount(row["change"]):
                raise ProjectionError("INVALID INPUT", "stress: each row needs "
                                      f"{', '.join(STRESS_COLUMNS)}, and change is a number")
            if not row["month"].isdecimal():
                raise ProjectionError("INVALID INPUT", f"stress: {row['month']} is not a month")
            item, name = row["item"], row["field"]
            planned = self.plan.get((item, int(row["month"])))
            if name not in STRESSED or planned is None or not planned[name]:
                raise ProjectionError("INVALID INPUT", f"stress: {item} has no {name} in month "
                                                       f"{row['month']}")
            changed = number(planned, name) + number(row, "change")
            if changed < 0 and name != "cash_changes":
                raise ProjectionError("INVALID INPUT", f"stress: {name} of {item} is negative in "
                                                       f"month {row['month']}")
            planned[name] = str(changed)

    def months_after_start(self, date: str) -> int:
        """The month of the plan that a date falls in."""
        (year, month), (first_year, first_month) = (
            (int(text[:4]), int(text[5:7])) for text in (date, self.settings["reference_date"]))
        return (year - first_year) * 12 + month - first_month

    def placed(self, channel: str, month: int) -> Decimal:
        """The issuance of the plan, all placed; a disabled channel issues nothing (step 4)."""
        if self.issued is not None:
            return self.issued[channel, month]
        if self.channels[channel, (month - 1) // 12 + 1]["enabled"] == "false":
            return ZERO
        return number(self.plan[channel, month], "new_business")

    def security_flows(self) -> tuple[dict[tuple[str, int], Decimal],
                                      dict[tuple[str, int], Decimal]]:
        """The maturities and the early repayments of the securities of DS-05."""
        due: dict[tuple[str, int], Decimal] = defaultdict(Decimal)
        early: dict[tuple[str, int], Decimal] = defaultdict(Decimal)
        for row in self.securities:
            if row["early_repayment_month"]:
                early[row["item"], int(row["early_repayment_month"])] += number(
                    row, "carrying_amount")
            elif row["maturity_date"]:
                due[row["item"], self.months_after_start(row["maturity_date"])] += number(
                    row, "carrying_amount")
        return due, early

    def debt_flows(self) -> tuple[dict[tuple[str, int], Decimal], dict[tuple[str, int], Decimal]]:
        """Those of the securities, and the maturities of the issues of the plan."""
        due, early = self.security_flows()
        for channel in DEBT:
            for month in range(1, MONTHS + 1):
                years = self.channels[channel, (month - 1) // 12 + 1]["original_maturity_years"]
                if years and self.placed(channel, month):
                    due[channel, month + int(Decimal(years) * 12)] += self.placed(channel, month)
        return due, early


def opening(bank: Bank) -> Month:
    """Step 1: the balances at month 0, which must balance within the opening tolerance."""
    gross = {item: number(bank.items[item], "opening_gross_carrying_amount") for item in LOANS}
    allowance = {item: number(bank.items[item], "opening_loss_allowance") for item in LOANS}
    classes = {name: number(row, "opening_carrying_amount") for name, row in bank.classes.items()}
    balances = {item: number(row, "opening_balance") for item, row in bank.items.items()
                if item not in LOANS}
    figures = [*gross.values(), *allowance.values(), *classes.values(), *balances.values()]
    balances |= {item: gross[item] - allowance[item] for item in LOANS}
    balances[RESERVE] = sum(classes.values(), ZERO)
    for item, balance in balances.items():
        if balance < 0 and item != "equity":
            raise ProjectionError("INVALID INPUT", f"opening balance of {item} is negative")
    month = Month(0, balances, gross, allowance, reserve_classes(bank, 0), classes,
                  balances["cash"], bank.outside[0])
    allowed = sum(1 for figure in figures if figure) * number(bank.settings, "amount_step") / 2
    if abs(month.balance_difference) > allowed:
        raise ProjectionError("INVALID INPUT", "the opening balance sheet differs by "
                              f"{month.balance_difference}, more than {allowed}")
    if bank.tolerance < month.total_assets * Decimal("1e-12"):
        raise ProjectionError("INVALID INPUT", "the monthly tolerance is below its minimum")
    return month


def reserve_classes(bank: Bank, month: int) -> dict[str, ReserveClass]:
    """Step 17: market value, pledged part and liquidity weight of each class."""
    held = {}
    horizon = int(bank.settings["reserve_horizon_days"])
    for name, row in bank.classes.items():
        plan = bank.reserve[name, month]
        in_time = plan["eligible"] == "true" and int(row["days_to_cash"]) <= horizon
        pledged = number(plan, "pledged_market_value") + bank.pledged.get((name, month), ZERO)
        held[name] = ReserveClass(number(plan, "market_value") - pledged, pledged,
                                  1 - number(plan, "haircut") if in_time else ZERO)
    return held


def item_movements(bank: Bank, before: Month, number_: int) -> dict[str, Movements]:
    """Steps 3, 4 and 7: the movements of every item but cash, equity and the reserve."""
    held = {}
    due, early = bank.debt_flows()
    for item, balance in before.balances.items():
        if item in ("cash", "equity", RESERVE):
            continue
        row = bank.plan[item, number_]
        moved = Movements(number(row, "new_business"), number(row, "maturities"),
                          number(row, "early_repayments"), number(row, "cash_changes"),
                          number(row, "non_cash_result"), number(row, "non_cash_equity"))
        if row["planned_balance"]:
            # Step 3: what matures leaves, and the plan sets what comes back. The balance is the
            # one before the actions in both runs (step 14).
            left = balance - bank.flows.get((item, number_), Flow()).held - moved.maturities
            moved.new_business = max(ZERO, number(row, "planned_balance") - left)
            moved.early_repayments = max(ZERO, left - number(row, "planned_balance"))
        if item in DEBT:
            moved.new_business = bank.placed(item, number_)
            moved.maturities, moved.early_repayments = due[item, number_], early[item, number_]
        # Step 14: the cash of an action is new business, and its repayment a maturity.
        flow = bank.flows.get((item, number_), Flow())
        moved.new_business += flow.collected
        moved.maturities += flow.repaid
        held[item] = moved
    for row in bank.transfers:
        if int(row["month"]) == number_:
            add_transfer(held, row)
    return held


def add_transfer(held: dict[str, Movements], row: Row) -> None:
    """Steps 4 and 7: a transfer between two items, which moves no net cash."""
    source, target, amount = row["from_item"], row["to_item"], number(row, "amount")
    if (source == target or (source in ASSETS) != (target in ASSETS)
            or (source in DEBT) != (target in DEBT)):
        raise ProjectionError("INVALID INPUT", f"transfer {row['transfer_id']} does not join two "
                                               "items of one kind")
    if source in DEBT:
        held[source].maturities += amount
        held[target].new_business += amount
    else:
        held[source].transfers -= amount
        held[target].transfers += amount


def reserve_movements(bank: Bank, month: int) -> dict[str, Movements]:
    """The movements of each class of reserve securities, at carrying amount."""
    return {name: Movements(number(row, "purchases"), number(row, "redemptions"),
                            number(row, "sales"),
                            non_cash_result=number(row, "carrying_amount_result"),
                            non_cash_equity=number(row, "carrying_amount_equity"),
                            transfers=number(row, "transfers_carrying_amount"))
            for name in bank.classes for row in [bank.reserve[name, month]]}


def total(parts: Sequence[Movements]) -> Movements:
    """The movements of an item that is held by class."""
    whole = Movements()
    for part in parts:
        for name in vars(whole):
            setattr(whole, name, getattr(whole, name) + getattr(part, name))
    return whole


def can_mature(item: str, moved: Movements, limit: Decimal, month: int) -> None:
    """The check of step 2 on what falls due in a month."""
    if moved.maturities > limit:
        raise ProjectionError("INVALID INPUT", f"month {month}: maturities of {item} are "
                              f"{moved.maturities}, and only {limit} can mature")


def closing(item: str, balance: Decimal, moved: Movements, month: int) -> Decimal:
    """Step 2: the closing balance, which cannot be negative."""
    after = balance + moved.cash + moved.non_cash
    if after < 0:
        raise ProjectionError("INVALID INPUT", f"month {month}: the closing balance of {item} is "
                                               f"{after}")
    return after


def next_month(bank: Bank, before: Month) -> Month:
    """Steps 2 to 13, and 17 to 19, for one month."""
    number_ = before.number + 1
    movements = item_movements(bank, before, number_)
    classes = reserve_movements(bank, number_)
    movements[RESERVE] = total(list(classes.values()))
    # What comes into the reserve leaves the other securities.
    movements["other_securities"].transfers -= movements[RESERVE].transfers
    class_balances: Amounts = {}
    for name, moved in classes.items():
        opened = before.class_balances[name]
        can_mature(f"{RESERVE} {name}", moved, opened + moved.non_cash, number_)
        class_balances[name] = closing(f"{RESERVE} {name}", opened, moved, number_)
    balances: Amounts = {}
    impairment: Amounts = {}
    gross, allowance = dict(before.gross), dict(before.allowance)
    for item, moved in movements.items():
        opened = before.balances[item]
        if item in LOANS:
            can_mature(item, moved, before.gross[item], number_)
            impairment[item] = loan_step(bank, item, opened, moved, gross, allowance, number_)
            balances[item] = closing(item, opened - impairment[item], moved, number_)
        elif item == RESERVE:
            balances[item] = sum(class_balances.values(), ZERO)
        else:
            gain = moved.non_cash if item in SECURITIES else ZERO
            can_mature(item, moved, opened + gain, number_)
            balances[item] = closing(item, opened, moved, number_)
    movements["equity"] = equity_movements(bank, movements, impairment, number_)
    balances["equity"] = (before.balances["equity"] + movements["equity"].cash
                          + movements["equity"].non_cash)
    # Step 8: the net cash flow is the sum of the cash effects of the items. In LIQUIDITY ONLY
    # mode the economic cash flow adds nothing (step 12).
    net_cash_flow = sum((-moved.cash if item in ASSETS else moved.cash
                         for item, moved in movements.items()), ZERO)
    # Steps 9 and 10: cash comes from the flows, and a negative position is a shortfall.
    cash_position = before.cash_position + net_cash_flow
    balances["cash"] = max(ZERO, cash_position)
    month = Month(number_, balances, gross, allowance, reserve_classes(bank, number_),
                  class_balances, cash_position, bank.outside[number_], movements, impairment,
                  net_cash_flow)
    month.reserve_changes = reserve_changes(bank, before, month)
    return month


def loan_step(bank: Bank, item: str, opened: Decimal, moved: Movements, gross: Amounts,
              allowance: Amounts, month: int) -> Decimal:
    """Steps 5 and 6: the net impairment, the loss allowance and the gross amount of a loan."""
    row = bank.items[item]
    charges = opened * number(row, "annual_charge_rate") / 12
    reversals = opened * number(row, "annual_reversal_rate") / 12
    write_offs = number(bank.plan[item, month], "write_offs")
    allowance[item] += charges - reversals - write_offs
    gross[item] += moved.cash - write_offs
    if not 0 <= allowance[item] <= gross[item]:
        raise ProjectionError("INVALID INPUT", f"month {month}: the loss allowance of {item} is "
                              f"{allowance[item]}, with a gross carrying amount of {gross[item]}")
    return charges - reversals


def equity_movements(bank: Bank, movements: Mapping[str, Movements], impairment: Amounts,
                     month: int) -> Movements:
    """Step 13 without a result: capital, distributions and the parts that are known."""
    row = bank.plan["equity", month]
    equity = Movements(new_business=number(row, "new_business"),
                       cash_changes=number(row, "cash_changes"),
                       non_cash_result=-sum(impairment.values(), ZERO))
    for item, moved in movements.items():
        sign = 1 if item in ASSETS else -1
        equity.non_cash_result += sign * moved.non_cash_result
        equity.non_cash_equity += sign * moved.non_cash_equity
    return equity


def reserve_changes(bank: Bank, before: Month, month: Month) -> Amounts:
    """Step 19: the six lines that explain the change of the net liquidity reserve."""
    lines: Amounts = {"net_cash_flow": month.net_cash_flow, "securities": ZERO,
                      "market_value": ZERO, "pledges": ZERO, "weight": ZERO,
                      "cash_outside": before.cash_outside - month.cash_outside}
    for name, now in month.classes.items():
        row, then = bank.reserve[name, month.number], before.classes[name]
        traded = (number(row, "purchases") + number(row, "transfers_market_value")
                  - number(row, "redemptions") - number(row, "sales"))
        lines["securities"] += now.weight * traded
        lines["market_value"] += now.weight * (now.market_value - then.market_value - traded)
        lines["pledges"] -= now.weight * (now.pledged - then.pledged)
        lines["weight"] += then.free * (now.weight - then.weight)
    return lines


def check(first: Month, before: Month, month: Month, tolerance: Decimal) -> None:
    """Step 20: the balance sheet against the opening one, and the bridge of the reserve."""
    difference = month.balance_difference - first.balance_difference
    if abs(difference) > tolerance:
        raise ProjectionError("NOT BALANCED", f"month {month.number}: the balance sheet differs "
                                              f"from the opening by {difference}")
    difference = (month.net_reserve - before.net_reserve
                  - sum(month.reserve_changes.values(), ZERO))
    if abs(difference) > tolerance:
        raise ProjectionError("NOT RECONCILED", f"month {month.number}: the change of the reserve "
                                                f"is not explained by {difference}")


def project(files: Mapping[str, bytes], stress: Sequence[Row] = ()) -> list[Month]:
    """The opening month and the 36 that follow, each one checked."""
    bank = Bank(files)
    mode = bank.settings["cash_flow_mode"]
    if mode != "LIQUIDITY ONLY":
        # SIMPLIFIED needs the result, which this prototype does not have.
        raise ProjectionError("INCOMPLETE DATA" if mode == "SIMPLIFIED" else "INVALID INPUT",
                              f"the mode {mode} cannot run")
    bank.stress(stress)
    return project_bank(bank)


def project_bank(bank: Bank) -> list[Month]:
    """The projection of a bank already read, with what engine.py has added to it."""
    months = [opening(bank)]
    for _ in range(MONTHS):
        months.append(next_month(bank, months[-1]))
        check(months[0], months[-2], months[-1], bank.tolerance)
    return months


def read_folder(folder: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in sorted(folder.glob("*.csv"))}


def table(months: Sequence[Month]) -> str:
    """One row per month, in millions, then the lowest reserve and the largest need."""
    def amount(value: Decimal) -> str:
        return f"{value / 1_000_000:>11,.1f}"
    names = ("Loans", "Securities", "Other", "Cash", "Funding", "Equity", "Cash pos.", "Capacity",
             "Reserve", "Uncovered")
    lines = ["Amounts in millions of the reporting currency", "",
             "Month" + "".join(f"{name:>11}" for name in names)]
    for month in months:
        held = month.balances
        loans = sum((held[item] for item in LOANS), ZERO)
        securities = sum((held[item] for item in SECURITIES), ZERO)
        values = (loans, securities, month.total_assets - loans - securities - held["cash"],
                  held["cash"], month.total_funding - held["equity"], held["equity"],
                  month.cash_position, month.capacity, month.net_reserve, month.cash_shortfall)
        lines.append(f"{month.number:>5}" + "".join(map(amount, values)))
    lowest = min(months, key=lambda month: month.net_reserve)
    worst = max(months, key=lambda month: month.cash_shortfall)
    lines += ["", f"Lowest net liquidity reserve:{amount(lowest.net_reserve)} in month "
                  f"{lowest.number}"]
    if worst.cash_shortfall:
        lines.append(f"Largest uncovered need:      {amount(worst.cash_shortfall)} in month "
                     f"{worst.number}")
    return "\n".join([*lines, "balance_projection_status: COMPLETE",
                      "result_status: NOT AVAILABLE"])


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--folder", type=Path, default=BANK,
                        help="the files of the data contract (default: the synthetic bank)")
    parser.add_argument("--stress", type=Path, metavar="FILE",
                        help="movements to add to the plan: item, month, field, change")
    args = parser.parse_args(argv)
    stress: list[dict[str, str]] = []
    if args.stress is not None:
        stress = list(csv.DictReader(io.StringIO(args.stress.read_text(encoding="utf-8"))))
    try:
        print(table(project(read_folder(args.folder), stress)))
    except ProjectionError as error:
        print(f"balance_projection_status: {error.status}\n{error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
