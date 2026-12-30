#!/usr/bin/env python3
"""Write the synthetic bank: one file for every dataset of the core engine.

Every figure is invented here, with round numbers, and describes no real
institution. The files in tests/datasets/synthetic-bank/ are the output of this
script, and tests/test_synthetic_bank.py fails when they differ from it.

The figures are chosen, not calculated: the script projects nothing. Amounts are
written in millions below and stored in euro, rounded to the thousand.

Example:
    python tests/datasets/make_synthetic_bank.py
"""

from __future__ import annotations

import csv
import io
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "synthetic-bank"
CONTRACT = FOLDER.parents[2] / "docs/methodology/data-contract.json"
MONTHS = range(1, 37)
Row = Mapping[str, object]

BORROWERS = ("household_loans", "corporate_loans", "other_financial_corporations_loans",
             "government_loans", "credit_institution_loans")
CUSTOMER_DEPOSITS = ("household_deposits", "corporate_deposits", "government_deposits",
                     "other_financial_corporations_deposits")
ROLLED = ("repo_funding", "central_bank_repo", "central_bank_deposits", "interbank_funding",
          "short_term_unsecured_debt", "short_term_secured_debt")
CHANNELS = ("additional_tier_1", "tier_2", "other_subordinated_debt", "senior_non_preferred",
            "senior_holdco", "senior_preferred", "covered_bonds", "asset_backed_securities",
            "other_secured_debt")
SECURED = CHANNELS[6:]
CLASSES = ("LEVEL 1", "LEVEL 1 COVERED BONDS", "LEVEL 2A", "LEVEL 2B", "NOT HQLA")
SCENARIOS = ("Base", "Idiosincratico", "Sistemico", "Combinato", "Personalizzato")


def million(value: float) -> int:
    """An amount in millions, in euro and rounded to the thousand."""
    return round(value * 1000) * 1000


def plan_settings() -> Iterable[Row]:
    yield {
        "plan_id": "synthetic-bank", "reference_date": "2027-12-31",
        "reporting_currency": "EUR", "amount_step": 1000, "monthly_tolerance": 1,
        "cash_flow_mode": "LIQUIDITY ONLY", "reserve_horizon_days": 30,
        "target_reserve": million(1100), "repo_return_months": 12, "inflow_cap": 0.75,
        "daily_absorption": million(9), "other_encumbered_assets": million(930),
        "floating_loan_share": 0.45, "asset_duration": 2.6, "funding_duration": 1.9,
        "liquidity_premium": 0.004, "tax_rate": 0.3, "trea": million(4600), "rwa_density": 0.5,
        "eligible_resources": million(1420), "mrel_trea_target": 0.235, "cet1": million(640),
        "cet1_target": 0.105, "leverage_adjustment": million(410), "mrel_leverage_target": 0.06,
    }


