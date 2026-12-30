"""Tests for the synthetic bank: the input files of the core engine.

The files must be the output of their script, follow the data contract, fail it
when a value of each kind is corrupted, and describe a bank whose balances agree
with one another. Nothing here is a result of the engine.
"""

from __future__ import annotations

import csv
import io
import json
import sys
import unittest
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests/datasets")]

import check_data_contract  # noqa: E402
import make_synthetic_bank  # noqa: E402

FILES = make_synthetic_bank.files()
ASSETS = {"cash", "derivative_assets", "other_securities", "equity_instruments", "other_assets",
          *make_synthetic_bank.LOANS}
OPENING_TOLERANCE = 1000


def rows(name: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(FILES[name])))


def amount(row: dict[str, str], *names: str) -> Decimal:
    """The sum of the amounts of a row; an amount that its field does not have counts nothing."""
    return sum((Decimal(row[name]) for name in names if row.get(name)), Decimal(0))


class ContractTest(unittest.TestCase):
    # A file, the text that changes, what replaces it, and the code and file that report it.
    CORRUPTED = (
        ("balance_items.csv", "cash,400000000", "cash,", "DC-REQUIRED"),
        ("balance_items.csv", "household_loans,,4200000000", "household_loans,,4.2e9", "DC-TYPE"),
        ("balance_items.csv", "household_loans,,4200000000,60000000",
         "household_loans,,4200000000,4200000001", "DC-ORDER"),
        # More term deposits than deposits, and more new ones than new deposits.
        ("balance_items.csv", "0.25,1300000000", "0.25,4700000001", "DC-ORDER"),
        ("item_plan.csv", "0.009,110000000", "0.009,111600001", "DC-ORDER"),
        ("plan_settings.csv", "LIQUIDITY ONLY", "CASH ONLY", "DC-VALUE"),
        ("reserve_plan.csv", "LEVEL 1,0,985000000,210000000,true,0.03",
         "LEVEL 1,0,985000000,210000000,true,1.03",
         "DC-RANGE"),
        ("reserve_plan.csv", "LEVEL 1,0,985000000,210000000",
         "LEVEL 1,0,985000000,985000001", "DC-ORDER"),
        ("item_plan.csv", "household_loans,36,", "household_loans,35,", "DC-INCOMPLETE"),
        ("item_plan.csv", "household_loans,2,", "household_loans,1,", "DC-DUPLICATE-KEY"),
        # An enabled channel without a ceiling is incomplete data; a disabled one is not.
        ("channels.csv", "tier_2,1,true,120000000", "tier_2,1,true,", "DC-REQUIRED"),
        ("investor_shares.csv", "tier_2,BANKS,0.3", "tier_2,BANKS,0.31", "DC-SUM"),
        ("debt_securities.csv", "2024-08-28,2029-08-28", "2029-08-28,2029-08-28", "DC-ORDER"),
        ("debt_securities.csv", "2024-08-28,2029-08-28", "2024-08-28,", "DC-REQUIRED"),
        ("scenarios.csv", "Combinato,", "Combined,", "DC-REFERENCE"),
        ("actions.csv", "OTHER,,false", "OTHER,LEVEL 1,false", "DC-NOT-APPLICABLE"),
    )

    def setUp(self) -> None:
        self.datasets, problems = check_data_contract.load(ROOT)
        self.assertEqual(problems, [])

    def codes(self, files: dict[str, str]) -> set[str]:
        return {finding.code for _, finding in check_data_contract.validate_set(
            {name: text.encode() for name, text in files.items()}, self.datasets)}

    def test_the_files_are_the_output_of_the_script(self) -> None:
        held = {path.name: path.read_text(encoding="utf-8")
                for path in make_synthetic_bank.FOLDER.iterdir()}
        self.assertEqual(sorted(held), sorted(FILES))
        for name, text in FILES.items():
            with self.subTest(name=name):
                self.assertTrue(held[name] == text, "run python "
                                "tests/datasets/make_synthetic_bank.py")

    def test_the_set_is_valid(self) -> None:
        self.assertEqual(self.codes(FILES), set())

    def test_a_corrupted_value_is_reported(self) -> None:
        for name, old, new, code in self.CORRUPTED:
            with self.subTest(name=name, new=new):
                self.assertIn(old, FILES[name])
                self.assertIn(code, self.codes({**FILES, name: FILES[name].replace(old, new, 1)}))

    def test_the_plan_settings_have_one_row(self) -> None:
        header, settings = FILES["plan_settings.csv"].splitlines(keepends=True)
        for text, code in ((header, "DC-INCOMPLETE"),
                           (header + settings * 2, "DC-DUPLICATE-KEY")):
            with self.subTest(code=code):
                self.assertEqual(self.codes({**FILES, "plan_settings.csv": text}), {code})

    def test_every_kind_of_rule_has_a_corrupted_value(self) -> None:
        kinds = {rule.kind for dataset in self.datasets for rule in dataset.rules}
        self.assertEqual(kinds, set(check_data_contract.RULE_KEYS))
        self.assertLessEqual({"DC-DUPLICATE-KEY", "DC-INCOMPLETE", "DC-NOT-APPLICABLE",
                              "DC-REQUIRED", "DC-ORDER", "DC-SUM", "DC-REFERENCE"},
                             {code for *_, code in self.CORRUPTED})

    def test_every_field_has_a_value_somewhere(self) -> None:
        for dataset in self.datasets:
            if not dataset.illustrative:
                filled = {name for row in rows(dataset.source) for name, text in row.items()
                          if text}
                with self.subTest(dataset=dataset.id):
                    self.assertEqual({field.name for field in dataset.fields} - filled, set())


