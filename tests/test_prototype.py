"""Tests for tests/prototype/balances.py: the prototype of CALC-02.

Month 1 of the synthetic bank is checked against the calculation by hand of
tests/prototype/README.md. The other cases change one input of that bank and state
what the contract says must follow.
"""

from __future__ import annotations

import contextlib
import csv
import dataclasses
import io
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests/prototype"))

import balances  # noqa: E402
from balances import Month, ProjectionError, project  # noqa: E402

FILES = balances.read_folder(balances.BANK)
STRESS = ROOT / "tests/prototype/stress.csv"
MILLION = Decimal(1_000_000)


def stressed() -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(STRESS.read_text(encoding="utf-8"))))


def change(name: str, where: dict[str, object], files: dict[str, bytes] | None = None,
           **values: object) -> dict[str, bytes]:
    """The files, by default those of the bank, with new values in the rows of a file that match where."""
    files = FILES if files is None else files
    rows = list(csv.DictReader(io.StringIO(files[name].decode())))
    found = [row for row in rows if all(row[key] == str(value) for key, value in where.items())]
    assert found, where
    for row in found:
        row.update({key: str(value) for key, value in values.items()})
    out = io.StringIO()
    writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return {**files, name: out.getvalue().encode()}


class PrototypeTest(unittest.TestCase):
    def assertStatus(self, status: str, reason: str, files: dict[str, bytes],
                     stress: list[dict[str, str]] | None = None) -> None:
        with self.assertRaises(ProjectionError) as caught:
            project(files, stress or [])
        self.assertEqual(caught.exception.status, status)
        self.assertIn(reason, str(caught.exception))

    def assertMillions(self, value: Decimal, expected: str, places: int = 6) -> None:
        self.assertEqual(round(value / MILLION, places), Decimal(expected))


class PlanTest(PrototypeTest):
    def test_month_1_agrees_with_the_calculation_by_hand(self) -> None:
        month = project(FILES)[1]
        for item, expected in (("household_loans", "4143.647500"),
                               ("corporate_loans", "3003.047083"),
                               ("other_financial_corporations_loans", "247.148333"),
                               ("government_loans", "149.293771"),
                               ("credit_institution_loans", "173.797003"),
                               ("reverse_repo_loans", "210"), ("equity", "732.233691")):
            with self.subTest(item=item):
                self.assertMillions(month.balances[item], expected)
        self.assertMillions(month.net_cash_flow, "13.1")
        self.assertMillions(month.cash_position, "413.1")
        self.assertMillions(month.capacity, "1056.22")
        self.assertMillions(month.net_reserve, "1401.12")

    def test_the_plan_balances_in_every_month_and_repeats(self) -> None:
        first, second = project(FILES), project(FILES)
        self.assertEqual([month.number for month in first], list(range(37)))
        self.assertEqual(first, second)
        for month in first:
            self.assertLessEqual(abs(month.balance_difference), 1)

    def test_a_shortfall_is_shown_and_nothing_covers_it(self) -> None:
        months = project(FILES, stressed())
        short = [month for month in months if month.cash_position < 0]
        self.assertTrue(short)
        for month in short:
            self.assertEqual(month.balances["cash"], 0)
            self.assertEqual(month.cash_shortfall, -month.cash_position)
            # The two sides differ by the shortfall: no item takes it.
            self.assertLessEqual(abs(month.total_assets - month.total_funding
                                     - month.cash_shortfall), 1)
        # A need for cash now and a positive reserve can go together.
        self.assertTrue(any(month.net_reserve > 0 for month in short))

    def test_a_stress_must_name_a_movement_of_the_plan(self) -> None:
        row = {"item": "household_deposits", "month": "1", "field": "maturities", "change": "1"}
        for bad, reason in (({"field": "write_offs"}, "has no write_offs"),
                            ({"field": "planned_balance"}, "has no planned_balance"),
                            ({"month": "37"}, "in month 37"),
                            ({"change": "-1e12"}, "is negative")):
            with self.subTest(bad=bad):
                self.assertStatus("INVALID INPUT", reason, FILES, [{**row, **bad}])