# Gross carrying amount, loss allowance, annual charge and reversal rates, stable funding factor.
LOANS = {
    "household_loans": (4200, 60, 0.006, 0.0015, 0.65),
    "corporate_loans": (3100, 95, 0.009, 0.002, 0.7),
    "other_financial_corporations_loans": (250, 2, 0.003, 0.0005, 0.5),
    "government_loans": (150, 0.5, 0.0005, 0, 0.3),
    "credit_institution_loans": (180, 0.2, 0.0002, 0, 0.15),
    "central_bank_loans": (0, 0, 0, 0, 0),
    "reverse_repo_loans": (220, 0, 0, 0, 0.1),
}
# Opening undrawn lines, their outflow rate and their stable funding factor.
UNDRAWN = {
    "household_loans": (180, 0.05, 0.05), "corporate_loans": (620, 0.1, 0.05),
    "other_financial_corporations_loans": (40, 0.4, 0.05), "government_loans": (10, 0.1, 0.05),
    "credit_institution_loans": (0, 0.4, 0.05),
}
# Opening balance and stable funding factor of the other items.
OTHER_ITEMS = {
    "cash": (400, 0), "derivative_assets": (45, 1), "other_securities": (320, 0.5),
    "equity_instruments": (30, 0.85), "other_assets": (260, 1), "derivative_liabilities": (50, 0),
    "other_liabilities": (210, 0), "equity": (737.3, 1),
}
# Opening balance, stable funding factor and 30-day outflow rate of each funding item.
FUNDING = {
    "household_deposits": (4700, 0.92, 0.1), "corporate_deposits": (1700, 0.5, 0.4),
    "government_deposits": (160, 0.5, 0.4),
    "other_financial_corporations_deposits": (240, 0.1, 1), "repo_funding": (300, 0, 0.25),
    "central_bank_repo": (150, 0.5, 0), "central_bank_deposits": (0, 0, 1),
    "interbank_funding": (350, 0.05, 1), "short_term_unsecured_debt": (120, 0.2, 1),
    "short_term_secured_debt": (0, 0.2, 1), "additional_tier_1": (100, 1, 1),
    "tier_2": (180, 1, 1), "other_subordinated_debt": (0, 1, 1),
    "senior_non_preferred": (300, 0.95, 1), "senior_holdco": (0, 1, 1),
    "senior_preferred": (550, 0.85, 1), "covered_bonds": (650, 0.9, 1),
    "asset_backed_securities": (0, 1, 1), "other_secured_debt": (0, 1, 1),
}
# Guaranteed share, and outflow rate of the guaranteed part.
GUARANTEED = {
    "household_deposits": (0.72, 0.05), "corporate_deposits": (0.18, 0.2),
    "government_deposits": (0, 0.2), "other_financial_corporations_deposits": (0, 1),
    "interbank_funding": (0, 1), "central_bank_deposits": (0, 1),
}
BETAS = {"household_deposits": 0.25, "corporate_deposits": 0.45, "government_deposits": 0.4,
         "other_financial_corporations_deposits": 0.8}


def balance_items() -> Iterable[Row]:
    for item, (gross, allowance, charge, reversal, factor) in LOANS.items():
        row = {"item": item, "opening_gross_carrying_amount": million(gross),
               "opening_loss_allowance": million(allowance), "annual_charge_rate": charge,
               "annual_reversal_rate": reversal, "stable_funding_factor": factor}
        if item in UNDRAWN:
            lines, outflow, lines_factor = UNDRAWN[item]
            row |= {"opening_undrawn_lines": million(lines), "undrawn_outflow_rate": outflow,
                    "undrawn_stable_funding_factor": lines_factor}
        yield row
    for item, (balance, factor) in OTHER_ITEMS.items():
        yield {"item": item, "opening_balance": million(balance),
               "stable_funding_factor": factor}
    for item, (balance, factor, outflow) in FUNDING.items():
        row = {"item": item, "opening_balance": million(balance),
               "stable_funding_factor": factor, "outflow_rate": outflow}
        if item in GUARANTEED:
            row["guaranteed_share"], row["guaranteed_outflow_rate"] = GUARANTEED[item]
        if item == "other_financial_corporations_deposits":
            row |= {"operational_share": 0.15, "operational_outflow_rate": 0.25}
        if item in ("repo_funding", "central_bank_repo"):
            row["collateral_is_hqla"] = "true" if item == "repo_funding" else "false"
        if item in BETAS:
            row["rate_beta"] = BETAS[item]
            row["opening_term_deposits"] = million(TERM_DEPOSITS[item])
        if item in MATURITIES:
            row["maturities_after_plan"] = million(MATURITIES[item])
        yield row


# Monthly maturities. Those of long-term debt come from the securities.
MATURITIES: dict[str, float] = {
    "household_loans": 38, "corporate_loans": 90, "other_financial_corporations_loans": 12,
    "government_loans": 2, "credit_institution_loans": 60, "central_bank_loans": 0,
    "reverse_repo_loans": 100, "other_securities": 6, "household_deposits": 110,
    "corporate_deposits": 45, "government_deposits": 5,
    "other_financial_corporations_deposits": 20, "repo_funding": 160, "central_bank_repo": 0,
    "central_bank_deposits": 0, "interbank_funding": 95, "short_term_unsecured_debt": 30,
    "short_term_secured_debt": 0,
}
# Monthly new business, before the season of the month.
NEW_BUSINESS: dict[str, float] = {
    "household_loans": 58, "corporate_loans": 112, "other_financial_corporations_loans": 13,
    "government_loans": 2, "credit_institution_loans": 60, "central_bank_loans": 0,
    "reverse_repo_loans": 100, "other_securities": 6, "equity_instruments": 0,
    "household_deposits": 124, "corporate_deposits": 52, "government_deposits": 5.5,
    "other_financial_corporations_deposits": 20.5,
}
EARLY_REPAYMENTS: dict[str, float] = {
    "household_loans": 9, "corporate_loans": 11, "other_financial_corporations_loans": 0.5,
}
WRITE_OFFS: dict[str, float] = {"household_loans": 0.9, "corporate_loans": 1.2}
# Issuance of the plan, by channel and month.
ISSUANCE = {("senior_preferred", 9): 250.0, ("covered_bonds", 14): 300.0,
            ("senior_non_preferred", 20): 200.0, ("tier_2", 23): 100.0,
            ("covered_bonds", 29): 350.0, ("senior_preferred", 33): 200.0}
