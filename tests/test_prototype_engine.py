"""Tests for tests/prototype/engine.py: the five scenarios, CALC-03 to CALC-11.

The relations need no expected figure. Each one is a function that says whether it
holds, and runs twice: on the prototype, where it must hold, and on a corrupted
prototype, where it must not. The other cases use the examples of the contracts and
figures calculated by hand.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import random
import sys
import unittest
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tests/prototype")]

import engine  # noqa: E402
import outcomes  # noqa: E402
import ratios  # noqa: E402
import scenario  # noqa: E402
from balances import (  # noqa: E402
    MONTHS,
    ZERO,
    Bank,
    Flow,
    ProjectionError,
    Row,
    number,
)
from engine import Run  # noqa: E402
from scenario import RUN, Action, Issuance, Stress  # noqa: E402
from test_prototype import FILES, MILLION, change  # noqa: E402

Files = dict[str, bytes]
BANK = engine.read(FILES)
STRESS = "Combinato"
ALL = ("Base", "Idiosincratico", "Sistemico", "Combinato", "Personalizzato")
SECURED = ("ADDITIONAL REPO", "CENTRAL BANK FUNDING")


def run(name: str, files: Files | None = None) -> Run:
    return engine.run(BANK if files is None or files is FILES else engine.read(files), name)


def same(one: Run, two: Run) -> bool:
    """Every month and every ratio of two runs, before and after the actions."""
    return all((mine.case.months, mine.results) == (other.case.months, other.results)
               for mine, other in ((one.before, two.before), (one.after, two.after)))


def near(one: Decimal, two: Decimal) -> bool:
    """Equal but for the last digits, which the order of the sums can change."""
    return abs(one - two) < Decimal("0.000001")


def neutral() -> Files:
    """A stress with no shock and no action, and an acute phase of three months."""
    name = "Idiosincratico"
    files = change("scenarios.csv", {"scenario_id": name}, extra_haircut=0, downgrade_notches=0,
                   margin_per_notch=0, extra_daily_absorption=0, actions_enabled="false")
    for row in scenario_rows("scenario_items.csv", name):
        zero = {field: value for field, value in (("run_off_rate", 0), ("renewal_rate", 1),
                                                  ("extra_drawings", 0)) if row[field]}
        files = change("scenario_items.csv", {"scenario_id": name, "item": row["item"]}, files,
                       **zero)
    return change("scenario_channels.csv", {"scenario_id": name}, files, closure_months=0,
                  access_after_reopening=1, capacity_cut=0)


def scenario_rows(name: str, scenario_id: str) -> list[Row]:
    return [row for row in BANK.tables[name] if row["scenario_id"] == scenario_id]


def action(name: str, files: Files | None = None, **values: object) -> Files:
    return change("actions.csv", {"action": name}, files, **values)


def cash(result: Run, *names: str) -> Decimal:
    return sum((found.cash for found in result.actions if found.name in names), ZERO)


# ---------------------------------------------------------------------------
# The relations: each one says whether it holds
# ---------------------------------------------------------------------------

def no_shock_is_base() -> bool:
    files = neutral()
    return same(run("Idiosincratico", files), run("Base", files))


def a_zero_action_has_no_effect() -> bool:
    return all(same(run(STRESS, action(name, amount=0)),
                    run(STRESS, action(name, enabled="false")))
               for name in (*SECURED, "TERM DEPOSITS"))


def no_collateral_no_secured_funding() -> bool:
    files = change("collateral_pools.csv", {"pool": "OTHER"}, available_amount=0)
    for month in range(MONTHS + 1):
        where = {"asset_class": "LEVEL 2A", "month": month}
        value = BANK.reserve["LEVEL 2A", month]["market_value"]
        files = change("reserve_plan.csv", where, files, pledged_market_value=value)
    result = run(STRESS, files)
    return cash(result, *SECURED) == 0 and cash(result, "TERM DEPOSITS") > 0


def a_higher_haircut_brings_no_more_funding() -> bool:
    found = [cash(run(STRESS, change("scenarios.csv", {"scenario_id": STRESS},
                                     extra_haircut=haircut)), *SECURED)
             for haircut in ("0", "0.05", "0.2", "0.5", "1")]
    return found == sorted(found, reverse=True) and found[-1] == 0


def higher_outflows_do_not_raise_the_reserve() -> bool:
    before = run(STRESS)
    worse = run(STRESS, change("scenario_items.csv", {
        "scenario_id": STRESS, "item": "household_deposits"}, run_off_rate="0.15"))
    pairs = zip(before.before.case.months, worse.before.case.months, strict=True)
    return all(high.net_reserve <= low.net_reserve for low, high in pairs)


def a_closed_market_places_nothing() -> bool:
    result = run(STRESS, change("scenario_channels.csv", {
        "scenario_id": STRESS, "channel": "covered_bonds"}, closure_months=MONTHS))
    issued = result.before.case.issuance
    return (sum(issued.planned["covered_bonds", month] for month in RUN) > 0
            and all(issued.placed["covered_bonds", month] == 0 for month in RUN))


def without_renewal_the_stock_is_repaid() -> bool:
    files = change("scenarios.csv", {"scenario_id": STRESS}, acute_months=MONTHS)
    files = change("scenario_items.csv", {"scenario_id": STRESS, "item": "interbank_funding"},
                   files, renewal_rate=0)
    months = run(STRESS, files).before.case.months
    left = months[0].balances["interbank_funding"]
    for month in months[1:]:
        due = min(left, number(BANK.plan["interbank_funding", month.number], "maturities"))
        moved = month.movements["interbank_funding"]
        if moved.maturities != due or moved.new_business != 0:
            return False
        left -= due + moved.early_repayments
    return left == 0


def an_action_that_matures_is_repaid_and_released() -> bool:
    files = action("CENTRAL BANK FUNDING", action("TERM DEPOSITS", enabled="false"),
                   enabled="false")
    result = run(STRESS, files)
    used = result.actions[0]
    end = used.start + used.maturity
    added = [after.cash_position - before.cash_position for before, after in zip(
        result.before.case.months, result.after.case.months, strict=True)]
    left = [scenario.collateral_left(result.after.case.bank, result.after.case.issuance,
                                     result.actions, "OTHER", "", month)
            for month in (end - 1, end)]
    free = [result.after.case.issuance.free["OTHER", month] for month in (end - 1, end)]
    return (used.cash > 0 and near(added[end - 1], used.cash) and near(added[end], ZERO)
            and near(left[0], free[0] - used.collateral) and near(left[1], free[1]))


def an_issue_retained_in_full_brings_no_cash() -> bool:
    kept = placed = FILES
    for month in RUN:
        where = {"item": "covered_bonds", "month": month}
        plan = number(BANK.plan["covered_bonds", month], "new_business")
        kept = change("item_plan.csv", where, kept, new_business=0, retained_issuance=plan)
        placed = change("item_plan.csv", where, placed, new_business=0, retained_issuance=0)
    # The actions stay out: only the issue changes between the two runs.
    one, two = (run("Base", files) for files in (kept, placed))
    return all(mine.cash_position == other.cash_position
               for mine, other in zip(one.before.case.months, two.before.case.months,
                                      strict=True)) and all(
        one.before.results[month].residual_collateral
        >= two.before.results[month].residual_collateral for month in RUN) and (
        one.before.results[MONTHS].residual_collateral
        > two.before.results[MONTHS].residual_collateral)


def a_second_base_equals_the_first() -> bool:
    bank = engine.read(FILES)
    first = engine.run(bank, "Base")
    engine.run(bank, STRESS)
    return same(first, engine.run(bank, "Base"))


# ---------------------------------------------------------------------------
# The corruptions: a wrong step of the prototype for each relation
# ---------------------------------------------------------------------------

def patched(name: str, wrong: Callable[..., Any], module: Any = scenario) -> Any:
    """Replace a function of a module with a wrong one, which receives the right one first."""
    right = getattr(module, name)
    return mock.patch.object(module, name, lambda *args, **more: wrong(right, *args, **more))


def renews_less(right: Any, bank: Bank, stress: Stress, item: str, renewal: Decimal) -> None:
    right(bank, stress, item, renewal - (stress.acute > 1) * Decimal("0.01"))


def pledges_for_nothing(right: Any, *args: Any) -> list[Action]:
    return [dataclasses.replace(used, cash=used.cash + 1) for used in right(*args)]


def finds_collateral(right: Any, *args: Any) -> Decimal:
    return max(Decimal(right(*args)), MILLION)


def lends_more_for_less(right: Any, bank: Bank, stress: Stress, issued: Issuance) -> list[Action]:
    return [dataclasses.replace(used, cash=used.cash + stress.extra_haircut * used.requested)
            for used in right(bank, stress, issued)]


def run_off_comes_back(right: Any, bank: Bank, stress: Stress, item: str, factors: Row) -> None:
    right(bank, stress, item, {**factors, "run_off_rate": str(
        Decimal("0.2") - number(factors, "run_off_rate"))})


def forgets_the_closure(right: Any, bank: Bank, stress: Stress, result: Issuance, channel: str,
                        access: Row, *rest: Any) -> None:
    right(bank, stress, result, channel, {**access, "closure_months": "0"}, *rest)


def renews_a_little(right: Any, bank: Bank, stress: Stress, item: str, renewal: Decimal) -> None:
    right(bank, stress, item, max(renewal, Decimal("0.1")))


def never_repays(right: Any, bank: Bank, used: list[Action]) -> None:
    right(bank, used)
    bank.flows = {key: Flow(flow.collected, ZERO, flow.held) for key, flow in bank.flows.items()}


def sells_to_itself(right: Any, bank: Bank, stress: Stress) -> Issuance:
    result: Issuance = right(bank, stress)
    for key, amount in result.retained.items():
        result.placed[key] += amount
    return result


RELATIONS: dict[Callable[[], bool], Callable[[], Any]] = {
    no_shock_is_base: lambda: patched("stress_planned", renews_less),
    a_zero_action_has_no_effect: lambda: patched("use_actions", pledges_for_nothing),
    no_collateral_no_secured_funding: lambda: patched("collateral_left", finds_collateral),
    a_higher_haircut_brings_no_more_funding: lambda: patched("use_actions", lends_more_for_less),
    higher_outflows_do_not_raise_the_reserve: lambda: patched("stress_deposits",
                                                              run_off_comes_back),
    a_closed_market_places_nothing: lambda: patched("issue_channel", forgets_the_closure),
    without_renewal_the_stock_is_repaid: lambda: patched("stress_planned", renews_a_little),
    an_action_that_matures_is_repaid_and_released: lambda: patched("add_actions", never_repays),
    an_issue_retained_in_full_brings_no_cash: lambda: patched("issue", sells_to_itself),
    # Without the copy, a scenario leaves its stress in the plan of the next one.
    a_second_base_equals_the_first: lambda: mock.patch.object(Bank, "copy", lambda bank: bank),
}


class RelationTest(unittest.TestCase):
    def test_every_relation_holds(self) -> None:
        for relation in RELATIONS:
            with self.subTest(relation.__name__):
                self.assertTrue(relation())

    def test_every_relation_can_fail(self) -> None:
        # Without the checks of CALC-11, which stop some of the corrupted results before.
        for relation, corruption in RELATIONS.items():
            with self.subTest(relation.__name__), corruption(), mock.patch.object(
                    outcomes, "check", return_value=ZERO):
                self.assertFalse(relation())


class ScenarioTest(unittest.TestCase):
    def test_the_stock_of_the_contract(self) -> None:
        """The table of CALC-03: 120 in the plan, 30 due each month, half of it renewed."""
        bank = mock.Mock()
        bank.settings = {"repo_return_months": "12"}
        bank.items = {"repo_funding": {"opening_balance": "120", "maturities_after_plan": "30"}}
        bank.plan = {("repo_funding", month): {"planned_balance": "120", "maturities": "30"}
                     for month in RUN}
        stress = Stress({}, 5, ZERO)
        scenario.stress_planned(bank, stress, "repo_funding", Decimal("0.5"))
        balances = [stress.balances["repo_funding", month] for month in range(1, 9)]
        # After month 5 the gap of 67.5 closes by a twelfth each month.
        self.assertEqual(balances, [Decimal(value) for value in (
            "105", "90", "75", "60", "52.5", "58.125", "63.75", "69.375")])
        self.assertEqual([stress.maturities["repo_funding", month] for month in (1, 4, 5)],
                         [30, 30, 15])
        self.assertEqual(stress.maturities["repo_funding", MONTHS + 1], 30)

    def test_the_stress_of_the_first_month(self) -> None:
        """Combinato: 9 acute months, 3 notches at 8, and 2,600 of household deposits."""
        month = run(STRESS).before.case.months[1]
        self.assertEqual(month.movements["other_assets"].cash_changes
                         - run("Base").before.case.months[1].movements["other_assets"].cash_changes,
                         24 * MILLION)
        extra = (month.movements["corporate_loans"].new_business
                 - run("Base").before.case.months[1].movements["corporate_loans"].new_business)
        self.assertEqual(extra, 10 * MILLION)

    def test_drawings_stop_at_the_undrawn_lines(self) -> None:
        files = change("scenario_items.csv", {"scenario_id": STRESS, "item": "corporate_loans"},
                       extra_drawings=10**10)
        stress = run(STRESS, files).before.case.stress
        self.assertEqual(min(stress.undrawn["corporate_loans", month] for month in RUN), 0)
        self.assertGreater(stress.drawings_not_possible["corporate_loans", 1], 0)

    def test_failures(self) -> None:
        for reason, status, name, files in (
                ("not a scenario", "INVALID INPUT", "Other", FILES),
                ("exceed its undrawn lines", "INVALID INPUT", "Base", change(
                    "credit_line_plan.csv", {"item": "household_loans", "month": 1},
                    drawings=10**10)),
                ("fall due", "INVALID INPUT", "Base", change(
                    "balance_items.csv", {"item": "repo_funding"},
                    maturities_after_plan=10**10)),
                ("cannot run", "INCOMPLETE DATA", "Base", change(
                    "plan_settings.csv", {}, cash_flow_mode="SIMPLIFIED")),
                ("cannot run", "INVALID INPUT", "Base", change(
                    "plan_settings.csv", {}, cash_flow_mode="INTEGRATED")),
                ("channels.csv", "INCOMPLETE DATA", "Base", change(
                    "channels.csv", {"channel": "tier_2", "plan_year": 1}, annual_ceiling="")),
                ("actions.csv", "INCOMPLETE DATA", STRESS, action("ADDITIONAL REPO",
                                                                  amount="")),
                ("is not an item of", "INVALID INPUT", STRESS, action(
                    "ADDITIONAL REPO", item="interbank_funding")),
                ("shares", "INVALID INPUT", "Base", change(
                    "balance_items.csv", {"item": "other_financial_corporations_deposits"},
                    operational_share=1, guaranteed_share="0.5")),
                ("warning", "INVALID INPUT", "Base", change(
                    "limits.csv", {"indicator": "LCR"}, warning="0.5"))):
            with self.subTest(reason), self.assertRaises(ProjectionError) as caught:
                run(name, files)
            self.assertEqual(caught.exception.status, status)
            self.assertIn(reason, str(caught.exception))


def channel_bank(planned: str, retained: str, month: int = 1) -> Bank:
    """The pool of the example of CALC-04, and one issue asked for."""
    bank = mock.Mock()
    terms = {"enabled": "true", "annual_ceiling": "5000", "past_issuance_maximum": "4000",
             "issuance_windows": "4", "largest_ticket": "900", "market_size": "100000",
             "market_share": "0.1", "original_maturity_years": "2"}
    bank.channels = {("covered_bonds", year): terms for year in (1, 2, 3)}
    bank.plan = {("covered_bonds", number_): {
        "new_business": planned if number_ == month else "0",
        "retained_issuance": retained if number_ == month else "0"} for number_ in RUN}
    return bank


def issue(bank: Bank, ending: dict[int, Decimal] | None = None, extra: str = "0",
          **access: str) -> Issuance:
    pool = {"pool": "COVER POOL", "available_amount": "1000", "haircut": "0.2",
            "overcollateralisation": "0.1", "retained_eligible": "true",
            "retained_haircut": "0.1"}
    row = {"closure_months": "0", "access_after_reopening": "1", "capacity_cut": "0", **access}
    result = Issuance()
    scenario.issue_channel(bank, Stress({}, 1, Decimal(extra)), result, "covered_bonds", row,
                           pool, dict.fromkeys(RUN, ZERO) | (ending or {}))
    return result


class IssuanceTest(unittest.TestCase):
    def test_the_pool_of_the_contract(self) -> None:
        result = issue(channel_bank("800", "0"))
        self.assertEqual(round(result.placed["covered_bonds", 1], 2), Decimal("727.27"))
        self.assertEqual(round(result.free["COVER POOL", 1], 6), 0)
        # The issue of two years ends in month 25 and gives its assets back.
        self.assertEqual(round(result.free["COVER POOL", 24], 6), 0)
        self.assertEqual(round(result.free["COVER POOL", 25], 6), 1000)

    def test_a_retained_issue_uses_the_pool_and_is_worth_its_value(self) -> None:
        result = issue(channel_bank("0", "200"))
        self.assertEqual(result.placed["covered_bonds", 1], 0)
        self.assertEqual(result.used["COVER POOL", MONTHS], 275)
        self.assertEqual(result.value["COVER POOL", MONTHS], 180)

    def test_a_security_that_ends_releases_its_assets(self) -> None:
        """100 of a security of DS-05 releases 137.5, also under stress."""
        result = issue(channel_bank("0", "0"), {3: Decimal(100)}, extra="0.3")
        self.assertEqual([result.free["COVER POOL", month] for month in (2, 3)],
                         [1000, Decimal("1137.5")])

    def test_a_haircut_of_one_places_nothing(self) -> None:
        result = issue(channel_bank("100", "100"), extra="0.8")
        self.assertEqual((result.placed["covered_bonds", 1], result.retained["covered_bonds", 1]),
                         (0, 0))

    def test_closure_access_and_cut(self) -> None:
        self.assertEqual(issue(channel_bank("100", "0", 3), closure_months="3").placed[
            "covered_bonds", 3], 0)
        self.assertEqual(issue(channel_bank("100", "0", 4), closure_months="3",
                               access_after_reopening="0.6").placed["covered_bonds", 4], 60)
        self.assertEqual(issue(channel_bank("0", "0"), capacity_cut="0.2").free["COVER POOL", 1],
                         800)

    def test_the_lowest_limit_is_the_capacity(self) -> None:
        terms = {"enabled": "true", "annual_ceiling": "500", "past_issuance_maximum": "400",
                 "issuance_windows": "3", "largest_ticket": "100", "market_size": "1000",
                 "market_share": "0.2"}
        self.assertEqual(scenario.channel_capacity(terms), 200)
        self.assertEqual(scenario.channel_capacity({**terms, "issuance_windows": "1"}), 100)
        self.assertEqual(scenario.channel_capacity({**terms, "past_issuance_maximum": "0"}), 0)
        self.assertEqual(scenario.channel_capacity({**terms, "enabled": "false"}), 0)

    def test_the_capacity_of_a_year_is_not_exceeded(self) -> None:
        """Senior preferred: at most 300 a year and 250 for each issue."""
        files = change("item_plan.csv", {"item": "senior_preferred"}, new_business=280 * MILLION)
        placed = run("Base", files).before.case.issuance.placed
        self.assertEqual([placed["senior_preferred", month] for month in (1, 2, 3, 12, 13, 14)],
                         [250 * MILLION, 50 * MILLION, 0, 0, 250 * MILLION, 50 * MILLION])


class ActionTest(unittest.TestCase):
    def test_a_loan_against_the_reserve_does_not_raise_it(self) -> None:
        """Level 2A in month 1: 120 × 0.95 = 114 of cash, with a haircut of 16% + 2%."""
        files = action("ADDITIONAL REPO", action("TERM DEPOSITS", enabled="false"),
                       enabled="false")
        result = run("Idiosincratico", files)
        used = result.actions[0]
        self.assertEqual(used.cash, 114 * MILLION)
        self.assertEqual(round(used.collateral / MILLION, 6), Decimal("139.024390"))
        for before, after in zip(result.before.case.months, result.after.case.months,
                                 strict=True):
            haircut = number(result.after.case.bank.reserve["LEVEL 2A", before.number],
                             "haircut") if before.number else ZERO
            if not before.number or haircut == Decimal("0.18"):
                self.assertAlmostEqual(before.net_reserve, after.net_reserve, places=6)

    def test_the_repo_comes_first(self) -> None:
        """Both ask for the same class: the repo takes it, though it starts later."""
        files = action("ADDITIONAL REPO", collateral_source="RESERVE", asset_class="LEVEL 2A",
                       amount=10**10)
        found = {used.name: used for used in run(STRESS, files).actions}
        self.assertGreater(found["ADDITIONAL REPO"].cash, 0)
        self.assertAlmostEqual(found["CENTRAL BANK FUNDING"].cash, ZERO, places=6)

    def test_the_dates_of_an_action(self) -> None:
        plain = Action("TERM DEPOSITS", "household_deposits", MILLION, MILLION, "", "", ZERO,
                       2, 12, False, ZERO)
        self.assertEqual([plain.alive(month) for month in (1, 2, 13, 14)],
                         [False, True, True, False])
        renewed = dataclasses.replace(plain, renewed=True)
        self.assertEqual([renewed.next_repayment(month) for month in (2, 13, 14, 26)],
                         [14, 14, 26, 38])
        self.assertTrue(renewed.alive(MONTHS))

    def test_the_actions_never_take_more_than_there_is(self) -> None:
        """Every month and scenario, with amounts far above the collateral."""
        files = action("ADDITIONAL REPO", amount=10**10)
        files = action("CENTRAL BANK FUNDING", files, amount=10**10)
        for name in ALL:
            for tested in (FILES, files):
                with self.subTest(name, large=tested is files):
                    self.check_collateral(run(name, tested))

    def check_collateral(self, result: Run) -> None:
        """From the inputs and the actions, without the functions that gave the amounts."""
        case = result.after.case
        for month in RUN:
            taken = {name: ZERO for name in SECURED}
            for used in result.actions:
                end = MONTHS + 1 if used.renewed else used.start + used.maturity
                if used.name in taken and used.start <= month < end:
                    taken[used.name] = used.collateral
            row = BANK.reserve["LEVEL 2A", month] if month == 1 else case.bank.reserve[
                "LEVEL 2A", month]
            free = number(row, "market_value") - number(row, "pledged_market_value")
            self.assertLessEqual(taken["CENTRAL BANK FUNDING"], free)
            self.assertLessEqual(taken["ADDITIONAL REPO"], 260 * MILLION)
            for held in case.months[month].classes.values():
                self.assertGreaterEqual(held.free, 0)
            for (_, _), assets in case.issuance.free.items():
                self.assertGreaterEqual(assets, 0)


class RatioTest(unittest.TestCase):
    def test_the_buffer_of_the_contract(self) -> None:
        self.assertEqual(ratios.capped(Decimal(150), ZERO, Decimal(200), Decimal(60)), 250)
        # Without level 1 there is no buffer, and with enough of it no cap binds.
        self.assertEqual(ratios.capped(ZERO, Decimal(10), Decimal(10), Decimal(10)), 0)
        self.assertEqual(ratios.capped(Decimal(900), Decimal(10), Decimal(10), Decimal(10)), 930)

    def test_the_lcr_of_month_1_by_hand(self) -> None:
        """Base, month 1: the free securities are those of the README, by class."""
        result = run("Base").before
        ratio = result.results[1]
        # Cash 403.1 - 68.2; level 1 775; covered bonds 158 x 0.93; 2A 149 x 0.85; 2B 48.5 x 0.5.
        cash_ = result.case.months[1].cash_position / MILLION - Decimal("68.2")
        self.assertEqual(ratio.buffer_excess, 0)
        self.assertEqual(ratio.buffer / MILLION, cash_ + 775 + Decimal("146.94")
                         + Decimal("126.65") + Decimal("24.25"))
        self.assertEqual(ratio.lcr, ratio.buffer / (ratio.outflows - ratio.inflows))

    def test_an_action_weighs_on_the_lcr_only_before_its_repayment(self) -> None:
        """The repo of 12 months from month 2 is repaid in month 14."""
        files = action("CENTRAL BANK FUNDING", action("TERM DEPOSITS", enabled="false"),
                       enabled="false")
        result = run("Idiosincratico", files)
        added = [result.after.results[month].outflows - result.before.results[month].outflows
                 for month in RUN]
        self.assertEqual({month for month, amount in zip(RUN, added, strict=True) if amount},
                         {13})
        self.assertEqual(added[12], result.actions[0].cash)

    def test_the_stable_funding_of_an_action(self) -> None:
        """A loan of 114 for 12 months: factor 1, then 0.5 from 11 months, then 0 under 6."""
        files = action("ADDITIONAL REPO", action("TERM DEPOSITS", enabled="false"),
                       enabled="false")
        files = action("CENTRAL BANK FUNDING", files, renewed="false")
        result = run("Idiosincratico", files)
        case, used = result.after.case, result.actions[0]
        for month, stable, own in ((1, 1, 1), (2, "0.5", "0.5"), (7, "0.5", "0.5"),
                                   (8, 0, "0.15"), (12, 0, "0.15")):
            before = self.parts(result.before.case, month)
            after = self.parts(case, month)
            carrying = case.months[month].class_balances["LEVEL 2A"]
            share = used.collateral / case.months[month].classes["LEVEL 2A"].market_value
            with self.subTest(month=month):
                self.assertAlmostEqual(after[0] - before[0], used.cash * Decimal(stable), places=4)
                # The cash itself has a factor of zero, and only the pledge changes the rest.
                self.assertAlmostEqual(after[1] - before[1], carrying * share
                                       * (Decimal(own) - Decimal("0.15")), places=4)

    def parts(self, case: ratios.Case, month: int) -> tuple[Decimal, Decimal]:
        with mock.patch.object(ratios, "divide", lambda above, below: (above, below)):
            return ratios.stable_funding(case, month)  # type: ignore[return-value]

    def test_memo_items(self) -> None:
        """Every security of the bank was issued for three years or more. BOND-06, of 250,
        matures in month 9, BOND-09, of 300, in month 14 and BOND-04, of 200, in month 20.
        BOND-02, of 80, is repaid early in month 24."""
        case = run(STRESS, change("scenario_channels.csv", {"scenario_id": STRESS},
                                  closure_months=MONTHS)).before.case
        self.assertEqual([ratios.long_debt(case, month) / MILLION for month in (8, 9, 14, 20, 24)],
                         [1780, 1530, 1230, 1030, 950])

    def test_a_security_leaves_the_mrel_a_year_before_it_matures(self) -> None:
        """BOND-04, of 200, matures on 2029-08-28: it counts to July 2028, month 7. BOND-06
        matures in September 2028 and never counted."""
        files = change("scenario_channels.csv", {"scenario_id": STRESS}, closure_months=MONTHS)
        case = run(STRESS, files).before.case
        exposure = [Decimal(4600) + (ratios.group(case.bank, case.months[month], "customer_loans")
                    - ratios.group(case.bank, case.months[0], "customer_loans")) / MILLION / 2
                    for month in (7, 8)]
        found = [(ratios.mrel_margin(case, month) or ZERO) + Decimal("0.235") for month in (7, 8)]
        for value, resources, base in zip(found, (1420, 1220), exposure, strict=True):
            self.assertAlmostEqual(value, resources / base, places=12)

    def test_no_denominator(self) -> None:
        self.assertIsNone(ratios.divide(MILLION, ZERO))
        files = change("plan_settings.csv", {}, daily_absorption=0)
        found = run("Base", files)
        self.assertIsNone(found.after.results[1].survival_days)
        self.assertEqual(found.outcomes["SURVIVAL DAYS"].outcome, "NOT CALCULATED")

    def test_a_missing_group_is_not_a_zero(self) -> None:
        """DV-14: the wholesale share would be 100% without the customer deposits."""
        header, *rows = FILES["aggregates.csv"].splitlines(keepends=True)

        def without(*groups: str) -> Files:
            kept = [row for row in rows if row.decode().split(",")[0] not in groups]
            return {**FILES, "aggregates.csv": header + b"".join(kept)}
        wrong, loan, everything = without("customer_deposits"), without(), {
            **FILES, "aggregates.csv": header}
        wrong["aggregates.csv"] += b"customer_loans,household_deposits\n"
        loan["aggregates.csv"] += b"customer_deposits,household_loans\n"
        for files, status, reason in (
                (without("customer_loans"), "INCOMPLETE DATA", "group customer_loans has no"),
                (without("customer_deposits"), "INCOMPLETE DATA",
                 "group customer_deposits has no"),
                (everything, "INCOMPLETE DATA", "group customer_loans has no"),
                # When something is wrong and something else is missing, wrong comes first.
                (wrong, "INVALID INPUT", "household_deposits cannot be in customer_loans"),
                (loan, "INVALID INPUT", "household_loans cannot be in customer_deposits")):
            with self.subTest(reason), self.assertRaises(ProjectionError) as caught:
                engine.read(files)
            self.assertEqual(caught.exception.status, status)
            self.assertIn(reason, str(caught.exception))
        # The other groups are for the reports, and a plan can leave them out.
        engine.read(without("central_bank_funding"))

    def test_the_funding_gap(self) -> None:
        """The sum of the gaps is what the cash position has lost since month 0."""
        case = run(STRESS).before.case
        total = sum((ratios.funding_gap(case, month) for month in RUN), ZERO)
        self.assertEqual(total, case.months[0].cash_position - case.months[-1].cash_position)


class OutcomeTest(unittest.TestCase):
    def test_the_five_scenarios_are_complete(self) -> None:
        for name in ALL:
            with self.subTest(name):
                self.assertLess(run(name).largest_difference, Decimal("0.001"))

    def test_scenarios_drawn_at_random_are_complete(self) -> None:
        """The checks of CALC-11 also hold away from the five scenarios."""
        draw = random.Random(77)
        for _ in range(20):
            files = change("scenarios.csv", {"scenario_id": STRESS},
                           acute_months=draw.randint(1, MONTHS),
                           extra_haircut=round(draw.random(), 2),
                           downgrade_notches=draw.randint(0, 5))
            for row in scenario_rows("scenario_items.csv", STRESS):
                values = {field: round(draw.random() * most, 3) for field, most in (
                    ("run_off_rate", 0.5), ("renewal_rate", 1), ("extra_drawings", 10**8))
                    if row[field]}
                files = change("scenario_items.csv", {"scenario_id": STRESS,
                                                      "item": row["item"]}, files, **values)
            files = change("scenario_channels.csv", {"scenario_id": STRESS}, files,
                           closure_months=draw.randint(0, MONTHS),
                           access_after_reopening=round(draw.random(), 2),
                           capacity_cut=round(draw.random(), 2))
            files = change("actions.csv", {}, files, enabled="true",
                           start_month=draw.randint(1, 30), maturity_months=draw.randint(1, 24),
                           renewed=draw.choice(("true", "false")),
                           amount=draw.randint(0, 10**9))
            result = run(STRESS, files)
            self.assertLess(result.largest_difference, Decimal("0.001"))

    def test_a_corrupted_result_is_withdrawn(self) -> None:
        def month(change_: Callable[[Any], None]) -> Callable[[ratios.Case], None]:
            return lambda case: change_(case.months[5])

        def alter(name: str, key: Any, amount: int) -> Callable[[ratios.Case], None]:
            def apply(case: ratios.Case) -> None:
                getattr(case.issuance, name)[key] += amount
            return apply
        lost = 10**10
        for check, corrupt in (
                ("balance", month(lambda held: held.balances.update(
                    government_loans=held.balances["government_loans"] + 2))),
                ("negative balance", month(lambda held: held.balances.update(
                    other_assets=Decimal(-2), government_loans=held.balances[
                        "government_loans"] + held.balances["other_assets"] + 2))),
                ("cash and shortfall", month(lambda held: held.balances.update(
                    cash=held.balances["cash"] + 2))),
                ("reserve bridge", month(lambda held: setattr(
                    held, "cash_outside", held.cash_outside + 2))),
                ("stock of tier_2", month(lambda held: setattr(
                    held.movements["tier_2"], "new_business", MILLION))),
                ("stock of the cash position", month(lambda held: setattr(
                    held, "net_cash_flow", held.net_cash_flow + 2))),
                ("collateral LEVEL 1", month(lambda held: setattr(
                    held.classes["LEVEL 1 COVERED BONDS"], "free", Decimal(-2)))),
                ("assets of COVER POOL", alter("free", ("COVER POOL", 5), -lost)),
                ("collateral OTHER", alter("free", ("OTHER", 5), -lost)),
                ("collateral RETAINED", alter("value", ("COVER POOL", 5), -lost)),
                ("issuance of tier_2", alter("placed", ("tier_2", 5), lost)),
                ("capacity of tier_2", alter("capacity", ("tier_2", 1), -lost)),
                ("undrawn lines", lambda case: case.stress.undrawn.update(
                    {("household_loans", 5): Decimal(-2)}))):
            view = run(STRESS).after
            corrupt(view.case)
            found = {name for name, _, amount in outcomes.differences(view.case, view.results)
                     if abs(amount) > view.case.bank.tolerance}
            with self.subTest(check):
                self.assertTrue(any(name.startswith(check) for name in found), found)
                with self.assertRaises(ProjectionError) as caught:
                    outcomes.check(view.case, view.results)
                self.assertEqual(caught.exception.status, "CHECK FAILED")
        view = run(STRESS).after
        view.results[5] = dataclasses.replace(view.results[5], buffer_difference=Decimal(2))
        with self.assertRaisesRegex(ProjectionError, "month 5: buffer bridge differs by 2"):
            outcomes.check(view.case, view.results)

    def test_the_limits(self) -> None:
        for direction, limit, warning, expected in (
                ("MINIMUM", "1.1", "1.2", {"1.09": "BREACH", "1.1": "WARNING", "1.19": "WARNING",
                                           "1.2": "WITHIN LIMIT"}),
                ("MAXIMUM", "1.2", "1.1", {"1.21": "BREACH", "1.2": "WARNING", "1.11": "WARNING",
                                           "1.1": "WITHIN LIMIT"})):
            row = {"direction": direction, "limit": limit, "warning": warning}
            for value, outcome in expected.items():
                self.assertEqual(outcomes.judge(row, Decimal(value)), outcome)
        self.assertEqual(outcomes.judge(row, None), "NOT CALCULATED")

    def lcr(self, before: tuple[str, int], after: tuple[str, int]) -> str:
        """The outcome of the LCR over a plan with the same value and cash in every month."""
        result = run("Idiosincratico")
        for view, (value, cash_position) in ((result.before, before), (result.after, after)):
            for month in RUN:
                view.case.months[month].cash_position = Decimal(cash_position)
                view.results[month] = dataclasses.replace(view.results[month], lcr=Decimal(value))
        return outcomes.outcomes(result.before.case, result.after.case, result.before.results,
                                 result.after.results)["LCR"].outcome

    def test_the_lcr_and_the_actions(self) -> None:
        self.assertEqual(self.lcr(("1.3", 0), ("1.3", 0)), "WITHIN LIMIT")
        self.assertEqual(self.lcr(("1.0", 0), ("1.3", 0)), "WARNING")
        self.assertEqual(self.lcr(("1.3", 0), ("1.0", 0)), "BREACH")

    def test_the_lcr_of_a_bank_without_cash_is_a_breach(self) -> None:
        self.assertEqual(self.lcr(("1.3", -1), ("1.3", -1)), "BREACH")
        self.assertEqual(self.lcr(("1.3", -1), ("1.3", 0)), "WARNING")

    def test_the_funding_cost_has_no_value(self) -> None:
        found = run("Base").outcomes["FUNDING COST"]
        self.assertEqual((found.outcome, found.worst), ("NOT CALCULATED", None))


class CommandTest(unittest.TestCase):
    def output(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = engine.main(list(args))
        return code, out.getvalue()

    def test_one_command_runs_the_five_scenarios(self) -> None:
        code, text = self.output()
        self.assertEqual(code, 0)
        for name in ALL:
            self.assertIn(f"== {name}\n", text)
        self.assertIn("checks_status: COMPLETE", text)

    def test_the_months_of_a_scenario(self) -> None:
        code, text = self.output("--scenario", STRESS)
        self.assertEqual(code, 0)
        self.assertRegex(text, r"\n   36 ")

    def test_an_unknown_scenario(self) -> None:
        code, text = self.output("--scenario", "Other")
        self.assertEqual(code, 1)
        self.assertNotIn("checks_status", text)


if __name__ == "__main__":
    unittest.main()
