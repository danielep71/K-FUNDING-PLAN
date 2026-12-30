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
that its name says. Equity can be negative, and steps 9 and 10 say how a
negative cash position is shown. A *result* is after tax unless stated.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Opening balance of each item, except the loan items and `reserve_securities` | `DS-03.opening_balance` | Reporting currency |
| Opening gross carrying amount and loss allowance of each loan item | `DS-03.opening_gross_carrying_amount`, `DS-03.opening_loss_allowance` | Reporting currency |
| Reserve securities by class of asset: opening carrying amount, and market value and pledged market value by month | `DS-06.opening_carrying_amount`, `DS-07.market_value`, `DS-07.pledged_market_value`; actions and collateral from [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Reporting currency |
| Reserve securities by class of asset: eligible or not, and haircut, by month | `DS-07.eligible`, `DS-07.haircut`; stress from [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Yes or no; decimal fraction |
| Reserve securities by class of asset: days needed to turn them into cash; reserve horizon, 30 by default | `DS-06.days_to_cash`, `DS-02.reserve_horizon_days` | Days |
| Movements of each item and month, by the [terms below](#movements-of-each-item) | [Fields of the movements](#fields-of-the-movements); stress, executed issuance and actions from [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Reporting currency |
| Planned balance of repo, interbank funding, central bank funding and short-term debt | `DS-04.planned_balance`; stress from [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Reporting currency |
| Annual rates of impairment charges and of impairment reversals of each loan item, and write-offs by month | `DS-03.annual_charge_rate`, `DS-03.annual_reversal_rate`, `DS-04.write_offs` | Decimal fraction; reporting currency |
| Capital raised and distributions | `DS-04.new_business` and `DS-04.cash_changes` of `equity` | Reporting currency |
| Cash outside the reserve, such as the minimum reserves held at the central bank | `DS-08.cash_outside_reserve` | Reporting currency |
| Cash flow mode: `LIQUIDITY ONLY`, `SIMPLIFIED` or `INTEGRATED` | `DS-02.cash_flow_mode` | — |
| Result by month, and its parts that need no cash in the month | [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14), [#51](https://github.com/danielep71/K-FUNDING-PLAN/issues/51); required by `SIMPLIFIED` | Reporting currency |
| Smallest step of the bank's figures, such as 0.01, 1,000 or 1,000,000, and monthly tolerance | `DS-02.amount_step`, `DS-02.monthly_tolerance` | Reporting currency |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | The opening balances are those of the bank at month 0. A loan item is its gross carrying amount less its loss allowance; `reserve_securities` is the sum of its classes. Assets less liabilities and equity must be zero within the opening tolerance. A larger difference rejects the input: the model never adds a balancing item | Identity |
| 2 | Closing balance = opening balance + new business − maturities − early repayments + cash changes + non-cash changes. The opening balance is the closing balance of the month before. The first three movements are never negative; the last two can be. The rule holds for every item except `cash`, which follows steps 9 and 10, and for each class of `reserve_securities` | Identity |
| 3 | For an item with a planned balance, what matures leaves it and the plan sets what comes back: new business = max(0, planned balance − (opening balance − maturities)); early repayments = max(0, (opening balance − maturities) − planned balance) | Management choice |
| 4 | New business of a long-term debt item is the issuance placed on the market. A retained issuance changes no balance and no cash. An instrument that moves to another item is a maturity of the first and new business of the second, for the same amount | `SRC-04`, §§47–49 |
| 5 | Impairment charges of a loan item = opening balance × annual charge rate / 12. Impairment reversals = opening balance × annual reversal rate / 12. Net impairment = charges − reversals, and can be negative. It is a non-cash change of the item, with a minus sign. A single net cost of risk is a charge rate when positive and a reversal rate when negative | Management choice |
| 6 | Loss allowance = loss allowance of the month before + charges − reversals − write-offs. Gross carrying amount = the one of the month before + new business − maturities − early repayments − write-offs. A write-off changes neither the balance of the item, nor the result, nor cash. A recovery on a loan already written off is cash and part of the result: it is never netted from the charges of step 5 | Identity |
| 7 | Every other non-cash change names the two items that it moves, or an item and `equity`, and changes assets by the same amount as liabilities and equity. A change against equity says whether it is part of the result or recorded directly in equity | Identity |
| 8 | Cash effect of an item = new business − maturities − early repayments + cash changes, for a liability or equity; the opposite, for an asset. Net cash flow = sum of the cash effects of every item except `cash` + the economic cash flow that step 12 counts. Any other cash flow is not accepted | Identity |
| 9 | Cash position = cash position of the month before + net cash flow. It is calculated from the flows, never as the difference between the two sides of the balance sheet, and it can be negative | Identity |
| 10 | `cash` = max(0, cash position). Cash shortfall = max(0, −cash position). It is a need without funding, not a liability: it enters no item, total or aggregate, no measure of available funding, no prudential ratio and no EBA table. No security is sold to cover it | Management choice |
| 11 | Result already on the balance sheet = −net impairment − depreciation + non-cash gains less losses + change of accrued income − change of accrued expenses ± any other part of the result recorded on a named item, the gain of a sale included. Economic cash flow = result − result already on the balance sheet. Each component of the result has one treatment only: on a named item, or in the economic cash flow | Identity |
| 12 | `LIQUIDITY ONLY`: the economic cash flow does not enter the net cash flow, and is added to *result outside cash*. `SIMPLIFIED`: it enters the net cash flow, and *result outside cash* stays zero. `INTEGRATED`: the components are projected by the month of payment, by the contract of [#52](https://github.com/danielep71/K-FUNDING-PLAN/issues/52); until that contract exists, the mode is refused | Management choice, [decision on the cash flow mode](#decisions) |
| 13 | Equity: new business is the capital raised, cash changes are the distributions, with a minus sign, and non-cash changes are the result plus what step 7 records directly in equity. In `LIQUIDITY ONLY` mode without a result, only the parts of step 11 that are known change equity, the net impairment included, *result outside cash* does not change, and the result status says so | Identity |
| 14 | Steps 2 to 13 run twice. Before the actions, no action enters. After the actions, the cash collected is added to the new business, and the repayment to the maturities, of the [item of the action](#items-of-the-actions). Step 3 uses the balances before the actions in both runs, so an action never replaces a planned renewal | Management choice |
| 15 | Total assets = sum of the asset items. Total liabilities and equity = sum of the liability items and equity. Balance difference = total assets + result outside cash − total liabilities and equity − cash shortfall | Identity |
| 16 | An [aggregate](EBA_MAP.md#aggregates) is the sum of its items, for balances and movements. It is never projected on its own | Identity |
| 17 | For each class of `reserve_securities`: free market value = market value − pledged market value. Liquidity weight = 1 − haircut when the class is eligible and its days to cash do not exceed the reserve horizon, and zero otherwise. Available counterbalancing capacity = sum of free market value × liquidity weight | Management choice |
| 18 | Net liquidity reserve = cash position − cash outside the reserve + available counterbalancing capacity. It can be negative | Management choice |
| 19 | Change of the net liquidity reserve = net cash flow + for each class, liquidity weight × (securities bought and transferred in, less those matured, sold and transferred out, at market value) + liquidity weight × change of market value − liquidity weight × change of the pledged market value + free market value of the month before × change of the liquidity weight − change of the cash outside the reserve. Reserve difference = change by step 18 − the sum of these six lines | Identity |
| 20 | In every month, before and after the actions, the balance difference equals the opening one, and the reserve difference is zero, within the monthly tolerance | Management choice |

#### Tolerances

| Check | Tolerance |
| --- | --- |
| Opening balance of the bank, step 1 | Number of opening figures other than zero × smallest step of the figures / 2: the largest difference that rounding alone can give |
| Monthly checks of the engine, step 20 | 1 euro, or its equivalent in the reporting currency, by default. It must be at least 10^-12 × opening total assets, below which the precision of `Double` alone could fail the check |
| Comparison with an EBA table | The first rule, with the step of the figures of the table; [#45](https://github.com/danielep71/K-FUNDING-PLAN/issues/45) and [#46](https://github.com/danielep71/K-FUNDING-PLAN/issues/46) apply it |

For example, 50 figures in thousands of euro give an opening tolerance of
25,000 euro, and the same figures in euro give 25 euro. The opening difference
is always shown, also when it is accepted, and is never spread over the items.
Step 20 compares each month with the opening, so the engine does not answer for
the rounding of the bank: after an opening difference of 850 euro, a month at
850.10 passes and a month at 1,350 fails.

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Closing balance | `closing_balance` | Reporting currency | Item, month, before and after the actions | None |
| New business | `new_business` | Reporting currency | As above | None |
| Maturities | `maturities` | Reporting currency | As above | None |
| Early repayments | `early_repayments` | Reporting currency | As above | None |
| Cash changes | `cash_changes` | Reporting currency | As above | None |
| Non-cash changes | `non_cash_changes` | Reporting currency | As above | None |
| Gross carrying amount | `gross_carrying_amount` | Reporting currency | Loan item, month, before and after the actions | None |
| Loss allowance | `loss_allowance` | Reporting currency | As above | None |
| Impairment charges | `impairment_charges` | Reporting currency | As above | None |
| Impairment reversals | `impairment_reversals` | Reporting currency | As above | None |
| Write-offs | `write_offs` | Reporting currency | As above | None |
| Net cash flow | `net_cash_flow` | Reporting currency | Month, before and after the actions | None |
| Economic cash flow | `economic_cash_flow` | Reporting currency | As above | None |
| Cash position | `cash_position` | Reporting currency | As above | None |
| Cash shortfall | `cash_shortfall` | Reporting currency | As above | None |
| Result outside cash, cumulative | `result_outside_cash` | Reporting currency | As above | None |
| Total assets | `total_assets` | Reporting currency | As above | None |
| Total liabilities and equity | `total_liabilities_and_equity` | Reporting currency | As above | None |
| Balance difference | `balance_difference` | Reporting currency | As above | None |
| Available counterbalancing capacity | `available_counterbalancing_capacity` | Reporting currency | As above | None |
| Net liquidity reserve | `net_liquidity_reserve` | Reporting currency | As above | None |
| Reserve change from securities traded, matured or transferred | `reserve_change_securities` | Reporting currency | As above | None |
| Reserve change from market value | `reserve_change_market_value` | Reporting currency | As above | None |
| Reserve change from pledges | `reserve_change_pledges` | Reporting currency | As above | None |
| Reserve change from the liquidity weight | `reserve_change_weight` | Reporting currency | As above | None |
| Reserve change from the cash outside it | `reserve_change_cash_outside` | Reporting currency | As above | None |
| Reserve difference | `reserve_difference` | Reporting currency | As above | None |

The first line of step 19 is the net cash flow, so it has no quantity of its
own.

#### Movements of each item

A movement that the table does not name is zero by rule, not by a missing
value:

| Items | New business | Maturities | Early repayments | Cash changes | Non-cash changes |
| --- | --- | --- | --- | --- | --- |
| `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans` | New lending and drawings on credit lines | Contractual repayments | Prepayments | — | Net impairment of step 5 |
| `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans` | New placements | Contractual repayments | Prepayments | — | Net impairment of step 5 |
| `reserve_securities`, `other_securities` | Purchases | Redemptions at maturity | Sales | — | Transfer between the two, and change of carrying amount |
| `equity_instruments` | Purchases | — | Sales | — | Change of value |
| `derivative_assets`, `derivative_liabilities` | — | — | — | Net settlements | Change of value |
| `other_assets` | — | — | — | Margins posted or returned, and other net payments | Depreciation, change of accrued income, and named transfers |
| `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits` | Net inflow of sight deposits, new term deposits and renewals | Term deposits that fall due | Net outflow of sight deposits, stress outflows and early withdrawals | — | — |
| `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt` | Step 3 | Contractual maturities | Step 3 | — | — |
| `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt` | Issuance placed, and transfers from another item | Contractual maturities, and transfers to another item | Calls and buybacks | — | — |
| `other_liabilities` | — | — | — | Margins received or returned, and other net payments | Change of accrued expenses, and named transfers |
| `equity` | Capital raised | — | — | Distributions, with a minus sign | Step 13 |

- For the EBA tables, the maturing row of a debt security is the sum of
  maturities and early repayments: `SRC-04`, §46, counts buybacks and
  cancellations there.
- A renewal is a maturity and new business for the same amount. It moves no
  net cash, and the maturity stays visible to the 30-day outflows.
- Purchases, sales and redemptions are at the amount paid or collected. The gain
  or loss of a sale is a non-cash change of the item, against equity.
- Interest, fees, costs and taxes are not cash changes of any item: they are
  part of the result, and step 12 says whether their cash is counted.

#### Fields of the movements

Each field holds the plan of the bank, before the stress and the actions:

| Items | Fields |
| --- | --- |
| Every item except those below | `DS-04`: `new_business`, `maturities`, `early_repayments`, `cash_changes`, and `non_cash_result` and `non_cash_equity` for the non-cash changes, as far as the item has them |
| The nine long-term debt items | Maturities: `DS-05.carrying_amount` in the month of `DS-05.maturity_date`, and the issues placed when `DS-11.original_maturity_years` ends inside the plan, with a part of a month left out. Calls and buybacks: `DS-05.carrying_amount` in `DS-05.early_repayment_month`, and that security has no maturity afterwards; an issue of the plan is not called inside it. Issuance planned: `DS-04.new_business` |
| `reserve_securities`, by class | `DS-07`: `purchases`, `redemptions`, `sales`, `transfers_market_value`, `transfers_carrying_amount`, `carrying_amount_result` and `carrying_amount_equity` |
| `other_securities` | As the first row, with the opposite of `DS-07.transfers_carrying_amount` among the non-cash changes |
| Items of a transfer without cash | `DS-10`: `from_item`, `to_item` and `amount` in its `month`. Between two long-term debt items it is a maturity and new business, by step 4; any other is a non-cash change of both. The items with a planned balance have no transfer: their plan already holds it |

The non-cash changes have the sign of the change of the balance. The effect on
equity is the same for an asset, and the opposite for a liability: 5 more of
accrued expenses are 5 less of equity.

#### Items of the actions

| Action | Item |
| --- | --- |
| Additional repo | `repo_funding` |
| Central bank funding | `central_bank_repo` or `central_bank_deposits`, by its legal form, which is an input |
| Term deposits | The deposit item that the action names |
| Institutional loan | `interbank_funding` or `other_financial_corporations_deposits`, by its counterparty, which is an input |

Collateral pledged by an action stays on the balance sheet, in its item. When it
is a reserve security, its pledged market value rises, so it leaves the
capacity, and comes back when the action matures.

#### Reserve, capacity and liquidity buffer

Three measures read the same securities and stay apart:

| Measure | What it holds | Haircut |
| --- | --- | --- |
| Available counterbalancing capacity | Free, eligible reserve securities that can become cash within the reserve horizon | Management haircut of the class |
| Net liquidity reserve | The capacity, plus the cash position, less the cash outside the reserve | As above |
| Liquidity buffer of the LCR | The assets that the LCR contract of [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) admits, cash included | Regulatory haircut and cap of the class |

The contract of [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) reconciles the last two, by class: cash that only one of
them counts, assets that only one admits, the different haircut, and the caps.
The carrying amount feeds the balance sheet, and the market value feeds the
three measures: they are separate inputs, and no rule derives one from the
other.

For example, buying 100 of a security with a haircut of 5% takes cash from
1,000 to 900, brings the capacity to 95 and the net liquidity reserve from
1,000 to 995. With a cash position of −200 and a capacity of 800, the cash
shortfall is 200 and the net liquidity reserve is 600: the bank has a need to
cover now, and the assets that could cover it.

#### Result and cash

A result of 650 after net impairment of 400, with every other component paid or
collected in the month, moves the balances in this way:

| Quantity | `LIQUIDITY ONLY` | `SIMPLIFIED` |
| --- | --- | --- |
| Equity | +650 | +650 |
| Loans, net | −400 | −400 |
| Economic cash flow | 1,050 | 1,050 |
| Cash position | 0 | +1,050 |
| Result outside cash | +1,050 | 0 |

The engine starts with `LIQUIDITY ONLY`. [#51](https://github.com/danielep71/K-FUNDING-PLAN/issues/51) adds `SIMPLIFIED`, and
[#52](https://github.com/danielep71/K-FUNDING-PLAN/issues/52) adds `INTEGRATED`.

**Limits and non-goals:**

- `LIQUIDITY ONLY` is transitional. *Result outside cash* grows every month and
  is a reconciling line, not an asset: it is part of no total, and says how far
  cash and the reserve would move if the result were settled in cash.
  Distributions do leave cash in this mode, so the reserve of a profitable bank
  is understated and that of a bank with losses is overstated.
- `SIMPLIFIED` starts from the result after tax. It is a management
  reconciliation, not a statement of cash flows under IAS 7.
- When cash is short, total assets and total liabilities and equity differ by
  the cash shortfall. The simulated EBA tables ([#46](https://github.com/danielep71/K-FUNDING-PLAN/issues/46)) show the shortfall and
  the result outside cash in a note, never in a row.
- Credit stages, interest on impaired loans, and the staging of the loss
  allowance are not projected.
- A security of `DS-05` that moves to another item keeps its maturity in the
  first one, so a security due inside the plan must not be transferred.
- Flows inside a month, premiums and discounts at issue, and exchange rate
  changes are not projected.
- The undrawn part of credit lines is off the balance sheet, so it is not here.
  It is a [memo item](EBA_MAP.md#memo-items), like the guaranteed deposits and
  the debt by original maturity: the contracts of [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) project them, and they
  enter no total of this contract.

**Failure behaviour:** `balance_projection_status` holds one of these texts.
Any text but `COMPLETE` withdraws the outputs of the scenario and names the
first month and item, with the difference when there is one:

| Text | When |
| --- | --- |
| `COMPLETE` | Every check of step 20 holds |
| `INCOMPLETE DATA` | An input is missing, or the mode is `SIMPLIFIED` and the result or one of its parts is missing. A missing value is never read as zero |
| `INVALID INPUT` | The opening balances fail step 1; a movement has a sign that step 2 does not allow; the maturities of a month exceed what can mature, which is the opening gross carrying amount for a loan item, the opening balance plus the non-cash changes of the month for securities, and the opening balance for any other item; a cash flow or a non-cash change names no item; a component of the result has no treatment, or two; the loss allowance is negative or above the gross carrying amount; the pledged market value is negative or above the market value; a haircut or an impairment rate is outside 0 to 1; the monthly tolerance is below its minimum; the mode is `INTEGRATED`; or a closing balance other than equity is negative. A balance is never cut at zero to hide it |
| `NOT BALANCED` | The balance difference fails step 20 |
| `NOT RECONCILED` | The reserve difference fails step 20 |

`result_status` is `INCLUDED` or `NOT AVAILABLE`. The second is accepted only in
`LIQUIDITY ONLY` mode: equity is then shown before the result.

**Validation:** the row of `CALC-02` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability). The cases
come with [#16](https://github.com/danielep71/K-FUNDING-PLAN/issues/16), [#51](https://github.com/danielep71/K-FUNDING-PLAN/issues/51) and [#52](https://github.com/danielep71/K-FUNDING-PLAN/issues/52).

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
| 2026-12-24 | Cash is the sum of the cash flows, never the item that closes the balance sheet. The balance is an independent check | A balancing item would turn any error on loans or funding into liquidity that does not exist, and every month would balance | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | Negative cash is a cash shortfall: a need without funding, apart from the liabilities and from every ratio and table. The model sells no security to cover it, and shows beside it the capacity that could | A need and its funding are two facts. A sale is a decision, with its price and its timing | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | The reserve securities are held by class of asset, with market value, pledged part, eligibility, haircut and days to cash. The counterbalancing capacity, the net liquidity reserve and the LCR buffer are three measures, with a reconciliation | One haircut for the whole portfolio hides its composition, and a security that is pledged or slow to sell is not liquidity | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | Loans have a gross carrying amount and a loss allowance. Charges and reversals are apart, at annual rates on the opening net balance, and write-offs do not touch the result | The EBA templates show loans net of impairment. A year of net reversals must be possible, and a write-off already covered must not count twice | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | The cash flow mode decides where the cash of the result goes: `LIQUIDITY ONLY` keeps it in *result outside cash*, `SIMPLIFIED` brings it into cash, `INTEGRATED` projects it by month of payment. The first is transitional. This completes the decision of 2026-12-23 that keeps margin, costs and taxes out of the reserve, which holds for the first mode only | A reconciling line that grows for three years has no economic meaning of its own. The same quantity in cash or in the line shows exactly what the first mode leaves out | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-24 | The opening tolerance follows the precision of the bank's figures. The monthly tolerance is 1 euro or its equivalent, and compares each month with the opening. The comparison with an EBA table has a tolerance of its own | A fixed amount rejects correct data in thousands or millions. The precision of the source must not loosen the checks of the engine | [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) |
| 2026-12-29 | The loss allowance, the undrawn credit lines, the guaranteed deposits and the debt with an original maturity of three years or more are memo items. The drawings of a month never exceed the undrawn lines. Non-performing loans are not projected | They complete ten rows of the EBA templates without changing any total. The LCR needs the undrawn lines and the guaranteed part of the deposits. Non-performing loans need a model of default that the workbook does not have | [#75](https://github.com/danielep71/K-FUNDING-PLAN/issues/75) |
| 2026-12-30 | A non-cash change has the sign of the change of the balance, for assets and liabilities | With the sign of the result, a rise of a liability would be a negative input, and a file read the other way would still balance | [#76](https://github.com/danielep71/K-FUNDING-PLAN/issues/76) |