def without(name: str, *columns: str) -> dict[str, bytes]:
    """The files of the bank, with a file that has not some of its columns."""
    rows = list(csv.DictReader(io.StringIO(FILES[name].decode())))
    out = io.StringIO()
    writer = csv.DictWriter(out, [key for key in rows[0] if key not in columns],
                            extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return {**FILES, name: out.getvalue().encode()}


class MovementTest(PrototypeTest):
    """One rule at a time, against the plan of the synthetic bank."""

    def setUp(self) -> None:
        self.plan = project(FILES)

    def test_a_planned_balance_sets_what_comes_back(self) -> None:
        moved = self.plan[1].movements["interbank_funding"]
        # 350 less 95 that matures is 255, and the plan wants 348.5.
        self.assertMillions(moved.new_business, "93.5")
        files = change("item_plan.csv", {"item": "interbank_funding", "month": 1},
                       planned_balance=200 * MILLION)
        moved = project(files)[1].movements["interbank_funding"]
        self.assertEqual(moved.new_business, 0)
        self.assertMillions(moved.early_repayments, "55")

    def test_debt_matures_is_called_and_is_issued(self) -> None:
        # BOND-02 is called in month 24 and has no maturity afterwards. BOND-09 falls due in
        # February 2029, month 14, when the plan issues the same amount.
        self.assertMillions(self.plan[24].movements["tier_2"].early_repayments, "80")
        self.assertMillions(self.plan[36].balances["tier_2"], "200")
        covered = self.plan[14].movements["covered_bonds"]
        self.assertMillions(covered.maturities, "300")
        self.assertMillions(covered.new_business, "300")
        early = change("debt_securities.csv", {"security_id": "BOND-09"},
                       early_repayment_month=3)
        months = project(early)
        self.assertMillions(months[3].movements["covered_bonds"].early_repayments, "300")
        self.assertEqual(months[14].movements["covered_bonds"].maturities, 0)

    def test_an_issue_that_ends_inside_the_plan_is_repaid(self) -> None:
        files = change("channels.csv", {"channel": "senior_preferred", "plan_year": 1},
                       original_maturity_years="1.55")
        months = project(files)
        # Issued in month 9: 18.6 months, without the part of a month.
        self.assertMillions(months[27].movements["senior_preferred"].maturities, "250")

    def test_a_disabled_channel_issues_nothing(self) -> None:
        files = change("channels.csv", {"channel": "senior_preferred", "plan_year": 1},
                       enabled="false")
        self.assertEqual(project(files)[9].movements["senior_preferred"].new_business, 0)

    def test_a_write_off_moves_no_balance_and_no_cash(self) -> None:
        files = change("item_plan.csv", {"item": "corporate_loans", "month": 1},
                       write_offs=11 * MILLION)
        month, plan = project(files)[1], self.plan[1]
        self.assertEqual(month.balances, plan.balances)
        self.assertMillions(plan.gross["corporate_loans"] - month.gross["corporate_loans"], "9.8")
        self.assertMillions(plan.allowance["corporate_loans"] - month.allowance["corporate_loans"],
                            "9.8")

    def test_a_year_of_reversals_raises_the_loans_and_equity(self) -> None:
        files = change("balance_items.csv", {"item": "corporate_loans"}, annual_charge_rate=0,
                       annual_reversal_rate="0.003")
        month, plan = project(files)[1], self.plan[1]
        # 3,005 × 0.003 / 12 of reversals, in place of the net charge by hand.
        self.assertMillions(month.balances["corporate_loans"] - plan.balances["corporate_loans"],
                            "2.504167")
        self.assertMillions(month.balances["equity"] - plan.balances["equity"], "2.504167")
        self.assertEqual(month.cash_position, plan.cash_position)

    def test_a_non_cash_change_of_a_liability_has_the_opposite_effect_on_equity(self) -> None:
        for item, effect in (("other_assets", "2"), ("other_liabilities", "-2")):
            planned = self.plan[1].movements[item].non_cash_result
            files = change("item_plan.csv", {"item": item, "month": 1},
                           non_cash_result=planned + 2 * MILLION)
            month = project(files)[1]
            with self.subTest(item=item):
                self.assertMillions(month.balances["equity"] - self.plan[1].balances["equity"],
                                    effect)
                self.assertEqual(month.cash_position, self.plan[1].cash_position)

    def test_a_transfer_moves_no_net_cash(self) -> None:
        # MOVE-01 is a non-cash change. Between two debt items it is a maturity and an issue.
        self.assertMillions(self.plan[7].movements["other_assets"].transfers, "4")
        files = change("transfers.csv", {"transfer_id": "MOVE-01"},
                       from_item="senior_preferred", to_item="senior_non_preferred")
        month = project(files)[7]
        self.assertMillions(month.movements["senior_preferred"].maturities, "4")
        self.assertMillions(month.movements["senior_non_preferred"].new_business, "4")
        self.assertEqual(month.cash_position, self.plan[7].cash_position)

    def test_the_reserve_counts_what_is_free_eligible_and_in_time(self) -> None:
        # LEVEL 2A gives 149 × 0.84 = 125.16 at month 0, and nothing in the two other cases.
        for files in (change("reserve_plan.csv", {"asset_class": "LEVEL 2A"}, eligible="false"),
                      change("reserve_classes.csv", {"asset_class": "LEVEL 2A"},
                             days_to_cash=31)):
            self.assertMillions(self.plan[0].capacity - project(files)[0].capacity, "125.16")
        pledged = change("reserve_plan.csv", {"asset_class": "LEVEL 2A", "month": 1},
                         pledged_market_value=100 * MILLION)
        month = project(pledged)[1]
        self.assertMillions(month.reserve_changes["pledges"], "-84")

    def test_a_loan_can_be_repaid_up_to_its_gross_amount(self) -> None:
        # A net balance of 120 with a yearly reversal of 1 frees the allowance of 10 in a month.
        files = change("balance_items.csv", {"item": "government_loans"},
                       opening_gross_carrying_amount=130 * MILLION,
                       opening_loss_allowance=10 * MILLION, annual_charge_rate=0,
                       annual_reversal_rate=1)
        # 149.5 of loans become 120, and equity balances the opening.
        files = change("balance_items.csv", {"item": "equity"}, files,
                       opening_balance=Decimal("707.8") * MILLION)
        files = change("item_plan.csv", {"item": "government_loans"}, files, new_business=0,
                       maturities=0, early_repayments=0, write_offs=0)
        repaid = change("item_plan.csv", {"item": "government_loans", "month": 1}, files,
                        maturities=130 * MILLION)
        month = project(repaid)[1]
        self.assertEqual(month.balances["government_loans"], 0)
        self.assertEqual(month.gross["government_loans"], 0)
        self.assertStatus("INVALID INPUT", "maturities of government_loans", change(
            "item_plan.csv", {"item": "government_loans", "month": 1}, files,
            maturities=130 * MILLION + 1))


class StatusTest(PrototypeTest):
    def test_an_optional_column_can_be_left_out(self) -> None:
        # Without the column no security is called, so tier 2 keeps the 80 of month 24.
        months = project(without("debt_securities.csv", "early_repayment_month",
                                 "first_call_date"))
        self.assertEqual(months[24].movements["tier_2"].early_repayments, 0)
        self.assertMillions(months[36].balances["tier_2"], "280")

    def test_a_security_ends_once_and_inside_its_life(self) -> None:
        # BOND-09 falls due in month 14: a call is possible until month 13.
        bond: dict[str, object] = {"security_id": "BOND-09"}
        project(change("debt_securities.csv", bond, early_repayment_month=13))
        for reason, values in (
                ("not before its maturity", {"early_repayment_month": 14}),
                ("not before its maturity", {"early_repayment_month": 30}),
                ("is not outstanding", {"maturity_date": "2027-12-31"}),
                ("is not outstanding", {"issue_date": "2028-01-01"}),
                ("differ from its opening balance", {"carrying_amount": 299 * MILLION})):
            with self.subTest(values=values):
                self.assertStatus("INVALID INPUT", reason,
                                  change("debt_securities.csv", bond, None, **values))

    def test_term_deposits_renew_and_fall_due_within_what_there_is(self) -> None:
        month_2: dict[str, object] = {"item": "household_deposits", "month": 2}
        self.assertStatus("INVALID INPUT", "month 2: household_deposits renews more",
                          change("item_plan.csv", month_2, new_term_deposits=90 * MILLION))
        opening: dict[str, object] = {"item": "household_deposits"}
        exact = change("balance_items.csv", opening, opening_term_deposits=110 * MILLION)
        project(change("item_plan.csv", opening, exact, new_business=124 * MILLION,
                       new_term_deposits=110 * MILLION))
        self.assertStatus("INVALID INPUT", "month 1: 110000000 of household_deposits fall due",
                          change("balance_items.csv", opening,
                                 opening_term_deposits=110 * MILLION - 1))

    def test_the_plan_starts_at_the_end_of_a_month(self) -> None:
        self.assertStatus("INVALID INPUT", "not the last day of a month",
                          change("plan_settings.csv", {}, reference_date="2027-12-30"))

    def test_a_stress_file_with_wrong_cells_is_refused(self) -> None:
        row = {"item": "household_deposits", "month": "1", "field": "early_repayments",
               "change": "1"}
        for bad in ({"change": "many"}, {"change": "NaN"}, {"month": ""}, {"month": "one"}):
            with self.subTest(bad=bad):
                self.assertStatus("INVALID INPUT", "stress", FILES, [{**row, **bad}])
        self.assertStatus("INVALID INPUT", "each row needs", FILES, [{"item": "cash"}])

    def test_each_status_names_its_reason(self) -> None:
        cases = (
            ("INCOMPLETE DATA", "DC-FILE", {name: data for name, data in FILES.items()
                                            if name != "actions.csv"}),
            ("INCOMPLETE DATA", "DC-REQUIRED",
             change("item_plan.csv", {"item": "household_loans", "month": 5}, maturities="")),
            ("INCOMPLETE DATA", "SIMPLIFIED",
             change("plan_settings.csv", {}, cash_flow_mode="SIMPLIFIED")),
            ("INVALID INPUT", "INTEGRATED",
             change("plan_settings.csv", {}, cash_flow_mode="INTEGRATED")),
            ("INVALID INPUT", "DC-RANGE",
             change("item_plan.csv", {"item": "household_loans", "month": 5}, maturities=-1)),
            ("INVALID INPUT", "tolerance is below",
             change("plan_settings.csv", {}, monthly_tolerance="0.001")),
            ("INVALID INPUT", "opening balance of cash",
             change("balance_items.csv", {"item": "cash"}, opening_balance=-1)),
            ("INVALID INPUT", "does not join two items of one kind",
             change("transfers.csv", {}, to_item="other_liabilities")),
            ("INVALID INPUT", "loss allowance of household_loans",
             change("item_plan.csv", {"item": "household_loans", "month": 1},
                    write_offs=100 * MILLION)),
            ("INVALID INPUT", "closing balance of equity_instruments",
             change("item_plan.csv", {"item": "equity_instruments", "month": 1},
                    early_repayments=31 * MILLION)),
        )
        for status, reason, files in cases:
            with self.subTest(reason=reason):
                self.assertStatus(status, reason, files)

    def test_what_can_mature_has_a_limit(self) -> None:
        for files, item in (
                (change("item_plan.csv", {"item": "interbank_funding", "month": 1},
                        maturities=350 * MILLION + 1), "interbank_funding"),
                (change("reserve_plan.csv", {"asset_class": "LEVEL 2B", "month": 1},
                        redemptions=50 * MILLION + 1), "LEVEL 2B")):
            with self.subTest(item=item):
                self.assertStatus("INVALID INPUT", item, files)
        # The whole amount can. A gain at redemption raises what a security can pay.
        project(change("item_plan.csv", {"item": "interbank_funding", "month": 1},
                       maturities=350 * MILLION))
        held = Decimal(next(row["opening_carrying_amount"] for row in csv.DictReader(
            io.StringIO(FILES["reserve_classes.csv"].decode())) if row["asset_class"] == "NOT HQLA"))
        files = FILES
        for month in range(1, 37):
            files = change("reserve_plan.csv", {"asset_class": "NOT HQLA", "month": month}, files,
                           market_value=0, pledged_market_value=0, purchases=0, sales=0,
                           transfers_market_value=0, transfers_carrying_amount=0,
                           redemptions=held + MILLION if month == 1 else 0,
                           carrying_amount_result=MILLION if month == 1 else 0,
                           carrying_amount_equity=0)
        self.assertEqual(project(files)[1].class_balances["NOT HQLA"], 0)
        files = change("reserve_plan.csv", {"asset_class": "NOT HQLA", "month": 1}, files,
                       redemptions=held + MILLION + 1)
        self.assertStatus("INVALID INPUT", "maturities of reserve_securities NOT HQLA", files)

    def test_the_opening_tolerance_follows_the_step_of_the_figures(self) -> None:
        figures = 37  # The opening amounts other than zero of the synthetic bank.
        limit = figures * 1000 // 2
        accepted = change("balance_items.csv", {"item": "cash"},
                          opening_balance=400 * MILLION + limit)
        months = project(accepted)
        # The difference is shown, and every month is compared with it.
        self.assertEqual(months[0].balance_difference, limit)
        self.assertStatus("INVALID INPUT", "the opening balance sheet differs", change(
            "balance_items.csv", {"item": "cash"}, opening_balance=400 * MILLION + limit + 1))

    def test_the_monthly_checks_find_an_error(self) -> None:
        months = project(FILES)
        first, before, month = months[0], months[1], months[2]
        tolerance = Decimal(1)

        def wrong(state: Month, item: str, amount: str) -> Month:
            return dataclasses.replace(state, balances={
                **state.balances, item: state.balances[item] + Decimal(amount)})
        balances.check(first, before, wrong(month, "cash", "0.99"), tolerance)
        with self.assertRaisesRegex(ProjectionError, "NOT BALANCED: month 2"):
            balances.check(first, before, wrong(month, "cash", "1.01"), tolerance)
        lost = dataclasses.replace(month, reserve_changes={
            **month.reserve_changes, "pledges": Decimal(2)})
        with self.assertRaisesRegex(ProjectionError, "NOT RECONCILED: month 2"):
            balances.check(first, before, lost, tolerance)


class MainTest(unittest.TestCase):
    def run_main(self, *arguments: str) -> tuple[int, str]:
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            code = balances.main(arguments)
        return code, printed.getvalue()

    def test_the_command_prints_the_months_and_the_lowest_reserve(self) -> None:
        code, printed = self.run_main()
        self.assertEqual(code, 0)
        lines = printed.splitlines()
        self.assertEqual([line.split()[0] for line in lines[3:40]], list(map(str, range(37))))
        self.assertRegex(printed, r"Lowest net liquidity reserve: +[\d,.]+ in month \d+\n")
        self.assertIn("balance_projection_status: COMPLETE", printed)
        self.assertNotIn("uncovered need", printed)

    def test_the_stress_prints_the_uncovered_need(self) -> None:
        code, printed = self.run_main("--stress", str(STRESS))
        self.assertEqual(code, 0)
        self.assertRegex(printed, r"Largest uncovered need: +[\d,.]+ in month \d+\n")

    def test_a_folder_without_files_is_incomplete(self) -> None:
        code, printed = self.run_main("--folder", str(ROOT / "tests/prototype"))
        self.assertEqual(code, 1)
        self.assertIn("balance_projection_status:", printed)


if __name__ == "__main__":
    unittest.main()
