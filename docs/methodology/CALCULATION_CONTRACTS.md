# 🧮 Calculation contracts

A contract states what one calculation must produce, from which inputs, under
which rules. The VBA implements the contract, the
[validation plan](VALIDATION_PLAN.md) tests against it, and a change to a
result it defines is a `behavior-change`.

## Common rules

State once, for every calculation:

- **Units and signs:** the currency, unit and sign convention of every amount,
  and whether rates are fractions or percentages.
- **Dates:** the reporting date, the day-count conventions, and how
  maturities and residual terms are measured.
- **Precision and rounding:** VBA `Double` arithmetic throughout, rounding
  only where a source requires it, with the method and the number of digits.
- **Currency conversion:** which rates, from which date and source.
- **Failure:** a calculation that cannot complete reports why, and withdraws
  its earlier outputs instead of leaving them as if current.
- **Tolerances:** the default absolute and relative bounds of the test cases'
  comparisons, once decided ([tolerance](TEST_CASES.md#tolerance)), with the
  decision in the *Decisions* table below.

## Contract template

Copy this section for each calculation.

### *Illustrative:* `CALC-01` Example calculation

**Purpose:** what the figure is, and where it is reported.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Example amount | `DS-01.notional` | Currency of `DS-01.currency` |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | Example: sum the notional amounts | `SRC-01`, Article 1(1) |

- **Step:** a whole number, once per step. A test case's `rule` and a
  traceability row name step 2 as `CALC-NN.2`, and
  `tools/check_test_cases.py` rejects a step that this table does not list.

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Example total | `illustrative_total_notional_amount` | Reporting currency | Whole calculation | None |

- **Quantity:** the lower snake case name that the test cases' expected
  files and the accuracy contracts use for the output
  ([expected-result format](TEST_CASES.md#expected-format)). A `_status`
  quantity, which reports a rejection, is not listed here: it belongs to
  *Failure behaviour*.

**Limits and non-goals:** cases the calculation does not cover, and what
happens if they occur in the input.

**Failure behaviour:** which conditions stop it, and what it reports: each
`_status` quantity, in lower snake case ending in `_status`, with the exact
texts it can hold, which the `invalid` test cases expect
([invalid inputs](TEST_CASES.md#invalid-inputs)).

**Validation:** the checks in the [validation plan](VALIDATION_PLAN.md) that
cover it, and the rows of its steps in its
[traceability table](VALIDATION_PLAN.md#traceability).

## Balance projection

### `CALC-02` Monthly balance projection

**Purpose:** the balance sheet at each of the 36 month-ends, for the chosen
scenario, before and after the emergency actions. Each balance can be rebuilt
from the one of the month before, and each change of the liquidity reserve is
explained by movements of the balance sheet. The limits on issuance, the
stress and the amounts of the actions come from the contracts of [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13); this
contract says how they move the balances.

**Conventions:** the items are those of the
[EBA map](EBA_MAP.md#model-items). Amounts are in the reporting currency.
Month 0 is the start date of the plan, and months 1 to 36 are the month-ends
that follow. Balances are positive; a movement is positive in the direction
that its name says. Equity can be negative, and steps 8 and 9 say how a
negative cash position is shown.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Opening balance of each item | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | Reporting currency |
| Movements of each item and month, by the [terms below](#movements-of-each-item) | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12); stress, executed issuance and actions from [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Reporting currency |
| Planned balance of repo, interbank funding, central bank funding and short-term debt | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12); stress from [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Reporting currency |
| Annual impairment rate of each loan item | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | Decimal fraction |
| Capital raised and distributions | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | Reporting currency |
| Haircut of the reserve securities, by month | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12); stress from [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Decimal fraction |
| Cash outside the reserve, such as the minimum reserves held at the central bank | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | Reporting currency |
| Result after tax, by month | [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14); optional | Reporting currency |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | The opening balances are those of the bank at month 0. Assets less liabilities and equity must be zero within the opening tolerance. A larger difference rejects the input: the model never adds a balancing item | Identity |
| 2 | Closing balance = opening balance + new business − maturities − early repayments + cash changes + non-cash changes. The opening balance is the closing balance of the month before. The first three movements are never negative; the last two can be. The rule holds for every item except `cash`, which follows steps 8 and 9 | Identity |
| 3 | For an item with a planned balance, what matures leaves it and the plan sets what comes back: new business = max(0, planned balance − (opening balance − maturities)); early repayments = max(0, (opening balance − maturities) − planned balance) | Management choice |
| 4 | New business of a long-term debt item is the issuance placed on the market. A retained issuance changes no balance and no cash. An instrument that moves to another item is a maturity of the first and new business of the second, for the same amount | `SRC-04`, §§47–49 |
| 5 | Impairment of a loan item = opening balance × annual impairment rate / 12. It is a non-cash change that lowers the item and equity | Management choice |
| 6 | Every other non-cash change names the two items that it moves, and changes assets by the same amount as liabilities and equity. Securities that enter or leave the reserve move between `reserve_securities` and `other_securities`; a change of value recorded directly in equity moves the item and `equity` | Identity |
| 7 | Cash effect of an item = new business − maturities − early repayments + cash changes, for a liability or equity; the opposite, for an asset. Net cash flow = sum of the cash effects of every item except `cash`. A cash flow that belongs to no item is not accepted | Identity |
| 8 | Cash position = cash position of the month before + net cash flow. It is calculated from the flows, never as the difference between the two sides of the balance sheet, and it can be negative | Identity |
| 9 | `cash` = max(0, cash position). Cash shortfall = max(0, −cash position), shown on the liability side. No security is sold to cover it | Management choice |
| 10 | Equity: new business is the capital raised, and cash changes are the distributions, with a minus sign. When the result after tax is available, equity also changes by the result plus the impairment of step 5, and *result outside cash* grows by the same amount. Otherwise neither changes, and the result status says so | Management choice, [decision on the reserve](#decisions) |
| 11 | Steps 2 to 10 run twice. Before the actions, no action enters. After the actions, the cash collected is added to the new business, and the repayment to the maturities, of the [item of the action](#items-of-the-actions). Step 3 uses the balances before the actions in both runs, so an action never replaces a planned renewal | Management choice |
| 12 | Total assets = sum of the asset items. Total liabilities and equity = sum of the liability items and equity + cash shortfall. Balance difference = total assets + result outside cash − total liabilities and equity | Identity |
| 13 | An [aggregate](EBA_MAP.md#aggregates) is the sum of its items, for balances and movements. It is never projected on its own | Identity |
| 14 | Liquidity reserve = cash position − cash outside the reserve + `reserve_securities` × (1 − haircut) | Management choice |
| 15 | Change of the reserve = net cash flow + reserve securities bought, less those matured or sold, × (1 − haircut) + their non-cash changes × (1 − haircut) − their opening balance × change of the haircut − change of the cash outside the reserve. Reserve difference = change of the reserve by step 14 − the sum of these five lines | Identity |
| 16 | In every month, before and after the actions, the balance difference equals the opening one, and the reserve difference is zero, within the monthly tolerance | Management choice |

**Tolerances:** 1,000 units of the reporting currency for the opening balance,
and 1 unit for each monthly check. The first covers the rounding of the bank's
figures; the second only the precision of `Double`. A rounding difference
above the first is corrected by the bank in its data.

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Closing balance | `closing_balance` | Reporting currency | Item, month, before and after the actions | None |
| New business | `new_business` | Reporting currency | As above | None |
| Maturities | `maturities` | Reporting currency | As above | None |
| Early repayments | `early_repayments` | Reporting currency | As above | None |
| Cash changes | `cash_changes` | Reporting currency | As above | None |
| Non-cash changes | `non_cash_changes` | Reporting currency | As above | None |
| Net cash flow | `net_cash_flow` | Reporting currency | Month, before and after the actions | None |
| Cash position | `cash_position` | Reporting currency | As above | None |
| Cash shortfall | `cash_shortfall` | Reporting currency | As above | None |
| Result outside cash, cumulative | `result_outside_cash` | Reporting currency | As above | None |
| Total assets | `total_assets` | Reporting currency | As above | None |
| Total liabilities and equity | `total_liabilities_and_equity` | Reporting currency | As above | None |
| Balance difference | `balance_difference` | Reporting currency | As above | None |
| Liquidity reserve | `liquidity_reserve` | Reporting currency | As above | None |
| Reserve change from securities traded or matured | `reserve_change_securities` | Reporting currency | As above | None |
| Reserve change from non-cash changes of the securities | `reserve_change_non_cash` | Reporting currency | As above | None |
| Reserve change from the haircut | `reserve_change_haircut` | Reporting currency | As above | None |
| Reserve change from the cash outside it | `reserve_change_cash_outside` | Reporting currency | As above | None |
| Reserve difference | `reserve_difference` | Reporting currency | As above | None |

The first line of step 15 is the net cash flow, so it has no quantity of its
own.

#### Movements of each item

A movement that the table does not name is zero by rule, not by a missing
value:

| Items | New business | Maturities | Early repayments | Cash changes | Non-cash changes |
| --- | --- | --- | --- | --- | --- |
| `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans` | New lending and drawings on credit lines | Contractual repayments | Prepayments | — | Impairment |
| `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans` | New placements | Contractual repayments | Prepayments | — | Impairment |
| `reserve_securities`, `other_securities` | Purchases | Redemptions at maturity | Sales | — | Transfer between the two, and change of value recorded in equity |
| `equity_instruments` | Purchases | — | Sales | — | Change of value recorded in equity |
| `derivative_assets`, `derivative_liabilities` | — | — | — | Net settlements | Change of value recorded in equity |
| `other_assets` | — | — | — | Margins posted or returned, and other net payments | Named transfer |
| `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits` | Net inflow of sight deposits, new term deposits and renewals | Term deposits that fall due | Net outflow of sight deposits, stress outflows and early withdrawals | — | — |
| `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt` | Step 3 | Contractual maturities | Step 3 | — | — |
| `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt` | Issuance placed, and transfers from another item | Contractual maturities, and transfers to another item | Calls and buybacks | — | — |
| `other_liabilities` | — | — | — | Margins received or returned, and other net payments | Named transfer |
| `equity` | Capital raised | — | — | Distributions, with a minus sign | Impairment, changes of value, and the result of step 10 |

- For the EBA tables, the maturing row of a debt security is the sum of
  maturities and early repayments: `SRC-04`, §46, counts buybacks and
  cancellations there.
- A renewal is a maturity and new business for the same amount. It moves no
  net cash, and the maturity stays visible to the 30-day outflows.
- Interest, fees, costs and taxes are not cash changes of any item: they stay
  in the result.

#### Items of the actions

| Action | Item |
| --- | --- |
| Additional repo | `repo_funding` |
| Central bank funding | `central_bank_repo` or `central_bank_deposits`, by its legal form, which is an input |
| Term deposits | The deposit item that the action names |
| Institutional loan | `interbank_funding` or `other_financial_corporations_deposits`, by its counterparty, which is an input |

Collateral pledged by an action stays on the balance sheet. A reserve security
that is pledged leaves the reserve by step 6 and comes back when the action
matures.

**Limits and non-goals:**

- *Result outside cash* is a line of its own, beside the balance sheet. It
  shows how far cash and the reserve would move if the result were settled in
  cash. It is part of no total.
- The cash shortfall is not a new loan: it is a need still uncovered. While
  the reserve is positive, the bank has securities to monetise; when the
  reserve is negative too, they are not enough.
- Flows inside a month, premiums and discounts at issue, exchange rate changes
  and the undrawn part of credit lines are not projected.
- The simulated EBA tables ([#46](https://github.com/danielep71/K-FUNDING-PLAN/issues/46)) show the cash shortfall and the result
  outside cash apart, since no row of the templates holds them.

**Failure behaviour:** `balance_projection_status` holds one of these texts.
Any text but `COMPLETE` withdraws the outputs of the scenario and names the
first month and item, with the difference when there is one:

| Text | When |
| --- | --- |
| `COMPLETE` | Every check of step 16 holds |
| `INCOMPLETE DATA` | An input is missing. A missing value is never read as zero |
| `INVALID INPUT` | The opening balances fail step 1; a movement has a sign that step 2 does not allow; the maturities of a month exceed the opening balance of the item; a cash flow or a non-cash change names no item; a haircut or an impairment rate is outside 0 to 1; or a closing balance other than equity is negative. A balance is never cut at zero to hide it |
| `NOT BALANCED` | The balance difference fails step 16 |
| `NOT RECONCILED` | The reserve difference fails step 16 |

`result_status` is `INCLUDED` or `NOT AVAILABLE`. The second does not stop the
projection: equity is then shown before the result.

**Validation:** the row of `CALC-02` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability). The cases
come with [#16](https://github.com/danielep71/K-FUNDING-PLAN/issues/16).

## Decisions

| Date | Decision | Reason | Issue |
| --- | --- | --- | --- |
| 2026-12-23 | The LCR is calculated and shown before and after the emergency actions. The risk appetite outcome follows the ratio after the actions; when the ratio before them is below the limit, the outcome is at least a warning that says it depends on the actions | A regular outcome must not hide a bank that meets its limit only through emergency actions | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | An additional repo enters the 30-day outflows only when its residual maturity is 30 days or less, at the rate of its counterparty and collateral. The rates are inputs. The example starts from 100% for the repo, whose collateral does not qualify as HQLA, and 0% for the funding from the domestic central bank | The residual maturity of the transaction decides the outflow: a 12-month repo adds none until its last 30 days. The rates follow Article 28 of Delegated Regulation (EU) 2015/61. That a security is outside the liquidity buffer does not by itself decide its treatment: whether it qualifies as HQLA and who the counterparty is do | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | The existing repo and interbank stock follows the same rule: the part with a residual maturity of 30 days or less is a 30-day outflow, at the rate of its counterparty and, for a repo, of its collateral. A planned renewal does not reduce it, and no amount is counted again in another outflow line | Funding that is renewed every month still falls due every month. One rule for the existing stock and for the actions keeps the LCR comparable before and after them. The LCR can be lower than in my prototype, which leaves this stock out | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | In the monthly LCR, within 30 days means the next month of the plan: at each month-end, everything that falls due in the following month counts. The rule is the same for bonds, for the existing repo and interbank stock and for the actions | The model has month-end dates. By calendar days, a maturity on the last day of a 31-day month would never be seen: 31 January is 31 days after 31 December. It is an approximation: it counts one day more in a 31-day month, and at the end of January it leaves out the first days of March | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | Each action has its own maturity. At maturity the cash is repaid and the collateral is released. The starting assumption is 12 months for the additional repo and the central bank funding, and the end of the plan for term deposits; a renewal is an explicit input | Funding that never matures overstates the reserve. The 12 months are an assumption to verify against the credit lines available | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | After the acute phase the repo stock returns to its planned level in equal monthly steps, over 12 months by default | An immediate return is a cash inflow at the end of the crisis that nothing supports | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | Interest margin, costs and taxes do not enter the liquidity reserve | It avoids counting the same cash twice. It can overstate the reserve where actual payments are missing from the cash flows, and the workbook says so beside the reserve | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | *Base* is the central case of the independent assessment, not the bank's plan. The workbook shows its difference from S00 before any stress | The difference says how plausible the plan is. If *Base* were the bank's plan, an optimistic plan would pass unseen into every scenario | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-24 | Each long-term debt instrument of `P05.00` is an issuance channel of its own, nine in all, with its ceiling and cost and, for secured debt, its collateral. A channel can be disabled. An enabled channel without a ceiling gives *incomplete data* | Capital instruments, subordinated debt and secured debt do not have the same cost, investors or limits. A missing limit must not be read as unlimited capacity | [#44](https://github.com/danielep71/K-FUNDING-PLAN/issues/44) |
| 2026-12-24 | The regulatory treatment and the expected behaviour of a funding item are separate inputs. The deposits of governments and of other financial corporations are items of their own; the 30-day outflow of the second starts from 100% and changes only for the part shown to be operational | Two items with the same LCR rate can renew differently. 100% is the residual rule of Article 31a(1) of Delegated Regulation (EU) 2015/61, not a rate for every financial deposit: Article 27 sets 25% or 5% for operational ones | [#44](https://github.com/danielep71/K-FUNDING-PLAN/issues/44) |
| 2026-12-24 | Cash is the sum of the cash flows, never the item that closes the balance sheet. Each cash flow names the item that it changes | A balancing item would make every month balance, errors included, and the check would prove nothing | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | Negative cash is shown as a cash shortfall. The model sells no security to cover it | A sale is a decision, with its price and its timing. The reserve already says whether the securities are enough | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | The liquidity reserve is made of cash, less the cash that the bank cannot use, and of reserve securities after their haircut | One amount for the whole reserve could not be reconciled with the balance sheet. Buying a reserve security now lowers the reserve by its haircut | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | Impairment lowers the loans and equity each month, at an annual rate on the opening balance | The EBA templates show loans net of impairment. Without it, loans would be overstated a little more each month | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | The result changes equity and a line named *result outside cash*, never cash. When the result is not calculated, the projection still balances and says that it is missing | The effect of keeping the income statement outside the reserve stays visible, and is never an unexplained difference | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | The opening balance is accepted within 1,000 units of the reporting currency, and each monthly check within 1 unit | The first covers the rounding of the bank's figures. The second only covers the precision of the arithmetic, so that a real error cannot hide in it | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
