# 🧪 Python prototype

The prototype calculates the funding plan of a bank over 36 months, from the
[calculation contracts](../../docs/methodology/CALCULATION_CONTRACTS.md)
`CALC-02` to `CALC-11`. It shows whether the contracts can be calculated, before
the VBA engine is written. It is not the product, and it certifies no number: the
contracts rule, and a gap found here is corrected there first.

```
python tests/prototype/engine.py
python tests/prototype/engine.py --scenario Combinato
```

The first command runs the five scenarios of the
[synthetic bank](../../docs/methodology/DATA_CONTRACT.md#synthetic-data). For each
one it prints the lowest LCR, NSFR, survival days and reserve, before and after the
emergency actions, then the outcome against each limit. The second prints the
months of one scenario. It needs Python and no package. The results are printed
and never committed. `--folder` reads another folder with the files of the
[data contract](../../docs/methodology/DATA_CONTRACT.md).

| File | Contracts |
| --- | --- |
| `balances.py` | `CALC-02`: balances, cash and reserve |
| `deposits.py` | `CALC-03`, step 2: the term deposits under stress |
| `scenario.py` | `CALC-03` to `CALC-05`: the stress, the issuance and the actions, with the undrawn lines of `CALC-07` |
| `ratios.py` | `CALC-06` to `CALC-10`: the shortfall, the memo items, the LCR, the NSFR and the other indicators |
| `outcomes.py` | `CALC-11`: the checks and the outcomes |
| `engine.py` | One run of a scenario, before and after the actions |

`balances.py` also runs alone, on the plan of the bank without a scenario, a limit
on the issuance or an action:

```
python tests/prototype/balances.py
python tests/prototype/balances.py --stress tests/prototype/stress.csv
```

It prints one row per month, then the lowest net liquidity reserve with its month.
`stress.csv` adds movements to the plan: deposits that leave, less interbank and
short-term funding, more drawings on credit lines, and one issue that is not
placed. Its figures are invented, and it is not one of the five scenarios.

## Does the method hold?

**Yes, with one correction.** On 2026-12-30 the five scenarios of the synthetic
bank run to the end, every check of `CALC-11` passes in every month, before and
after the actions, and the relations of
[#16](https://github.com/danielep71/K-FUNDING-PLAN/issues/16) hold. The same is
true of twenty scenarios drawn at random. No input is missing.

**What was corrected.** In *Combinato* the bank runs out of cash, and in six of
those months its LCR is above the limit. The ratio leaves the shortfall out by
decision, so it described a bank that could not pay as within its limit. The
actions made it worse to read: their cash first fills the shortfall, which the
ratio does not see, while their collateral leaves the buffer, which it does. Step
9 of `CALC-11` now makes the outcome of the LCR a breach in every month with a
cash shortfall. The ratio itself does not change.

**What the VBA must take into account.**

- The outcome of the LCR needs the cash shortfall, not only the ratio.
- A report shows the cash shortfall beside the LCR, because after the actions the
  ratio can be lower and the bank better off.
- A stress can raise the LCR: funding that leaves early no longer falls due later.
  A higher ratio than *Base* is not an error by itself.
- One scenario needs the plan twice, before and after the actions, and nothing of
  one scenario may stay for the next.

**What this does not show.** The prototype follows the same contracts as the VBA,
so an error of a contract would be in both. The cases calculated by hand of #16
look for it. The synthetic bank is below its LCR limit also in *Base*: that comes
from its invented inputs, which say nothing about a real bank.

## Comparison with the reference values

#16 lists the results of my prototype workbook on its example data. **Every figure
of this prototype differs from them first of all because its input data are
different**: the synthetic bank is another bank. No figure can therefore agree, and
none is compared here. These method decisions, listed in the
[validation plan](../../docs/methodology/VALIDATION_PLAN.md#differences-from-the-prototype),
would change each measure also on the same data:

| Measure | Decisions that change it |
| --- | --- |
| Minimum LCR | `DIFF-02` to `DIFF-05`, `DIFF-15` to `DIFF-19`, `DIFF-22`, `DIFF-23` |
| Minimum NSFR | `DIFF-04`, `DIFF-05`, `DIFF-14`, `DIFF-16` to `DIFF-18`, `DIFF-20`, `DIFF-23` |
| Minimum survival days, minimum reserve, shortfall after the actions | `DIFF-04`, `DIFF-05`, `DIFF-15` to `DIFF-18`, `DIFF-22`, `DIFF-23` |
| Shortfall before the actions | `DIFF-05`, `DIFF-15` to `DIFF-18`, `DIFF-23` |
| Result before tax | Not calculated: it belongs to [#42](https://github.com/danielep71/K-FUNDING-PLAN/issues/42) |

`DIFF-13` and `DIFF-21` change every measure when the channels and the items of a
group have different inputs.

## Columns of `balances.py`

| Column | Quantity of `CALC-02` |
| --- | --- |
| Loans, Securities, Other, Cash | Closing balances of the assets, in groups; their sum is the total assets |
| Funding, Equity | Closing balances of the liabilities, and of equity before the result |
| Cash pos. | Cash position. It can be negative; *Cash* cannot |
| Capacity | Available counterbalancing capacity |
| Reserve | Net liquidity reserve |
| Uncovered | Cash shortfall: a need that no funding covers |

## Rules of `CALC-02`

| Step | In the prototype | Where, or why not |
| --- | --- | --- |
| 1 | Yes | `opening` |
| 2 | Yes | `can_mature`, `closing` |
| 3 | Yes | `item_movements` |
| 4 | Yes | `placed`, `add_transfer`. In `balances.py` alone the issuance of the plan is placed in full, unless its channel is disabled; `engine.py` gives what `CALC-04` places. Retained issuance changes no balance |
| 5, 6 | Yes | `loan_step`. A recovery on a loan already written off is part of the result, which is missing |
| 7 | Yes | `add_transfer`, `equity_movements` |
| 8 | Yes | `next_month` |
| 9, 10 | Yes | `next_month`, `Month.cash_shortfall` |
| 11 | In part | `equity_movements` uses the parts already on the balance sheet. The economic cash flow needs the result, which comes with [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) and [#51](https://github.com/danielep71/K-FUNDING-PLAN/issues/51) |
| 12 | In part | `LIQUIDITY ONLY`. `SIMPLIFIED` gives `INCOMPLETE DATA`, because the result is missing, and `INTEGRATED` is refused, as the contract says |
| 13 | In part | `equity_movements`, without a result. The result status is always `NOT AVAILABLE` |
| 14 | Yes | `item_movements`, with the flows of `add_actions` in `scenario.py`. `balances.py` alone has no action |
| 15 | Yes | `Month.balance_difference` |
| 16 | In part | `group` in `ratios.py`, for the aggregates that an indicator reads |
| 17 | Yes | `reserve_classes`, `Month.capacity` |
| 18 | Yes | `Month.net_reserve` |
| 19 | Yes | `reserve_changes` |
| 20 | Yes | `check`, in every month |

Before step 1 the program checks the files with the
[reference validator](../../docs/methodology/DATA_CONTRACT.md#reference-validator)
and applies the import rules `DV-02` to `DV-06`, `DV-09`, `DV-12` and `DV-13`.
The others concern inputs that only `engine.py` reads: it applies `DV-08`, `DV-11`
and `DV-14` in `read`, `DV-07` in `draw_lines` and `DV-10` in `use_actions`.

It works with `Decimal` and compares every bound exactly, without the tolerance
that the contract gives to the same comparisons in `Double`.

## Rules of `CALC-03` to `CALC-11`

| Contract | Steps | Where, or why not |
| --- | --- | --- |
| `CALC-03` | 1 | `apply_stress` |
| | 2, 3 | `term_deposits` in `deposits.py`, `stress_deposits` |
| | 4 to 8 | `stress_planned` |
| | 9 | `draw_lines` |
| | 10, 11 | `apply_stress`; for the pools, `issue_channel` and `use_actions` |
| `CALC-04` | 1, 2 | `channel_capacity` |
| | 3 to 9, 11 | `issue`, `issue_channel` |
| | 10 | `issue_channel`, `Issuance.retained_value` |
| `CALC-05` | 1, 2, 4 to 8 | `use_actions`, `collateral_left` |
| | 3 | `Action.alive`, `Action.next_repayment` |
| | 9 | `add_actions` |
| `CALC-06` | 1, 2 | `funding_need`, `funding_gap` |
| | 3, 6 | `ratios` |
| | 4 | `View.lowest` and `summary` in `engine.py` |
| | 5 | `residual_collateral` |
| `CALC-07` | 1, 2 | `draw_lines` in `scenario.py` |
| | 3 | `ratios`, the guaranteed part. The rest is a difference that no step reads |
| | 4 | `long_debt` |
| | 5 | Nothing to calculate: no total reads a memo item |
| `CALC-08` | 1 to 3, 13 | `liquidity_buffer`, `capped` |
| | 4 to 10 | `net_outflows`, `outflow_rate` |
| | 11, 12 | `ratios`, for each view of `engine.py` |
| `CALC-09` | 1 to 6 | `stable_funding` |
| `CALC-10` | 1, 2, 4, 5 | `ratios` |
| | 3 | `encumbered_assets` |
| | 6 to 9 | `mrel_margin` |
| `CALC-11` | 1 to 6 | `differences` |
| | 7 | `check` |
| | 8 to 11 | `judge`, `judge_month`, `outcomes`. `FUNDING COST` has no value until [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) |

Left out: the result and the income statement, which belong to #14, and the linked
analyses. An error gives one status with its reason, not one status for each
contract. `tests/test_prototype_engine.py` holds the examples of the contracts and
the relations of #16, each with a corrupted prototype that makes it fail.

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
