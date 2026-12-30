"""Tests for tests/prototype/deposits.py: the term deposits of step 2 of CALC-03."""

from __future__ import annotations

import csv
import io
import random
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests/prototype"))

import balances  # noqa: E402
from deposits import Plan, term_deposits  # noqa: E402

CENT = Decimal("0.01")


def plan(new: object, maturities: object, planned: object, renewal: object) -> Plan:
    return Plan(*(Decimal(str(value)) for value in (new, maturities, planned, renewal)))


def household(renewal: str | None = None) -> tuple[Decimal, list[Plan]]:
    """The household deposits of the synthetic bank, at the estimated renewal by default."""
    def rows(name: str) -> list[dict[str, str]]:
        return [row for row in csv.DictReader(io.StringIO((balances.BANK / name).read_text(
            encoding="utf-8"))) if row["item"] == "household_deposits"]
    months = [plan(row["new_term_deposits"], row["maturities"], row["planned_renewal_rate"],
                   renewal or row["estimated_renewal_rate"]) for row in rows("item_plan.csv")]
    return Decimal(rows("balance_items.csv")[0]["opening_term_deposits"]), months


class TermDepositsTest(unittest.TestCase):
    def test_the_example_of_the_contract(self) -> None:
        months = term_deposits(Decimal(100), [plan(100, 100, 1, "0.6")] * 3)
        self.assertEqual([month.balance for month in months],
                         [Decimal(60), Decimal(36), Decimal("21.6")])
        self.assertEqual([month.maturities for month in months], [100, 60, 36])

    def test_the_opening_stock_falls_due_first(self) -> None:
        # Month 2 is still the opening stock; month 3 is what month 1 renewed, 30 of 50.
        months = term_deposits(Decimal(100), [plan(50, 50, 1, "0.6")] * 3)
        self.assertEqual([month.maturities for month in months], [50, 50, 30])
        self.assertEqual([month.balance for month in months], [80, 60, 48])

    def test_the_planned_renewal_gives_back_the_plan(self) -> None:
        opening, months = household("0.86")
        held = opening
        for month, result in zip(months, term_deposits(opening, months), strict=True):
            held += month.new - month.maturities
            self.assertEqual((result.maturities, result.renewal_change, result.balance),
                             (month.maturities, 0, held))

    def test_the_synthetic_bank_loses_each_deposit_once(self) -> None:
        opening, months = household()
        results = term_deposits(opening, months)
        planned = opening + sum(month.new - month.maturities for month in months)
        lost = planned - results[-1].balance
        # With the planned maturities in full the loss was 4.4 million a month, 158.4 in all.
        self.assertEqual(round(lost / 1_000_000, 1), Decimal("125.2"))
        self.assertLess(lost, Decimal("158.4") * 1_000_000)

    def test_the_term_deposits_never_fall_below_zero(self) -> None:
        source = random.Random(89)
        for _ in range(2000):
            opening = held = Decimal(source.randint(0, 100))
            months = []
            for _ in range(36):
                due = Decimal(source.randint(0, int(held)))
                rate = Decimal(source.randint(0, 10)) / 10
                new = due * rate + source.randint(0, 20)
                months.append(Plan(new, due, rate, Decimal(source.randint(0, 10)) / 10))
                held += new - due
            before = opening
            for result in term_deposits(opening, months):
                self.assertGreaterEqual(result.balance, -CENT)
                self.assertLessEqual(result.maturities, before + CENT)
                before = result.balance


if __name__ == "__main__":
    unittest.main()
