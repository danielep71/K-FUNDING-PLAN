#!/usr/bin/env python3
"""Run the five scenarios of a bank: CALC-02 to CALC-11.

A prototype of the core engine, in LIQUIDITY ONLY mode. The contracts of
docs/methodology/CALCULATION_CONTRACTS.md rule, and tests/prototype/README.md
says what is left out. It is not the product, whose engine is in VBA.

It reads a folder with the files of the data contract, by default the synthetic
bank. It prints one block per scenario, before and after the emergency actions,
or with --scenario the months of one of them. The exit code is 0 when every
scenario is complete, whatever its limits say, and 1 otherwise.

Examples:
    python tests/prototype/engine.py
    python tests/prototype/engine.py --scenario Combinato
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from itertools import accumulate
from pathlib import Path

import outcomes
import scenario
from balances import (
    BANK,
    LOANS,
    ZERO,
    Bank,
    Month,
    ProjectionError,
    is_amount,
    number,
    project_bank,
    read_folder,
)
from ratios import FUNDING, Case, Ratios, funding_gap, ratios
from scenario import RUN, Action


@dataclass(frozen=True)
class View:
    """A scenario before or after the actions."""

    case: Case
    results: dict[int, Ratios]

    def lowest(self) -> Month:
        """CALC-06, step 4: the first of the worst months."""
        return min(self.case.months[1:], key=lambda month: month.net_reserve)


@dataclass(frozen=True)
class Run:
    before: View
    after: View
    outcomes: dict[str, outcomes.Outcome]
    largest_difference: Decimal

    @property
    def actions(self) -> Sequence[Action]:
        return self.after.case.actions


def read(files: Mapping[str, bytes]) -> Bank:
    """The input files, with the import rules that balances.py does not need."""
    bank = Bank(files)
    mode = bank.settings["cash_flow_mode"]
    if mode != "LIQUIDITY ONLY":
        raise ProjectionError("INCOMPLETE DATA" if mode == "SIMPLIFIED" else "INVALID INPUT",
                              f"the mode {mode} cannot run")
    for item, row in bank.items.items():  # DV-08
        if number(row, "guaranteed_share") + number(row, "operational_share") > 1:
            raise ProjectionError("INVALID INPUT", f"the shares of {item} exceed 1")
    for row in bank.tables["limits.csv"]:  # DV-11
        sign = 1 if row["direction"] == "MINIMUM" else -1
        if is_amount(row["warning"]) and sign * number(row, "warning") < sign * number(
                row, "limit"):
            raise ProjectionError("INVALID INPUT", f"the warning of {row['indicator']} is beyond "
                                                   "its limit")
    check_groups(bank)
    return bank


def check_groups(bank: Bank) -> None:
    """DV-14: the groups that CALC-10 reads are there, with items of their kind."""
    groups = {"customer_loans": LOANS, "customer_deposits": FUNDING}
    held = {name: [row["item"] for row in bank.tables["aggregates.csv"]
                   if row["aggregate"] == name] for name in groups}
    for name, items in held.items():
        wrong = [item for item in items if item not in groups[name]]
        if wrong:
            raise ProjectionError("INVALID INPUT", f"{wrong[0]} cannot be in {name}")
    for name, items in held.items():
        if not items:
            raise ProjectionError("INCOMPLETE DATA", f"the group {name} has no item")


def run(bank: Bank, name: str) -> Run:
    """One scenario, on a copy of the bank: no scenario leaves anything to the next."""
    bank = bank.copy()
    stress = scenario.apply_stress(bank, name)
    issuance = scenario.issue(bank, stress)
    actions = scenario.use_actions(bank, stress, issuance)
    views = []
    for used in ([], actions):
        projected = bank.copy()
        scenario.add_actions(projected, used)
        case = Case(projected, stress, issuance, used, project_bank(projected))
        views.append(View(case, {month: ratios(case, month) for month in RUN}))
    before, after = views
    largest = max(outcomes.check(view.case, view.results) for view in views)
    return Run(before, after, outcomes.outcomes(before.case, after.case, before.results,
                                                after.results), largest)


def scenarios(bank: Bank) -> list[str]:
    return [row["scenario_id"] for row in bank.tables["scenarios.csv"]]


def shown(value: Decimal | None, unit: str) -> str:
    if value is None:
        return "-"
    if unit == "RATIO":
        return f"{value:.2%}"
    return f"{value:,.1f}" if unit == "DAYS" else f"{value / 1_000_000:,.1f}"


def summary(name: str, result: Run) -> str:
    """The figures of a scenario, before and after the actions, and the outcomes."""
    lines = [f"== {name}", f"{'':<34}{'Before':>14}{'After':>14}"]

    def line(label: str, unit: str, values: Sequence[Decimal | None]) -> None:
        lines.append(f"{label:<34}" + "".join(f"{shown(value, unit):>14}" for value in values))
    views = (result.before, result.after)
    for label, unit, field in (("Lowest LCR", "RATIO", "lcr"), ("Lowest NSFR", "RATIO", "nsfr"),
                               ("Lowest survival, days", "DAYS", "survival_days")):
        line(label, unit, [min((getattr(ratio, field) for ratio in view.results.values()
                                if getattr(ratio, field) is not None), default=None)
                           for view in views])
    line("Lowest net liquidity reserve", "AMOUNT", [view.lowest().net_reserve for view in views])
    lines.append(f"{'  in month':<34}" + "".join(f"{view.lowest().number:>14}" for view in views))
    line("Largest shortfall to the target", "AMOUNT",
         [max(ratio.shortfall for ratio in view.results.values()) for view in views])
    line("Largest cash shortfall", "AMOUNT",
         [max(month.cash_shortfall for month in view.case.months) for view in views])
    issued = result.before.case.issuance
    gaps = [funding_gap(result.before.case, month) for month in RUN]
    line("Largest cumulative funding gap", "AMOUNT", [max(accumulate(gaps))])
    line("Issuance not placed", "AMOUNT",
         [sum(issued.planned.values(), ZERO) - sum(issued.placed.values(), ZERO)])
    for action in result.actions:
        lines.append(f"{action.name}: {shown(action.cash, 'AMOUNT')} of "
                     f"{shown(action.requested, 'AMOUNT')} requested")
    lines += [f"{indicator}: {found.outcome}, from month {found.first_month}"
              for indicator, found in result.outcomes.items()]
    return "\n".join(lines)


def monthly(result: Run) -> str:
    """One row per month: the reserve and the ratios, before and after the actions."""
    names = ("Cash pos.", "Reserve", "Shortfall", "LCR", "NSFR", "Days")
    lines = [" " * 5 + f"{'Before the actions':>66}{'After the actions':>66}",
             "Month" + "".join(f"{name:>11}" for name in names * 2)]
    for number_ in RUN:
        cells = ""
        for view in (result.before, result.after):
            month, ratio = view.case.months[number_], view.results[number_]
            values = ((month.cash_position, "AMOUNT"), (month.net_reserve, "AMOUNT"),
                      (ratio.shortfall, "AMOUNT"), (ratio.lcr, "RATIO"), (ratio.nsfr, "RATIO"),
                      (ratio.survival_days, "DAYS"))
            cells += "".join(f"{shown(value, unit):>11}" for value, unit in values)
        lines.append(f"{number_:>5}{cells}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--folder", type=Path, default=BANK,
                        help="the files of the data contract (default: the synthetic bank)")
    parser.add_argument("--scenario", metavar="NAME", help="print the months of one scenario")
    args = parser.parse_args(argv)
    try:
        bank = read(read_folder(args.folder))
    except ProjectionError as error:
        print(error)
        return 1
    print("Amounts in millions of the reporting currency\n")
    failed = 0
    for name in [args.scenario] if args.scenario else scenarios(bank):
        try:
            result = run(bank, name)
            print(monthly(result) if args.scenario else summary(name, result) + "\n")
        except ProjectionError as error:
            print(f"== {name}\n{error}\n")
            failed = 1
    if not failed:
        print("checks_status: COMPLETE")
    return failed


if __name__ == "__main__":
    sys.exit(main())