RETAINED = {("covered_bonds", 6): 150.0}
# Annual rates at month 1, which rise by a hundredth of a point every quarter.
RATES = {
    "household_loans": 0.041, "corporate_loans": 0.046,
    "other_financial_corporations_loans": 0.039, "government_loans": 0.031,
    "credit_institution_loans": 0.027, "central_bank_loans": 0.02, "household_deposits": 0.009,
    "corporate_deposits": 0.016, "government_deposits": 0.017,
    "other_financial_corporations_deposits": 0.023, "repo_funding": 0.0225,
    "central_bank_repo": 0.0215, "central_bank_deposits": 0.0215, "interbank_funding": 0.024,
    "short_term_unsecured_debt": 0.027, "short_term_secured_debt": 0.025,
}
# The part of the opening balance with a maturity date.
TERM_DEPOSITS = {"household_deposits": 1300, "corporate_deposits": 400, "government_deposits": 40,
                 "other_financial_corporations_deposits": 120}
RENEWALS = {"household_deposits": (0.86, 0.82), "corporate_deposits": (0.8, 0.72),
            "government_deposits": (0.9, 0.9),
            "other_financial_corporations_deposits": (0.7, 0.6)}


def planned_balance(item: str, month: int) -> float:
    """The balance that the bank renews to: slow changes, and the exit from the programme."""
    if item == "central_bank_repo":
        return 150 if month < 12 else 75 if month < 24 else 0
    opening = FUNDING[item][0]
    drift = {"repo_funding": 1.0, "interbank_funding": -1.5, "short_term_unsecured_debt": 0.5}
    return opening + drift.get(item, 0) * month


def item_plan() -> Iterable[Row]:
    items = [*LOANS, *(item for item in OTHER_ITEMS if item != "cash"), *FUNDING]
    for item in items:
        for month in MONTHS:
            yield {"item": item, "month": month, **movements(item, month),
                   **other_plan(item, month)}


def movements(item: str, month: int) -> dict[str, object]:
    """New business, maturities, early repayments and write-offs of an item in a month."""
    row: dict[str, object] = {}
    season = {12: 1.1, 1: 0.9, 8: 0.85}.get((month - 1) % 12 + 1, 1)
    if item in ROLLED:
        row["planned_balance"] = million(planned_balance(item, month))
    if item in NEW_BUSINESS:
        row["new_business"] = million(NEW_BUSINESS[item] * season)
        if item in CUSTOMER_DEPOSITS:
            # The term deposits stay level, unless the month takes less than what falls due.
            row["new_term_deposits"] = million(min(NEW_BUSINESS[item] * season,
                                                   MATURITIES[item]))
        row["early_repayments"] = million(EARLY_REPAYMENTS.get(item, 0))
    if item in CHANNELS:
        row["new_business"] = million(ISSUANCE.get((item, month), 0))
    if item in CUSTOMER_DEPOSITS and (month - 1) % 12 == 7:
        # Sight deposits fall in the summer.
        row["early_repayments"] = million(FUNDING[item][0] * 0.002)
    if item in MATURITIES:
        # The central bank programme falls due in the two months in which the plan reduces it.
        due = 75 if item == "central_bank_repo" and month in (12, 24) else MATURITIES[item]
        row["maturities"] = million(due)
    if item in LOANS:
        row["write_offs"] = million(WRITE_OFFS.get(item, 0))
    return row