class MapTest(unittest.TestCase):
    """The contract holds the items and the default groups of the EBA map."""

    def setUp(self) -> None:
        self.contract = json.loads((ROOT / check_data_contract.CONTRACT).read_text("utf-8"))
        self.map = json.loads((ROOT / check_data_contract.EBA_MAP).read_text("utf-8"))

    def test_the_balance_items_are_those_of_the_balance_sheet(self) -> None:
        held = {term for template in self.map["templates"] for row in template["rows"]
                if (template["code"], row["row"]) in (("P01.01", "220"), ("P01.02", "390"))
                for term in row["terms"]}
        self.assertEqual({*self.contract["lists"]["balance_items"], "reserve_securities"}, held)

    def test_the_default_groups_are_those_of_the_map(self) -> None:
        groups = defaultdict(list)
        for row in rows("aggregates.csv"):
            groups[row["aggregate"]].append(row["item"])
        self.assertEqual({name: sorted(items) for name, items in groups.items()},
                         {name: sorted(group["items"])
                          for name, group in self.map["aggregates"].items()})


class BankTest(unittest.TestCase):
    """The figures agree with one another, so that the engine can use them."""

    def setUp(self) -> None:
        self.opening = {row["item"]: amount(row, "opening_balance",
                                            "opening_gross_carrying_amount")
                        - amount(row, "opening_loss_allowance")
                        for row in rows("balance_items.csv")}

    def test_the_opening_balance_sheet_balances(self) -> None:
        reserve = sum(amount(row, "opening_carrying_amount") for row in rows("reserve_classes.csv"))
        assets = sum(self.opening[item] for item in ASSETS)
        funding = sum(value for item, value in self.opening.items() if item not in ASSETS)
        self.assertLessEqual(abs(assets + reserve - funding), OPENING_TOLERANCE)

    def test_the_securities_add_up_to_their_items(self) -> None:
        held: dict[str, Decimal] = defaultdict(Decimal)
        for row in rows("debt_securities.csv"):
            held[row["item"]] += amount(row, "carrying_amount")
        self.assertEqual({item: held[item] for item in make_synthetic_bank.CHANNELS},
                         {item: self.opening[item] for item in make_synthetic_bank.CHANNELS})

    def test_no_undrawn_line_falls_below_zero(self) -> None:
        lines = {row["item"]: amount(row, "opening_undrawn_lines")
                 for row in rows("balance_items.csv")}
        for row in rows("credit_line_plan.csv"):
            available = lines[row["item"]] + amount(row, "new_lines", "reopened_lines") \
                - amount(row, "closed_lines")
            lines[row["item"]] = available - amount(row, "drawings")
            self.assertGreaterEqual(lines[row["item"]], 0, row)

    def test_no_planned_balance_and_no_cash_falls_below_zero(self) -> None:
        # The flows of the plan without stress, result or actions. Deliberately simple: the
        # engine has its own contract, CALC-02, and its own tests.
        balances, cash = dict(self.opening), self.opening["cash"]
        due: dict[tuple[str, int], Decimal] = defaultdict(Decimal)
        for row in rows("debt_securities.csv"):
            if row["early_repayment_month"]:
                due[row["item"], int(row["early_repayment_month"])] += amount(
                    row, "carrying_amount")
            elif row["maturity_date"]:
                year, month, _ = map(int, row["maturity_date"].split("-"))
                due[row["item"], (year - 2028) * 12 + month] += amount(row, "carrying_amount")
        flows: dict[int, Decimal] = defaultdict(Decimal)
        for row in rows("item_plan.csv"):
            item, month = row["item"], int(row["month"])
            maturing = amount(row, "maturities") + due[item, month]
            self.assertGreaterEqual(balances[item], maturing, (item, month))
            change = amount(row, "new_business", "cash_changes") - maturing \
                - amount(row, "early_repayments")
            if row["planned_balance"]:
                change = amount(row, "planned_balance") - balances[item]
            balances[item] += change
            self.assertGreaterEqual(balances[item], 0, (item, month))
            flows[month] += -change if item in ASSETS else change
        for row in rows("reserve_plan.csv"):
            flows[int(row["month"])] += amount(row, "redemptions", "sales") \
                - amount(row, "purchases")
        for month in range(1, 37):
            cash += flows[month]
            self.assertGreater(cash, 0, month)


if __name__ == "__main__":
    unittest.main()
