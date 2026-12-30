# 🧪 Python prototype

`balances.py` calculates the monthly balances and the liquidity of a bank over
36 months, from [`CALC-02`](../../docs/methodology/CALCULATION_CONTRACTS.md#balance-projection).
It shows whether the contract can be calculated, before the VBA engine is
written. It is not the product, and it certifies no number: the contract rules,
and a gap found here is corrected there first.

```
python tests/prototype/balances.py
python tests/prototype/balances.py --stress tests/prototype/stress.csv
```

The first command prints one row per month for the
[synthetic bank](../../docs/methodology/DATA_CONTRACT.md#synthetic-data), then
the lowest net liquidity reserve with its month. The second adds the movements
of `stress.csv` to the plan: deposits that leave, less interbank and short-term
funding, more drawings on credit lines, and one issue that is not placed. Its
figures are invented, and it is one example, not one of the five scenarios.
`--folder` reads another folder with the files of the
[data contract](../../docs/methodology/DATA_CONTRACT.md). It needs Python and
no package. The results are printed and never committed.

## Columns

| Column | Quantity of `CALC-02` |
| --- | --- |
| Loans, Securities, Other, Cash | Closing balances of the assets, in groups; their sum is the total assets |
| Funding, Equity | Closing balances of the liabilities, and of equity before the result |
| Cash pos. | Cash position. It can be negative; *Cash* cannot |
| Capacity | Available counterbalancing capacity |
| Reserve | Net liquidity reserve |
| Uncovered | Cash shortfall: a need that no funding covers |

## Rules of the contract

| Step | In the prototype | Where, or why not |
| --- | --- | --- |
| 1 | Yes | `opening` |
| 2 | Yes | `can_mature`, `closing` |
| 3 | Yes | `item_movements` |
| 4 | In part | `placed`, `add_transfer`. The issuance of the plan is placed in full, unless its channel is disabled: the ceilings are those of `CALC-04`, and come with [#77](https://github.com/danielep71/K-FUNDING-PLAN/issues/77). Retained issuance changes no balance, so it is not read |
| 5, 6 | Yes | `loan_step`. A recovery on a loan already written off is part of the result, which is missing |
| 7 | Yes | `add_transfer`, `equity_movements` |
| 8 | Yes | `next_month` |
| 9, 10 | Yes | `next_month`, `Month.cash_shortfall` |
| 11 | In part | `equity_movements` uses the parts already on the balance sheet. The economic cash flow needs the result, which comes with [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) and [#51](https://github.com/danielep71/K-FUNDING-PLAN/issues/51) |
| 12 | In part | `LIQUIDITY ONLY`. `SIMPLIFIED` gives `INCOMPLETE DATA`, because the result is missing, and `INTEGRATED` is refused, as the contract says |
| 13 | In part | `equity_movements`, without a result. The result status is always `NOT AVAILABLE` |
| 14 | No | The actions come with [#77](https://github.com/danielep71/K-FUNDING-PLAN/issues/77). Every figure is before them |
| 15 | Yes | `Month.balance_difference` |
| 16 | No | An aggregate is a sum for the reports, and no step here reads one |
| 17 | Yes | `reserve_classes`, `Month.capacity` |
| 18 | Yes | `Month.net_reserve` |
| 19 | Yes | `reserve_changes` |
| 20 | Yes | `check`, in every month |

Before step 1 the program checks the files with the
[reference validator](../../docs/methodology/DATA_CONTRACT.md#reference-validator)
and applies the import rules `DV-02` to `DV-06`, `DV-09`, `DV-12` and `DV-13`.
`DV-07`, `DV-08`, `DV-10` and `DV-11` concern inputs that it does not read yet.

It works with `Decimal` and compares every bound exactly, without the tolerance
that the contract gives to the same comparisons in `Double`.

## Term deposits under stress

`deposits.py` calculates step 2 of `CALC-03` for one deposit item: a term deposit
that is not renewed leaves once. `tests/test_prototype_deposits.py` holds the
example of the contract. `balances.py` does not call it yet: the scenarios come
with [#77](https://github.com/danielep71/K-FUNDING-PLAN/issues/77).

## One month by hand

Month 1 of the synthetic bank, in millions of euro and without the program.
`tests/test_prototype.py` compares the program with these figures.

**Loans.** Net impairment is the opening balance × (charge rate − reversal rate)
/ 12. The flows are new business − maturities − early repayments.

| Item | Opening, net | Net impairment | Flows | Closing |
| --- | ---: | ---: | ---: | ---: |
| `household_loans` | 4,200 − 60 = 4,140 | 4,140 × 0.0045 / 12 = 1.552500 | 52.2 − 38 − 9 = 5.2 | 4,143.647500 |
| `corporate_loans` | 3,100 − 95 = 3,005 | 3,005 × 0.007 / 12 = 1.752917 | 100.8 − 90 − 11 = −0.2 | 3,003.047083 |
| `other_financial_corporations_loans` | 250 − 2 = 248 | 248 × 0.0025 / 12 = 0.051667 | 11.7 − 12 − 0.5 = −0.8 | 247.148333 |
| `government_loans` | 150 − 0.5 = 149.5 | 149.5 × 0.0005 / 12 = 0.006229 | 1.8 − 2 = −0.2 | 149.293771 |
| `credit_institution_loans` | 180 − 0.2 = 179.8 | 179.8 × 0.0002 / 12 = 0.002997 | 54 − 60 = −6 | 173.797003 |
| `reverse_repo_loans` | 220 | 0 | 90 − 100 = −10 | 210.000000 |
| Total | 7,942.3 | 3.366309 | −12.0 | 7,926.933691 |

**Cash.** An asset that falls brings cash, and a liability that falls takes it.

| Line | Cash effect |
| --- | ---: |
| Loans | 12.0 |
| `other_securities`: 6 redeemed, 5.4 bought | 0.6 |
| Derivatives: 0.4 collected on the assets, 0.4 paid on the liabilities | 0.0 |
| `other_assets`: 1.6 paid | −1.6 |
| `other_liabilities`: 0.3 collected | 0.3 |
| Deposits: 1.6 + 1.8 − 0.05 − 1.55 | 1.8 |
| Repo 1, interbank −1.5, short-term debt 0.5, to their planned balances | 0.0 |
| Net cash flow | 13.1 |

The cash position is 400 + 13.1 = 413.1.

**Equity.** 737.3 − 3.366309 of net impairment + 0.5 on the derivative assets
− 0.5 on the derivative liabilities − 1.5 of depreciation − 0.2 of accrued
expenses = 732.233691.

**Reserve.** Free market value × (1 − haircut) of each class:
775 × 0.97 + 158 × 0.92 + 149 × 0.84 + 48.5 × 0.7 = 751.75 + 145.36 + 125.16 +
33.95 = 1,056.22. The class `NOT HQLA` needs 45 days, more than the 30 of the
horizon, so it counts zero. The net liquidity reserve is 413.1 − 68.2 of cash
outside the reserve + 1,056.22 = 1,401.12.