def other_plan(item: str, month: int) -> dict[str, object]:
    """Cash and non-cash changes, retained issuance, rates and renewals."""
    row: dict[str, object] = {}
    if item == "equity":
        row = {"new_business": million(30 if month == 18 else 0),
               "cash_changes": million(-25 if month % 12 == 5 else 0)}
    if item in ("derivative_assets", "derivative_liabilities"):
        # The payments settle most of the change of value.
        up = 1 if month % 2 else -1
        row = {"cash_changes": million(-0.4 * up), "non_cash_result": million(0.5 * up),
               "non_cash_equity": 0}
    if item in ("other_assets", "other_liabilities"):
        row = {"cash_changes": million(1.6 if item == "other_assets" else 0.3),
               "non_cash_result": million(-1.5 if item == "other_assets" else 0.2),
               "non_cash_equity": 0}
    if item in ("other_securities", "equity_instruments"):
        row = {"non_cash_result": 0, "non_cash_equity": million(0.1 if month % 3 == 0 else 0)}
    if item in SECURED:
        row["retained_issuance"] = million(RETAINED.get((item, month), 0))
    if item in RATES:
        row["annual_rate"] = round(RATES[item] + 0.0001 * ((month - 1) // 3), 6)
    if item in RENEWALS:
        row["planned_renewal_rate"], row["estimated_renewal_rate"] = RENEWALS[item]
    return row


def debt_securities() -> Iterable[Row]:
    columns = ("security_id", "item", "carrying_amount", "issue_date", "maturity_date",
               "first_call_date", "annual_cost", "mrel_eligible", "early_repayment_month")
    for security_id, item, amount, *rest in (
            ("BOND-01", "additional_tier_1", 100, "2025-05-14", "", "2031-05-14", 0.0675, "true"),
            ("BOND-02", "tier_2", 80, "2024-12-10", "2034-12-10", "2029-12-10", 0.051, "true",
             24),
            ("BOND-03", "tier_2", 100, "2023-03-22", "2033-03-22", "", 0.0485, "true"),
            ("BOND-04", "senior_non_preferred", 200, "2024-08-28", "2029-08-28", "", 0.042,
             "true"),
            ("BOND-05", "senior_non_preferred", 100, "2027-02-17", "2032-02-17", "2031-02-17",
             0.0435, "true"),
            ("BOND-06", "senior_preferred", 250, "2023-09-20", "2028-09-20", "", 0.036, "true"),
            ("BOND-07", "senior_preferred", 200, "2026-06-16", "2030-10-16", "", 0.0345, "true"),
            ("BOND-08", "senior_preferred", 100, "2027-04-08", "2031-01-15", "", 0.031,
             "false"),
            ("BOND-09", "covered_bonds", 300, "2022-02-24", "2029-02-24", "", 0.0215, "false"),
            ("BOND-10", "covered_bonds", 350, "2025-06-05", "2032-06-05", "", 0.0295, "false")):
        yield dict(zip(columns, (security_id, item, million(amount), *rest), strict=False))


# Carrying amount, days to cash, haircut of the buffer, stable funding factor; then market
# value, pledged part, management haircut, and purchases and redemptions of each quarter.
RESERVE = {
    "LEVEL 1": ((1000, 2, 0, 0.05), (985, 210, 0.03, 40, 36)),
    "LEVEL 1 COVERED BONDS": ((200, 5, 0.07, 0.07), (198, 40, 0.08, 6, 6)),
    "LEVEL 2A": ((150, 7, 0.15, 0.15), (149, 0, 0.16, 4, 4)),
    "LEVEL 2B": ((50, 15, 0.5, 0.5), (48.5, 0, 0.3, 0, 1)),
    "NOT HQLA": ((100, 45, 1, 0.5), (97, 60, 0.35, 0, 2)),
}


def reserve_classes() -> Iterable[Row]:
    for asset_class, ((carrying, days, haircut, factor), _) in RESERVE.items():
        yield {"asset_class": asset_class, "opening_carrying_amount": million(carrying),
               "days_to_cash": days, "buffer_haircut": haircut, "stable_funding_factor": factor}


def reserve_plan() -> Iterable[Row]:
    for asset_class, (_, (value, pledged, haircut, bought, redeemed)) in RESERVE.items():
        for month in range(37):
            row: dict[str, object] = {
                "asset_class": asset_class, "month": month,
                "pledged_market_value": million(pledged if month < 24 else pledged * 0.7),
                "eligible": "true", "haircut": haircut}
            if month:
                quarter = month % 3 == 0
                buys, falls_due = (bought, redeemed) if quarter else (0, 0)
                sold = 15 if (asset_class, month) == ("LEVEL 1", 16) else 0
                moved = {("LEVEL 2B", 10): -5, ("NOT HQLA", 10): 5}.get((asset_class, month), 0)
                change = 0.2 if quarter and asset_class == "LEVEL 1" else 0
                value += buys - falls_due - sold + moved + change
                row |= {"purchases": million(buys), "redemptions": million(falls_due),
                        "sales": million(sold), "transfers_market_value": million(moved),
                        "transfers_carrying_amount": million(moved * 1.02),
                        "carrying_amount_result": million(-0.1 if sold else 0),
                        "carrying_amount_equity": million(change)}
            row["market_value"] = million(value)
            yield row


def month_plan() -> Iterable[Row]:
    for month in range(37):
        row: dict[str, object] = {
            "month": month, "cash_outside_reserve": million(68 + 0.2 * month),
            "central_bank_programmes": million(planned_balance("central_bank_repo", month))}
        if month:
            row |= {"other_outflows_30_days": million(55), "inflows_30_days": million(290),
                    "top_10_share": round(0.21 + 0.0005 * month, 4),
                    "other_interest_income": million(3.4), "other_interest_expense": million(0.6),
                    "other_net_income": million(5.5), "operating_costs": million(16)}
        yield row


def credit_line_plan() -> Iterable[Row]:
    # New lines, lines opened again, drawings and lines closed in a month.
    lines: dict[str, tuple[float, ...]] = {
        "household_loans": (5, 2, 6, 1), "corporate_loans": (22, 14, 30, 5),
        "other_financial_corporations_loans": (1, 0.5, 1, 0.5), "government_loans": (0, 0, 0.1, 0),
        "credit_institution_loans": (0, 0, 0, 0)}
    for item in BORROWERS:
        new, reopened, drawn, closed = lines[item]
        for month in MONTHS:
            yield {"item": item, "month": month, "new_lines": million(new),
                   "reopened_lines": million(reopened), "drawings": million(drawn),
                   "closed_lines": million(closed)}


def transfers() -> Iterable[Row]:
    yield {"transfer_id": "MOVE-01", "month": 7, "from_item": "equity_instruments",
           "to_item": "other_assets", "amount": million(4)}


def channels() -> Iterable[Row]:
    # Ceiling, past maximum, windows, largest ticket, market, share of it, cost, maturity,
    # years to the first call and eligible share of the channels that the bank uses.
    used: dict[str, tuple[object, ...]] = {
        "tier_2": (120, 100, 2, 100, 9000, 0.02, 0.053, 10, 5, 1),
        "senior_non_preferred": (250, 200, 2, 200, 14000, 0.02, 0.044, 6, 5, 1),
        "senior_preferred": (350, 300, 3, 250, 30000, 0.015, 0.0365, 5, "", 0.8),
        "covered_bonds": (400, 350, 3, 350, 25000, 0.02, 0.03, 7, "", 0),
    }
    for channel in CHANNELS:
        for year in (1, 2, 3):
            row: dict[str, object] = {"channel": channel, "plan_year": year,
                                      "enabled": "true" if channel in used else "false"}
            if channel in used:
                (ceiling, past, windows, ticket, size, share, cost, maturity, call,
                 eligible) = used[channel]
                row |= {"annual_ceiling": million(float(str(ceiling))),
                        "past_issuance_maximum": million(float(str(past))),
                        "issuance_windows": windows, "largest_ticket": million(float(str(ticket))),
                        "market_size": million(float(str(size))), "market_share": share,
                        "annual_cost": cost, "original_maturity_years": maturity,
                        "first_call_years": call, "mrel_eligible_share": eligible}
            yield row


def investor_shares() -> Iterable[Row]:
    shares = {"BANKS": 0.3, "FUNDS": 0.4, "INSURERS": 0.2, "OTHER": 0.1}
    for channel in CHANNELS:
        for investor, share in shares.items():
            yield {"channel": channel, "investor_type": investor, "share": share}


def collateral_pools() -> Iterable[Row]:
    # Free assets, haircut, overcollateralisation, and use and haircut of a retained issue.
    for pool, amount, haircut, extra, eligible, retained in (
            ("COVER POOL", 1150, 0.12, 0.1, "true", 0.1),
            ("SECURITISATION", 400, 0.2, 0.15, "true", 0.18),
            ("OTHER", 260, 0.35, 0, "false", 0)):
        yield {"pool": pool, "available_amount": million(amount), "haircut": haircut,
               "overcollateralisation": extra, "retained_eligible": eligible,
               "retained_haircut": retained}


# One value for each scenario, in the order of SCENARIOS.
FACTORS: dict[str, Sequence[object]] = {
    "acute_months": (1, 3, 6, 9, 4), "extra_haircut": (0, 0.02, 0.06, 0.08, 0.05),
    "rate_shock": (0, 25, 150, 200, 100), "downgrade_notches": (0, 2, 1, 3, 1),
    "margin_per_notch": tuple(map(million, (0, 6, 6, 8, 6))),
    "deposit_premium": (0, 30, 40, 70, 35), "repo_spread": (0, 25, 60, 90, 50),
    "extra_daily_absorption": tuple(map(million, (0, 3, 4, 7, 3.5))),
    "actions_enabled": ("false", "true", "true", "true", "true"),
    "delayed_intraday_receipts": (0, 0.2, 0.15, 0.35, 0.2),
    "blocked_currency_receipts": (0, 0.1, 0.25, 0.4, 0.2),
    "conversion_haircut": (0, 0.01, 0.03, 0.05, 0.02),
}


def scenarios() -> Iterable[Row]:
    for index, scenario in enumerate(SCENARIOS):
        yield {"scenario_id": scenario, **{name: values[index]
                                           for name, values in FACTORS.items()}}


def scenario_items() -> Iterable[Row]:
    severity = (0, 0.8, 0.6, 1, 0.5)
    run_off = {"household_deposits": 0.08, "corporate_deposits": 0.18, "government_deposits": 0.1,
               "other_financial_corporations_deposits": 0.35}
    lost = {"household_deposits": 0.2, "corporate_deposits": 0.35, "government_deposits": 0.2,
            "other_financial_corporations_deposits": 0.7, "repo_funding": 0.25,
            "central_bank_repo": 0, "central_bank_deposits": 0, "interbank_funding": 0.8,
            "short_term_unsecured_debt": 1, "short_term_secured_debt": 0.5}
    drawings = {"corporate_loans": 90, "household_loans": 12,
                "other_financial_corporations_loans": 10}
    for scenario, weight in zip(SCENARIOS, severity, strict=True):
        for item, share in lost.items():
            row: dict[str, object] = {"scenario_id": scenario, "item": item,
                                      "renewal_rate": round(1 - share * weight, 4)}
            if item in run_off:
                row["run_off_rate"] = round(run_off[item] * weight, 4)
            yield row
        for item in BORROWERS:
            yield {"scenario_id": scenario, "item": item,
                   "extra_drawings": million(drawings.get(item, 0) * weight)}


def scenario_channels() -> Iterable[Row]:
    # Months of closure, access after it, cut of the collateral, and spread, by scenario.
    unsecured = ((0, 1, 0, 0), (6, 0.6, 0, 180), (9, 0.7, 0, 140), (15, 0.4, 0, 320),
                 (6, 0.6, 0, 150))
    secured = ((0, 1, 0, 0), (2, 0.8, 0.05, 50), (4, 0.8, 0.15, 70), (6, 0.6, 0.2, 130),
               (3, 0.75, 0.1, 60))
    for index, scenario in enumerate(SCENARIOS):
        for channel in CHANNELS:
            closure, access, cut, spread = (secured if channel in SECURED else unsecured)[index]
            yield {"scenario_id": scenario, "channel": channel, "closure_months": closure,
                   "access_after_reopening": access, "capacity_cut": cut, "spread": spread}


def actions() -> Iterable[Row]:
    yield {"action": "ADDITIONAL REPO", "item": "repo_funding", "enabled": "true",
           "start_month": 2, "amount": million(180), "realisation_rate": 0.85,
           "maturity_months": 12, "renewed": "false", "annual_cost": 0.029, "outflow_rate": 1,
           "collateral_source": "OTHER", "collateral_is_hqla": "false"}
    yield {"action": "CENTRAL BANK FUNDING", "item": "central_bank_repo", "enabled": "true",
           "start_month": 1, "amount": million(120), "realisation_rate": 0.95,
           "maturity_months": 12, "renewed": "true", "annual_cost": 0.0265, "outflow_rate": 0,
           "collateral_source": "RESERVE", "asset_class": "LEVEL 2A",
           "collateral_is_hqla": "true"}
    yield {"action": "TERM DEPOSITS", "item": "household_deposits", "enabled": "true",
           "start_month": 3, "amount": million(150), "realisation_rate": 0.6,
           "maturity_months": 36, "renewed": "false", "annual_cost": 0.031, "outflow_rate": 0.1}
    yield {"action": "INSTITUTIONAL LOAN", "item": "interbank_funding", "enabled": "false",
           "start_month": 4, "amount": million(100), "realisation_rate": 0.5,
           "maturity_months": 12, "renewed": "false", "annual_cost": 0.034, "outflow_rate": 1}


def limits() -> Iterable[Row]:
    for indicator, unit, direction, limit, warning in (
            ("LCR", "RATIO", "MINIMUM", 1.1, 1.2), ("NSFR", "RATIO", "MINIMUM", 1.04, 1.09),
            ("SURVIVAL DAYS", "DAYS", "MINIMUM", 40, 60),
            ("LOAN TO DEPOSIT", "RATIO", "MAXIMUM", 1.25, 1.18),
            ("WHOLESALE SHARE", "RATIO", "MAXIMUM", 0.4, 0.36),
            ("ENCUMBRANCE", "RATIO", "MAXIMUM", 0.3, 0.26),
            ("TOP 10 DEPOSITORS", "RATIO", "MAXIMUM", 0.12, 0.09),
            ("MREL ON TREA MARGIN", "RATIO", "MINIMUM", 0.01, 0.025),
            ("LIQUIDITY RESERVE", "AMOUNT", "MINIMUM", million(1100), million(1250)),
            ("FUNDING COST", "RATE", "MAXIMUM", 0.032, 0.028)):
        yield {"indicator": indicator, "unit": unit, "direction": direction, "limit": limit,
               "warning": warning}


def aggregates() -> Iterable[Row]:
    groups = {
        "customer_loans": BORROWERS[:4],
        "money_market_assets": ("reverse_repo_loans", "credit_institution_loans",
                                "central_bank_loans"),
        "customer_deposits": CUSTOMER_DEPOSITS[:3],
        "central_bank_funding": ("central_bank_repo", "central_bank_deposits"),
        "short_term_debt": ("short_term_unsecured_debt", "short_term_secured_debt"),
        "long_term_unsecured_debt": CHANNELS[:6], "long_term_secured_debt": SECURED,
    }
    for aggregate, items in groups.items():
        for item in items:
            yield {"aggregate": aggregate, "item": item}


TABLES = (plan_settings, balance_items, item_plan, debt_securities, reserve_classes,
          reserve_plan, month_plan, credit_line_plan, transfers, channels, investor_shares,
          collateral_pools, scenarios, scenario_items, scenario_channels, actions, limits,
          aggregates)


def table_text(rows: Iterable[Row], columns: Sequence[str]) -> str:
    """The rows as delimited text; a value of a row with no column is an error."""
    out = io.StringIO()
    writer = csv.DictWriter(out, columns, restval="", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def files() -> dict[str, str]:
    """The name and the text of every file, with the columns in the order of the contract."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    columns = {dataset["source"]: [field["name"] for field in dataset["fields"]]
               for dataset in contract["datasets"]}
    names = {table: f"{table.__name__}.csv" for table in TABLES}
    return {name: table_text(table(), columns[name]) for table, name in names.items()}


def main() -> int:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, text in files().items():
        (FOLDER / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(TABLES)} files written to {FOLDER.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
