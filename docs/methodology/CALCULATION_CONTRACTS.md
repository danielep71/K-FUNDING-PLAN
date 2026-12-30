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
stress and the amounts of the actions come from the contracts of the
[core engine](#core-engine); this contract says how they move the balances.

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
| Reserve securities by class of asset: opening carrying amount, and market value and pledged market value by month | `DS-06.opening_carrying_amount`, `DS-07.market_value`, `DS-07.pledged_market_value`; collateral of the actions from [`CALC-05`](#emergency-actions) | Reporting currency |
| Reserve securities by class of asset: eligible or not, and haircut, by month | `DS-07.eligible`, `DS-07.haircut`; stress from [`CALC-03`](#scenario-and-stress) | Yes or no; decimal fraction |
| Reserve securities by class of asset: days needed to turn them into cash; reserve horizon, 30 by default | `DS-06.days_to_cash`, `DS-02.reserve_horizon_days` | Days |
| Movements of each item and month, by the [terms below](#movements-of-each-item) | [Fields of the movements](#fields-of-the-movements); stress from [`CALC-03`](#scenario-and-stress), issuance placed from [`CALC-04`](#issuance-channels), actions from [`CALC-05`](#emergency-actions) | Reporting currency |
| Planned balance of repo, interbank funding, central bank funding and short-term debt | `DS-04.planned_balance`; stress from [`CALC-03`](#scenario-and-stress) | Reporting currency |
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
| 19 | Change of the net liquidity reserve = net cash flow + for each class, liquidity weight × (securities bought and transferred in, less those matured, sold and transferred out, at market value) + liquidity weight × (change of market value − the net amount of the securities in the second line) − liquidity weight × change of the pledged market value + free market value of the month before × change of the liquidity weight − change of the cash outside the reserve. Reserve difference = change by step 18 − the sum of these six lines | Identity |
| 20 | In every month, before and after the actions, the balance difference equals the opening one, and the reserve difference is zero, within the monthly tolerance | Management choice |

#### Tolerances

| Check | Tolerance |
| --- | --- |
| Opening balance of the bank, step 1 | Number of opening figures other than zero × smallest step of the figures / 2: the largest difference that rounding alone can give |
| Monthly checks of the engine, step 20 | 1 euro, or its equivalent in the reporting currency, by default. It must be at least 10^-12 × opening total assets, below which the precision of `Double` alone could fail the check |
| An amount that the engine calculated against zero or another bound, in any contract, when the comparison makes an input invalid or withdraws a result | That of the monthly checks, so the precision of `Double` alone never rejects a plan. A field of the input against a fixed bound has none |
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
| The nine long-term debt items | Maturities: `DS-05.carrying_amount` in the month of `DS-05.maturity_date`, and the issues placed when `DS-11.original_maturity_years`, of the year of the issue, ends inside the plan, with a part of a month left out. Calls and buybacks: `DS-05.carrying_amount` in `DS-05.early_repayment_month`, and that security has no maturity afterwards; an issue of the plan is not called inside it. Issuance planned: `DS-04.new_business` |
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
| Liquidity buffer of the LCR | The assets that [`CALC-08`](#lcr) admits, cash included | Regulatory haircut and cap of the class |

[`CALC-08`](#lcr) reconciles the last two, by class: cash that only one of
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
- The market value line of step 19 takes the whole change that the movements do
  not explain. A wrong market value in the input is therefore read as a change
  of price, and the reserve difference does not show it.
- A security of `DS-05` that moves to another item keeps its maturity in the
  first one, so a security due inside the plan must not be transferred.
- Flows inside a month, premiums and discounts at issue, and exchange rate
  changes are not projected.
- The undrawn part of credit lines is off the balance sheet, so it is not here.
  It is a [memo item](EBA_MAP.md#memo-items), like the guaranteed deposits and
  the debt by original maturity: [`CALC-07`](#memo-items) projects them, and they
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

## Core engine

The contracts below give [`CALC-02`](#balance-projection) its stress, its
issuance and its actions, and read its balances. They run in this order for one
scenario at a time. None reads a result of a later one, except that `CALC-03`
reads the undrawn lines, whose rule needs no balance:

| Order | Contract | Gives |
| --- | --- | --- |
| 1 | [`CALC-03`](#scenario-and-stress) | Movements and haircuts of the plan under the scenario |
| 2 | [`CALC-04`](#issuance-channels) | Issuance placed, issuance retained and free collateral |
| 3 | [`CALC-05`](#emergency-actions) | Cash, repayment and collateral of each action |
| 4 | [`CALC-02`](#balance-projection) | Balances, cash and reserve, before and after the actions |
| 5 | [`CALC-06`](#reserve-and-shortfall) | Funding gap, shortfall and survival days |
| 6 | [`CALC-07`](#memo-items) | Undrawn lines, guaranteed deposits, debt by original maturity |
| 7 | [`CALC-08`](#lcr) and [`CALC-09`](#nsfr) | LCR, liquidity buffer with its reconciliation, and NSFR |
| 8 | [`CALC-10`](#other-indicators) | Loan to deposit, wholesale share, encumbrance, depositors, MREL |
| 9 | [`CALC-11`](#checks-and-outcomes) | Checks, and outcome of each indicator against its limit |

These conventions hold for all of them, beside those of `CALC-02`:

- Months run from 1 to 36. *Month* 37 is the month after the plan, read only for
  the 30-day outflows of month 36. An amount *at* a month is at its end.
- Amounts are in the reporting currency and positive in the direction of their
  name. Rates, shares and haircuts are decimal fractions.
- Nothing is rounded, and every comparison uses the unrounded value. The
  [tolerances](#tolerances) say which comparisons allow a difference.
- *Planned* is the bank's plan before any stress. *Before* and *after* refer to
  the emergency actions.
- A ratio whose denominator is zero or negative has no value. Its status is
  `NO DENOMINATOR`, and its outcome is never within the limit.
- A `_status` other than `COMPLETE` withdraws the outputs of its contract and of
  every later one, and names the first month and the item, channel or action.
  `NO DENOMINATOR` is the exception: it withdraws only its own ratio.
- The outcomes of [`CALC-11`](#checks-and-outcomes) are results: a breach
  withdraws nothing.
- `INCOMPLETE DATA` means that an input is missing, and `INVALID INPUT` that an
  input is wrong. A missing value is never read as zero.

<a id="scenario-and-stress"></a>

### `CALC-03` Scenario and stress on the plan

**Purpose:** turn the bank's plan into the movements of the chosen scenario:
deposits that leave or are not renewed, short-term funding that is not renewed,
credit lines that are drawn, and margins to post.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Scenario, length of the acute phase, extra haircut | `DS-14.scenario_id`, `DS-14.acute_months`, `DS-14.extra_haircut` | —; months; decimal fraction |
| Notches of the downgrade, margins for each notch | `DS-14.downgrade_notches`, `DS-14.margin_per_notch` | Notches; reporting currency |
| Run-off of the deposits, renewal of the maturities and extra drawings, by item | `DS-15.run_off_rate`, `DS-15.renewal_rate`, `DS-15.extra_drawings` | Decimal fraction; reporting currency |
| Opening balances, and the term deposits inside them | `DS-03.opening_balance`, `DS-03.opening_term_deposits` | Reporting currency |
| Plan of each item | `DS-04.planned_balance`, `DS-04.new_business`, `DS-04.maturities`, `DS-04.early_repayments`, `DS-04.new_term_deposits`, `DS-03.maturities_after_plan` | Reporting currency |
| Planned and estimated renewal of term deposits | `DS-04.planned_renewal_rate`, `DS-04.estimated_renewal_rate` | Decimal fraction |
| Months in which the funding returns to its plan | `DS-02.repo_return_months` | Months |
| Undrawn credit lines available | Step 2 of [`CALC-07`](#memo-items), which needs only the plan and the drawings of the months before | Reporting currency |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | One run uses one scenario: the row of `DS-14` with its `scenario_id`, and the rows of `DS-15` and `DS-16` with the same one. *Base* follows the same rules, with its own factors. The acute phase is months 1 to `acute_months` | `SRC-06`, §154 |
| 2 | Term deposits of a customer deposit item: planned term deposits = those of the month before + `new_term_deposits` − planned maturities, from `opening_term_deposits` at month 0. The maturities under stress follow steps 4 and 5, with the term deposits in place of the balance and without early repayments, and take the place of the planned ones in step 2 of `CALC-02`. Renewal = `estimated_renewal_rate`, or in the acute phase the lower of it and `renewal_rate` of the scenario. New business under stress = planned new business − planned maturities × `planned_renewal_rate` + maturities under stress × renewal. Term deposits under stress = those of the month before + the new business under stress − the part of the planned one that is not `new_term_deposits` − maturities under stress | [Decision on the term deposits](#decisions) |
| 3 | Run-off of a customer deposit item, in each month of the acute phase = opening balance at month 0 × `run_off_rate` / `acute_months`. It is added to the early repayments, and is zero after the phase | Management choice |
| 4 | For an item with a planned balance, steps 2 and 3 of `CALC-02` applied to the plan alone give the planned new business and early repayments. Opening stock left = max(0, opening stock left of the month before − planned maturities − planned early repayments), from the opening balance at month 0. Funding taken = planned balance − opening stock left. The opening stock leaves before the funding taken during the plan, maturities first | Management choice |
| 5 | Maturities under stress = the part of the planned maturities that is opening stock + the rest × share kept. Early repayments follow the same rule. Share kept = funding taken under stress / funding taken in the plan, both at the end of the month before, and zero when the second is zero | Management choice |
| 6 | New business under stress, in the acute phase = `renewal_rate` × (the lower of planned new business and planned maturities × maturities under stress / planned maturities + max(0, planned new business − planned maturities)). The first term is zero without planned maturities. Stressed balance = the one of the month before − maturities − early repayments + new business, all under stress. Funding taken under stress = stressed balance − opening stock left | Management choice |
| 7 | After the acute phase, gap = planned balance − stressed balance, at its last month. In the month k after it, stressed balance = max(opening stock left, planned balance − gap × max(0, 1 − k / `repo_return_months`)). With zero months, the gap closes in the first month | [Decision on the return](#decisions) |
| 8 | The stressed balance and the maturities under stress take the place of the planned ones in step 3 of `CALC-02`. The maturities of month 37 come from `maturities_after_plan`, by step 5 | Management choice |
| 9 | Extra drawings of a loan item, in each month of the acute phase = the lower of `extra_drawings` / `acute_months` and the undrawn lines available. They are added to its new business. What is not possible in a month is not moved to a later one | Management choice, [decision on the memo items](#decisions) |
| 10 | Margins of the downgrade = `downgrade_notches` × `margin_per_notch`, in month 1 only: a positive cash change of `other_assets`, so cash leaves. They are not returned inside the plan | Management choice |
| 11 | Haircut under stress = min(1, haircut + `extra_haircut`), in months 1 to 36, for the reserve securities of `DS-07` and the collateral of `DS-13`. It is the haircut of step 17 of `CALC-02`. Month 0 keeps the haircut of the plan, so the fall of the reserve shows in month 1. The haircuts of the liquidity buffer do not change | Management choice |

For example, a stock of 120 stays at 120 in the plan, with 30 that falls due and
is renewed each month. With a renewal of 50% in the acute phase:

| Month | Opening stock left | Maturities | New business | Stressed balance |
| --- | --- | --- | --- | --- |
| 1 | 90 | 30 | 15 | 105 |
| 2 | 60 | 30 | 15 | 90 |
| 3 | 30 | 30 | 15 | 75 |
| 4 | 0 | 30 | 15 | 60 |
| 5 | 0 | 15 | 7.5 | 52.5 |

In month 5 only funding taken during the plan is left, and half of it is there:
half of the planned 30 falls due. With a renewal of 100% the plan comes back
unchanged, and with 0% the stock ends in month 4.

Term deposits of 100 that all fall due and are renewed each month, with a
renewal of 60% in place of 100%, are 60, 36 and 21.6 at the end of the first
three months: the 40 that left in month 1 do not fall due again in month 2.

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Run-off of the deposits | `deposit_run_off` | Reporting currency | Customer deposit item, month | None |
| Term deposits under stress | `stressed_term_deposits` | Reporting currency | Customer deposit item, month | None |
| Change of the renewals: those under stress less the planned ones | `renewal_change` | Reporting currency | Customer deposit item, month | None |
| Stressed balance | `stressed_balance` | Reporting currency | Item with a planned balance, month | None |
| Maturities under stress | `stressed_maturities` | Reporting currency | Item with a planned balance, months 1 to 37; customer deposit item, months 1 to 36 | None |
| Extra drawings | `extra_drawings` | Reporting currency | Borrower item, month | None |
| Extra drawings not possible | `extra_drawings_not_possible` | Reporting currency | Borrower item, month | None |
| Margins posted | `margins_posted` | Reporting currency | Month | None |

**Limits and non-goals:**

- The run-off comes on top of the term deposits that are not renewed. The two
  rates must be set so that the same deposit is not lost twice.
- The early repayments of a customer deposit item do not say which are of term
  deposits, so none lowers the stock of step 2. The bank enters the maturities
  net of the early withdrawals that it plans. The run-off of step 3 does not
  lower that stock either.
- The extra drawings are not repaid inside the plan.
- The reserve securities pledged in the plan stay pledged when the repo that
  they back is not renewed: the cash leaves and the collateral does not come
  back. This understates the reserve, because the inputs do not say which
  securities back which funding.
- The market value of the securities does not change with the scenario: only
  their haircut does.
- No check says whether a scenario is severe enough, or worse than another one.
- The rate shock, the spreads and the deposit premium belong to
  [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14), and the receipts of the day and in other currencies to [#40](https://github.com/danielep71/K-FUNDING-PLAN/issues/40).

**Failure behaviour:** `scenario_status` holds one of these texts:

| Text | When |
| --- | --- |
| `COMPLETE` | Every step has its inputs |
| `INCOMPLETE DATA` | The scenario, or one of its rows, is missing |
| `INVALID INPUT` | The scenario is not in the list; the plan of a deposit item renews more than its new term deposits, or more of them fall due than there are; the planned maturities of a month exceed the planned balance before them, month 37 included |

Deposits that leave faster than they exist give a negative balance, which the
status of `CALC-02` reports: the inputs do not fit together, and none is cut to
hide it.

**Validation:** the row of `CALC-03` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="issuance-channels"></a>

### `CALC-04` Issuance channels and collateral pools

**Purpose:** how much of the planned issuance each of the nine channels can
place in each month, and which assets the secured channels use.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Planned issuance and retained issuance | `DS-04.new_business`, `DS-04.retained_issuance` of the nine items | Reporting currency |
| Channel enabled, by year | `DS-11.enabled` | Yes or no |
| Ceiling, largest issuance of a past year, windows, largest ticket | `DS-11.annual_ceiling`, `DS-11.past_issuance_maximum`, `DS-11.issuance_windows`, `DS-11.largest_ticket` | Reporting currency; number |
| Demand of the market, and share of it | `DS-11.market_size`, `DS-11.market_share` | Reporting currency; decimal fraction |
| Closure, access afterwards, cut of the collateral | `DS-16.closure_months`, `DS-16.access_after_reopening`, `DS-16.capacity_cut` | Months; decimal fraction |
| Free assets, haircut and overcollateralisation of each pool; use and haircut of a retained issue | `DS-13.available_amount`, `DS-13.haircut`, `DS-13.overcollateralisation`, `DS-13.retained_eligible`, `DS-13.retained_haircut` | Reporting currency; decimal fraction |
| Maturities and early repayments of the secured channels | `CALC-02`, [fields of the movements](#fields-of-the-movements) | Reporting currency |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | A channel that is disabled in a year places and retains nothing in it. An enabled channel needs every limit of `DS-11`: one that is missing gives `INCOMPLETE DATA`, never unlimited capacity | [Decision on the channels](#decisions) |
| 2 | Annual capacity = the lowest of `annual_ceiling`, `past_issuance_maximum`, `issuance_windows` × `largest_ticket`, and `market_size` × `market_share`, for the year of the plan | Management choice |
| 3 | Capacity left = annual capacity − issuance placed in the earlier months of the same year. What is left at the end of a year is not moved to the next | Management choice |
| 4 | Issuance asked for = 0 in months 1 to `closure_months`, and planned issuance × `access_after_reopening` afterwards | Management choice |
| 5 | `covered_bonds` uses the pool `COVER POOL`, `asset_backed_securities` the pool `SECURITISATION` and `other_secured_debt` the pool `OTHER`. No other channel uses assets, and no asset is in two pools | [Decision on the channels](#decisions) |
| 6 | Assets for each unit issued = (1 + `overcollateralisation`) / (1 − haircut under stress of the pool). When the haircut under stress is 1, the channel places and retains nothing | Management choice |
| 7 | Free assets of a pool = `available_amount` × (1 − `capacity_cut` of its channel) + assets released − assets used by the issues placed and retained, all since month 1. When a security matures, or is called or bought back, an issue of the plan releases the assets that it used, and a security of `DS-05` releases its amount × (1 + `overcollateralisation`) / (1 − `haircut` before the stress), or nothing when that haircut is 1. The releases of a month come before its issues. Free assets are never below zero | Management choice |
| 8 | Issuance placed = the lowest of the issuance asked for, `largest_ticket`, the capacity left and, for a secured channel, free assets / assets for each unit. It is the new business of the item and brings cash. What is not placed is never recovered later | Management choice |
| 9 | Retained issuance executed = the lower of `retained_issuance` and the free assets left after step 8 / assets for each unit. It uses the assets of the pool and changes no balance and no cash. It needs no investor, so steps 2 to 4 do not limit it, and it is renewed when it matures | `SRC-04`, §§47–49 |
| 10 | Value of the retained issues = sum, over the pools whose `retained_eligible` is true, of the retained issuance executed since month 1 × (1 − min(1, `retained_haircut` + `extra_haircut`)). Only an action can turn it into cash | Management choice |
| 11 | The issuance is calculated once, before the actions, and is the same before and after them. A transfer of `DS-10` between two items of debt is not an issue: no limit applies to it | Management choice |

For example, a pool with 1,000 of free assets, a haircut of 20% and an
overcollateralisation of 10% needs 1,100 / 800 = 1.375 for each unit, so it backs
issues of 727.27 at most. A retained issue of 200 uses 275 of the pool, and with
a haircut of 10% is worth 180 to a central bank, and nothing in cash.

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Annual capacity | `annual_issuance_capacity` | Reporting currency | Channel, year | None |
| Issuance placed | `issuance_placed` | Reporting currency | Channel, month | None |
| Issuance not placed | `issuance_not_placed` | Reporting currency | Channel, month: planned less placed | None |
| Retained issuance executed | `retained_issuance_executed` | Reporting currency | Secured channel, month | None |
| Free assets | `pool_free_assets` | Reporting currency | Pool, month, after the issues and before the actions | None |
| Value of the retained issues | `retained_issuance_value` | Reporting currency | Month, before the actions | None |

**Limits and non-goals:**

- One issue for each month and channel is assumed. The windows limit the amount of
  the year, not the number of its months with an issue.
- The demand of the market does not react to the price, and one channel does not
  take demand from another.
- An existing security releases assets at the ratio before the stress: the inputs
  do not hold the assets behind each security.
- The pools do not grow with new lending.
- Planned calls and buybacks happen in every scenario, even if the market is
  closed.
- A bank that has never issued has a past maximum of zero, and so no capacity,
  until an amount with its reason is entered.

**Failure behaviour:** `issuance_status` holds `COMPLETE`, `INCOMPLETE DATA` when
an enabled channel or a pool lacks an input, or `INVALID INPUT` when an input is
outside its range in the [data contract](DATA_CONTRACT.md).

**Validation:** the row of `CALC-04` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="emergency-actions"></a>

### `CALC-05` Emergency actions and their collateral

**Purpose:** the cash that each of the four actions brings, the collateral that
it pledges, by class of asset, and the month in which both go back.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Whether the scenario uses the actions | `DS-14.actions_enabled` | Yes or no |
| Item, start, amount, realisation, maturity and renewal of each action | `DS-17.item`, `DS-17.enabled`, `DS-17.start_month`, `DS-17.amount`, `DS-17.realisation_rate`, `DS-17.maturity_months`, `DS-17.renewed` | —; month; reporting currency; decimal fraction; months |
| Collateral of the action | `DS-17.collateral_source`, `DS-17.asset_class` | — |
| Reserve securities, by class | `DS-07.market_value`, `DS-07.pledged_market_value`, `DS-07.haircut` | Reporting currency; decimal fraction |
| Pool `OTHER` and retained issues | Outputs of [`CALC-04`](#issuance-channels), `DS-13.haircut` | Reporting currency; decimal fraction |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | An action is used when `enabled` and `actions_enabled` are both true. Otherwise its cash and its collateral are zero. An action that is used is used in full, whether or not there is a shortfall | Management choice |
| 2 | Amount requested = `amount` × `realisation_rate` | Management choice |
| 3 | Repayment month = `start_month` + `maturity_months`. The life of an action goes from its start to the month before its repayment, or to month 36 when it is later. A renewed action has a maturity and new business for the same amount in its repayment month and every `maturity_months` after it, and its life goes to month 36 | [Decision on the maturity of the actions](#decisions) |
| 4 | Free collateral of an action = its lowest value over the months of its life. By source: `RESERVE`, market value − pledged market value of the class; `OTHER`, free assets of the pool; `RETAINED`, value of the retained issues, already after its haircut. What another action has already taken in the same month is first deducted. The need of every issue of the plan therefore comes before that of an action | Management choice |
| 5 | `ADDITIONAL REPO` takes its collateral first, and `CENTRAL BANK FUNDING` from what is left, whatever their start | Management choice |
| 6 | Haircut of an action = the one under stress of its class in the start month, or of the pool `OTHER`; zero for `RETAINED`. Cash collected by a secured action = the lower of the amount requested and free collateral × (1 − haircut) | Management choice |
| 7 | Collateral pledged = cash collected / (1 − haircut), and zero when the haircut is 1. It never exceeds the free collateral | Identity |
| 8 | `TERM DEPOSITS` and `INSTITUTIONAL LOAN` need no collateral: cash collected = amount requested | Management choice |
| 9 | The cash collected is new business of the item of the action in its start month, and a maturity in its repayment month, by step 14 of `CALC-02`. The collateral from `RESERVE` raises the pledged market value of its class for the life of the action. At the repayment the collateral is free again | [Decision on the maturity of the actions](#decisions) |

For example, a central bank loan of 100 against securities with a haircut of 10%
pledges 111.11 of market value. The capacity falls by the 100 that those
securities were worth, and cash rises by 100: the net liquidity reserve does not
change. An action adds to the reserve only when its collateral was not in it.

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Amount requested | `action_requested` | Reporting currency | Action | None |
| Cash collected | `action_cash` | Reporting currency | Action | None |
| Amount not obtained | `action_not_obtained` | Reporting currency | Action: requested less collected | None |
| Amount outstanding | `action_outstanding` | Reporting currency | Action, month | None |
| Collateral pledged | `action_collateral` | Reporting currency | Action, month; market value for `RESERVE`, assets for `OTHER`, value after the haircut for `RETAINED` | None |
| Collateral left | `collateral_left` | Reporting currency | Class of reserve securities, pool `OTHER` and retained issues, month, after the actions | None |

**Limits and non-goals:**

- An action uses one source and one class. An action with several classes is
  several actions.
- A change of the haircut after the start asks for no more collateral.
- Whether a counterparty accepts a class, and how soon the cash arrives, need
  evidence outside the workbook. `DS-07.eligible` speaks of the counterbalancing
  capacity only, and does not stop a pledge.
- The cost of the actions belongs to [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14).

**Failure behaviour:** `actions_status` holds `COMPLETE`, `INCOMPLETE DATA` when an
action lacks an input, or `INVALID INPUT` when its item is not one of
[its items](#items-of-the-actions). An action that finds no collateral is not an
error: its amount not obtained says so.

**Validation:** the row of `CALC-05` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="reserve-and-shortfall"></a>

### `CALC-06` Funding gap, shortfall and survival days

**Purpose:** what the bank still has to fund each month, how far its reserve is
from the target, and for how many days it would last.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Net cash flow and net liquidity reserve | Outputs of [`CALC-02`](#balance-projection) | Reporting currency |
| Issuance placed, free assets of the pool `OTHER`, value of the retained issues | Outputs of [`CALC-04`](#issuance-channels) | Reporting currency |
| Collateral of the actions | Outputs of [`CALC-05`](#emergency-actions) | Reporting currency |
| Target reserve | `DS-02.target_reserve` | Reporting currency |
| Net outflow of a day, and its increase in the scenario | `DS-02.daily_absorption`, `DS-14.extra_daily_absorption` | Reporting currency |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | Funding need of a month = issuance placed − net cash flow, before the actions. A negative need is a surplus | Identity |
| 2 | Funding gap = funding need − issuance placed. Cumulative funding gap = sum of the gaps since month 1 | `SRC-06`, §159 |
| 3 | Shortfall = max(0, `target_reserve` − net liquidity reserve), before and after the actions | Management choice |
| 4 | Lowest reserve and largest shortfall = the worst month, and the first one when several are equal | `SRC-06`, §159 |
| 5 | Residual collateral = free assets of the pool `OTHER` × (1 − haircut under stress) + value of the retained issues, less what the actions have taken, each after its haircut. Before the actions nothing is taken | Management choice |
| 6 | Survival days = max(0, net liquidity reserve + residual collateral) / (`daily_absorption` + `extra_daily_absorption`), before and after the actions | `SRC-06`, §160(c) |

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Funding need | `funding_need` | Reporting currency | Month | None |
| Funding gap | `funding_gap` | Reporting currency | Month | None |
| Cumulative funding gap | `cumulative_funding_gap` | Reporting currency | Month | None |
| Shortfall against the target | `reserve_shortfall` | Reporting currency | Month, before and after the actions | None |
| Lowest reserve | `lowest_reserve` | Reporting currency | Whole plan, before and after the actions | None |
| Month of the lowest reserve | `lowest_reserve_month` | Month | As above | None |
| Residual collateral | `residual_collateral` | Reporting currency | Month, before and after the actions | None |
| Survival days | `survival_days` | Days | As above | None |

**Limits and non-goals:** the survival days spread one constant outflow over the
days that follow. They are not a cash flow by day, which is the ladder of
[#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14). The shortfall against the target is not the *cash shortfall* of
`CALC-02`: a bank can miss its target with positive cash, and lack cash with a
reserve above its target. The guideline asks for the measure of steps 2, 4 and 6;
their form is a management choice.

**Failure behaviour:** `reserve_status` holds `COMPLETE`, or `INCOMPLETE DATA` when
an input is missing. `survival_days_status` holds `COMPLETE`, or `NO DENOMINATOR`
when the outflow of a day is zero.

**Validation:** the row of `CALC-06` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="memo-items"></a>

### `CALC-07` Memo items

**Purpose:** the [memo items](EBA_MAP.md#memo-items) of the EBA tables that no
balance gives. The LCR and the NSFR read the first.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Undrawn lines at month 0, and plan of the lines | `DS-03.opening_undrawn_lines`, `DS-09.new_lines`, `DS-09.reopened_lines`, `DS-09.drawings`, `DS-09.closed_lines` | Reporting currency |
| Extra drawings | Step 9 of [`CALC-03`](#scenario-and-stress) | Reporting currency |
| Balances of the deposits, and guaranteed share | `closing_balance` of `CALC-02`, `DS-03.guaranteed_share` | Reporting currency; decimal fraction |
| Securities outstanding, and their dates | `DS-05.carrying_amount`, `DS-05.issue_date`, `DS-05.maturity_date`, `DS-05.first_call_date`, `DS-05.early_repayment_month` | Reporting currency; date |
| Issues placed, with their maturity and first call | `CALC-04`, `DS-11.original_maturity_years`, `DS-11.first_call_years` | Reporting currency; years |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | Undrawn lines of a loan item = undrawn lines of the month before + new lines + reopened lines − planned drawings − closed lines − extra drawings | Identity |
| 2 | Undrawn lines available for the extra drawings of a month = the lowest undrawn lines of the plan alone, from that month to month 36 − the extra drawings of the months before. The plan alone is step 1 without its last term. A line that the plan draws or closes later is therefore not available | [Decision on the memo items](#decisions) |
| 3 | Guaranteed deposits = sum, over the deposit items, of closing balance × `guaranteed_share`. Unguaranteed deposits = sum of the same balances − guaranteed deposits | `SRC-04`, §§22–44 |
| 4 | Reference maturity of a security = its original maturity or, when earlier, the time from its issue to its first call date; an instrument without either is perpetual, and counts as longer than three years. Debt with a long original maturity = sum of the securities outstanding whose reference maturity is three years or more: those of `DS-05` until they mature or are repaid early, and the issues placed. An issue has the original maturity of `DS-11` for the year in which it was placed. Time never moves a security out of it | `SRC-04`, §§22–44 |
| 5 | A memo item enters no total, no aggregate and no balance check | [Decision on the memo items](#decisions) |

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Undrawn lines | `undrawn_credit_lines` | Reporting currency | Borrower item, month | None |
| Guaranteed deposits | `guaranteed_deposits` | Reporting currency | Month, before and after the actions | None |
| Unguaranteed deposits | `unguaranteed_deposits` | Reporting currency | As above | None |
| Debt with a long original maturity | `long_original_maturity_debt` | Reporting currency | Month | None |

**Limits and non-goals:** the guaranteed share stays constant, also when deposits
leave: in a run the unguaranteed part leaves first, so the guaranteed amount is
understated. A security that moves to another item keeps its reference maturity.
The loss allowance, the other memo item, is step 6 of `CALC-02`.

**Failure behaviour:** `memo_items_status` holds `COMPLETE`, `INCOMPLETE DATA` when an
input is missing, or `INVALID INPUT` when the undrawn lines of the plan
alone are negative, which rule `DV-07` of the [data contract](DATA_CONTRACT.md)
already rejects at the import.

**Validation:** the row of `CALC-07` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="lcr"></a>

### `CALC-08` LCR and liquidity buffer

**Purpose:** a management projection of the liquidity coverage ratio at each
month-end, before and after the actions, and the bridge from the net liquidity
reserve to the liquidity buffer. It does not replace the regulatory calculation.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Cash position, balances and net liquidity reserve | Outputs of [`CALC-02`](#balance-projection) | Reporting currency |
| Cash outside the reserve, other outflows and inflows of 30 days | `DS-08.cash_outside_reserve`, `DS-08.other_outflows_30_days`, `DS-08.inflows_30_days` | Reporting currency |
| Reserve securities and haircut in the buffer, by class | `DS-07.market_value`, `DS-07.pledged_market_value`, `DS-06.buffer_haircut` | Reporting currency; decimal fraction |
| Outflow rates and shares of each funding item | `DS-03.outflow_rate`, `DS-03.guaranteed_share`, `DS-03.guaranteed_outflow_rate`, `DS-03.operational_share`, `DS-03.operational_outflow_rate` | Decimal fraction |
| Outflow rate of the undrawn lines | `DS-03.undrawn_outflow_rate` | Decimal fraction |
| Maturities under stress, months 2 to 37 | Outputs of [`CALC-03`](#scenario-and-stress) | Reporting currency |
| Maturities and early repayments of the long-term debt, months 2 to 37 | `DS-05`, and the issues placed by [`CALC-04`](#issuance-channels) | Reporting currency |
| Undrawn lines | Output of [`CALC-07`](#memo-items) | Reporting currency |
| Amounts and collateral of the actions, and their outflow rate | Outputs of [`CALC-05`](#emergency-actions), `DS-17.outflow_rate` | Reporting currency; decimal fraction |
| Cap on the inflows | `DS-02.inflow_cap` | Decimal fraction |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | Cash in the buffer = max(0, cash position − cash outside the reserve). It is a level 1 asset. A cash shortfall enters neither the buffer nor the outflows | `SRC-02`, Article 10(1)(a)–(b) |
| 2 | Amount of a class in the buffer = (market value − pledged market value, actions included) × (1 − `buffer_haircut`). The amount of `NOT HQLA` is zero whatever its haircut. The buffer admits a class other than `NOT HQLA` with a `buffer_haircut` below 1 | `SRC-02`, Articles 7(2) and 9 |
| 3 | A = cash in the buffer + `LEVEL 1`; B = `LEVEL 1 COVERED BONDS`; C = `LEVEL 2A`; D = `LEVEL 2B`, each after step 2. Excess = A + B + C + D − the lowest of A + B + C + D, 100/30 × A, 100/60 × (A + B) and 100/85 × (A + B + C). Liquidity buffer = A + B + C + D − excess. The class `NOT HQLA` never enters | `SRC-02`, Article 17(1) and (3), and Annex I |
| 4 | Outflow of a customer deposit item = its balance, less what the actions added, × (guaranteed share × its rate + operational share × its rate + the rest × `outflow_rate`). The operational share exists only for `other_financial_corporations_deposits`, whose rest starts from 100% | `SRC-02`, Articles 24, 25, 27, 28(1) and 31a(1) |
| 5 | Outflow of an item with a planned balance = its maturities under stress of the next month × its rate; the rate of `central_bank_deposits` and `interbank_funding` is weighted by the guaranteed share as in step 4. A planned renewal does not reduce it | `SRC-02`, Articles 22(2)(b), 28(3) and 31a(1) |
| 6 | Outflow of a long-term debt item = its maturities and early repayments of the next month, transfers left out, × `outflow_rate` | `SRC-02`, Articles 22(2)(b) and 31a(1) |
| 7 | Outflow of an action = the amount outstanding × its `outflow_rate`, at the month-end before a repayment month, a renewed one included, and zero at any other. No other step counts it | `SRC-02`, Article 28(3) |
| 8 | Outflow of the undrawn lines = undrawn lines of each loan item × `undrawn_outflow_rate` | `SRC-02`, Article 31 |
| 9 | Total outflows = sum of steps 4 to 8 + `other_outflows_30_days`, which holds what no other step gives, such as derivatives and collateral needs | `SRC-02`, Article 22 |
| 10 | Inflows counted = the lower of `inflows_30_days` and `inflow_cap` × total outflows | `SRC-02`, Article 33(1) and Annex II |
| 11 | LCR = liquidity buffer / (total outflows − inflows counted) | `SRC-02`, Article 4(1) |
| 12 | Steps 1 to 11 run before and after the actions. Within 30 days means the next month of the plan; at month 36 it is month 37 | [Decisions on the LCR](#decisions) |
| 13 | Liquidity buffer − net liquidity reserve = the sum of these lines: cash that only the reserve counts, max(0, cash outside the reserve − cash position); for a class that only the reserve admits, − free market value × liquidity weight; for one that only the buffer admits, + free market value × (1 − `buffer_haircut`); for one that both admit, free market value × (1 − `buffer_haircut` − liquidity weight); and − excess. The liquidity weight is that of step 17 of `CALC-02`. Buffer difference = the left side − the sum of the lines, and is zero within the monthly tolerance | Identity |

For example, with cash of 50, level 1 of 100, level 2A of 200 and level 2B of
60, all after the haircut, the sum is 410. The three caps give 500, 250 and
411.76. The buffer is 250 and the excess 160: 60% of 250 is the 150 of level 1.

In step 13, the first line is the negative cash of the reserve, which the buffer
does not hold. The cash outside the reserve is in neither measure.

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Cash in the buffer | `buffer_cash` | Reporting currency | Month, before and after the actions | None |
| Amount in the buffer before the caps | `buffer_class_amount` | Reporting currency | Class of asset, month, before and after the actions | None |
| Excess over the caps | `buffer_excess` | Reporting currency | Month, before and after the actions | None |
| Liquidity buffer | `liquidity_buffer` | Reporting currency | As above | None |
| Outflows of the deposits | `outflow_deposits` | Reporting currency | As above | None |
| Outflows of the maturing funding | `outflow_maturing_funding` | Reporting currency | As above: steps 5 and 6 | None |
| Outflows of the actions | `outflow_actions` | Reporting currency | As above | None |
| Outflows of the undrawn lines | `outflow_undrawn_lines` | Reporting currency | As above | None |
| Total outflows | `total_outflows` | Reporting currency | As above | None |
| Inflows counted | `inflows_counted` | Reporting currency | As above | None |
| Net outflows | `net_outflows` | Reporting currency | As above | None |
| LCR | `lcr` | Decimal fraction | As above | None |
| Bridge, cash | `bridge_cash` | Reporting currency | As above | None |
| Bridge, assets that only the reserve admits | `bridge_reserve_only` | Reporting currency | Class of asset, month, before and after the actions | None |
| Bridge, assets that only the buffer admits | `bridge_buffer_only` | Reporting currency | As above | None |
| Bridge, different haircuts | `bridge_haircuts` | Reporting currency | As above | None |
| Buffer difference | `buffer_difference` | Reporting currency | Month, before and after the actions | None |

The line of the caps is `buffer_excess`, with a minus sign.

**Limits and non-goals:**

- Eligibility, operational requirements, currency and the exemptions from the cap
  on the inflows are not checked. The class and the haircut are inputs.
- The caps use the amounts of the month-end. Article 17(2) asks for them after the
  unwind of the secured transactions that mature within 30 days, which needs the
  securities behind each repo.
- A customer deposit counts for its whole balance. The regulation leaves out a
  term deposit that cannot leave within 30 days: the inputs do not hold it, so the
  outflow is overstated, never understated.
- `cash` can hold demand deposits at other banks, which are not level 1 assets. The
  bank enters them in the cash outside the reserve, and in the inflows.
- The rate of a repo follows its counterparty and collateral, and is an input.
  `DS-03.collateral_is_hqla` and `DS-17.collateral_is_hqla` are shown beside it.
- An issue of the bank itself is never in the buffer: Article 7(3) excludes it.
- In a month with a cash shortfall the ratio describes a bank that has already
  failed to pay, and must not be read alone: step 9 of
  [`CALC-11`](#checks-and-outcomes) makes its outcome a breach.
- The inflows do not change with the scenario or with the actions.

**Failure behaviour:** `lcr_status` holds one of these texts:

| Text | When |
| --- | --- |
| `COMPLETE` | The ratio has a value |
| `NO DENOMINATOR` | The net outflows are zero. They are never negative |
| `INCOMPLETE DATA` | An input is missing |
| `INVALID INPUT` | The guaranteed and operational shares of an item add up to more than 1 |
| `NOT RECONCILED` | The buffer difference is above the monthly tolerance |

**Validation:** the row of `CALC-08` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="nsfr"></a>

### `CALC-09` NSFR

**Purpose:** a management projection of the net stable funding ratio at each
month-end, before and after the actions, with one average factor for each item.
It does not replace the regulatory calculation.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Balances of every item and class | Outputs of [`CALC-02`](#balance-projection) | Reporting currency |
| Factor of each item, of each class and of the undrawn lines | `DS-03.stable_funding_factor`, `DS-06.stable_funding_factor`, `DS-03.undrawn_stable_funding_factor` | Decimal fraction |
| Undrawn lines | Output of [`CALC-07`](#memo-items) | Reporting currency |
| Amount, repayment month and pledged reserve securities of each action | Outputs of [`CALC-05`](#emergency-actions) | Reporting currency; month |
| Market value of each class | `DS-07.market_value` | Reporting currency |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | Residual maturity of an action at a month = its next repayment month − that month, in months. A renewal is not counted before it happens | `SRC-09`, Articles 428j(1) and 428o(e) |
| 2 | Factor of the cash of an action = 1 when its residual maturity is 12 months or more. Below, it is the factor of the item for `household_deposits`, `corporate_deposits` and `government_deposits`; for any other item, 0.5 from 6 months and 0 under 6 | `SRC-09`, Articles 428k(3)(c), 428l, 428m, 428n and 428o(e) |
| 3 | Available stable funding = sum, over the liability items and equity, of (balance − what the actions added) × factor of the item + sum of the amounts outstanding of the actions × the factor of step 2. A negative equity counts with its sign | `SRC-09`, Article 428i |
| 4 | Share of a class pledged by an action = its pledged market value / market value of the class, and zero when the second is zero. Its factor is the higher of the factor of the class and 1 when the residual maturity of the action is 12 months or more, 0.5 from 6 months, and 0 under 6 | `SRC-09`, Articles 428p(4), 428ad(f) and 428ah(1)(a) |
| 5 | Required stable funding = sum, over the asset items except `reserve_securities`, of balance × factor of the item + sum, over the classes, of carrying amount × (share pledged by each action × its factor + the rest × factor of the class) + undrawn lines × their factor | `SRC-09`, Article 428p(1) |
| 6 | NSFR = available stable funding / required stable funding, before and after the actions | `SRC-09`, Article 428b(1) |

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Available stable funding | `available_stable_funding` | Reporting currency | Month, before and after the actions | None |
| Required stable funding | `required_stable_funding` | Reporting currency | As above | None |
| NSFR | `nsfr` | Decimal fraction | As above | None |

**Limits and non-goals:**

- The factor of an item is an average, given by the bank and constant. It does not
  follow the residual maturity of loans and debt, so a bond keeps its factor in its
  last year. The factors of the loans include their encumbrance at month 0, and do
  not change when a pool backs a new issue or an action.
- The securities pledged in the plan keep the factor of free ones, as Article
  428p(4) does under six months.
- The *cash shortfall* and the *result outside cash* of `CALC-02` are in neither
  part. In `LIQUIDITY ONLY` mode equity holds a result with no asset beside it, so a
  profit raises the ratio a little.
- The derivatives count item by item, not on the net amount of Articles 428k(4) and
  428ah(2).

**Failure behaviour:** `nsfr_status` holds `COMPLETE`, `INCOMPLETE DATA` when an input
is missing, or `NO DENOMINATOR` when the required stable funding is zero or
negative.

**Validation:** the row of `CALC-09` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="other-indicators"></a>

### `CALC-10` Other indicators

**Purpose:** five management indicators of the structure of the funding, at each
month-end.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Balances and total assets | Outputs of [`CALC-02`](#balance-projection) | Reporting currency |
| Groups of items | `DS-19`: `customer_loans`, `customer_deposits` | — |
| Encumbered assets at month 0, pledged securities | `DS-02.other_encumbered_assets`, `DS-07.pledged_market_value`, `DS-07.market_value` | Reporting currency |
| Assets used and released by the pools, collateral of the actions, margins | `CALC-04`, `CALC-05`, `CALC-03` | Reporting currency |
| Share of the ten largest depositors | `DS-08.top_10_share` | Decimal fraction |
| Risk exposure, density, eligible resources and target | `DS-02.trea`, `DS-02.rwa_density`, `DS-02.eligible_resources`, `DS-02.mrel_trea_target` | Reporting currency; decimal fraction |
| Eligible debt, outstanding and new | `DS-05.mrel_eligible`, `DS-05.maturity_date`, `DS-05.early_repayment_month`, `DS-11.mrel_eligible_share`, `DS-11.original_maturity_years` | —; date; decimal fraction; years |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | Loan to deposit = `customer_loans` / `customer_deposits` | Management choice |
| 2 | Wholesale funding = sum of the funding items that are not in `customer_deposits`. Wholesale share = wholesale funding / sum of all the funding items. Equity, derivatives and other liabilities are not funding here | Management choice |
| 3 | Encumbered assets = `other_encumbered_assets` + for each class, carrying amount × pledged market value / market value, actions included, and zero when the market value is zero + assets used by the issues placed and retained since month 1 − assets released + assets of the pool `OTHER` pledged by the actions + margins posted since month 1 | Management choice |
| 4 | Encumbrance = encumbered assets / total assets | Management choice |
| 5 | Top 10 depositors = `top_10_share` × `corporate_deposits` / `customer_deposits` | Management choice |
| 6 | Risk exposure = `trea` + (`customer_loans` − `customer_loans` at month 0) × `rwa_density` | Management choice |
| 7 | A security counts in the eligible resources while its maturity date is on or after the same day of the next year as the month-end, 28 February for a 29 February; a perpetual one always does | `SRC-09`, Article 72c(1) |
| 8 | Eligible resources = `eligible_resources` − securities of `DS-05` with `mrel_eligible` that step 7 no longer counts or that are repaid early + issues placed × `mrel_eligible_share`, while step 7 counts them. The share and the maturity of an issue are those of `DS-11` for the year in which it was placed. A security that step 7 does not count at month 0 is not deducted: the opening amount leaves it out already | Management choice |
| 9 | MREL on risk exposure = eligible resources / risk exposure. MREL margin = the ratio − `mrel_trea_target` | Management choice |

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Loan to deposit | `loan_to_deposit` | Decimal fraction | Month, before and after the actions | None |
| Wholesale share | `wholesale_share` | Decimal fraction | As above | None |
| Encumbered assets | `encumbered_assets` | Reporting currency | As above | None |
| Encumbrance | `encumbrance` | Decimal fraction | As above | None |
| Top 10 depositors | `top_10_depositors` | Decimal fraction | As above | None |
| Risk exposure | `risk_exposure` | Reporting currency | Month | None |
| Eligible resources | `eligible_resources_projected` | Reporting currency | Month | None |
| MREL on risk exposure | `mrel_on_trea` | Decimal fraction | Month | None |
| MREL margin | `mrel_on_trea_margin` | Decimal fraction | Month | None |

**Limits and non-goals:**

- The own funds inside the eligible resources stay constant. The projection of
  capital is the bridge of [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14).
- A security with an incentive to call, or that its holder can ask back, counts to
  that date under Article 72c(2) and (3). The bank enters it with
  `mrel_eligible` false when that date is less than a year away.
- The retained issues are encumbered from their issue, also when no action pledges
  them. The securities pledged in the plan stay encumbered when their repo is not
  renewed, as in [`CALC-03`](#scenario-and-stress).
- The ten largest depositors do not leave faster than the others.

**Failure behaviour:** `indicators_status` holds `COMPLETE` or `INCOMPLETE DATA`. A
group of `DS-19` without a row is missing data, never a sum of zero: rule `DV-14`
of the [data contract](DATA_CONTRACT.md) refuses it at the import. Each
of `loan_to_deposit_status`, `wholesale_share_status`, `encumbrance_status`,
`top_10_depositors_status` and `mrel_on_trea_status` holds `COMPLETE`, or
`NO DENOMINATOR` when its denominator, step by step the customer deposits, the
funding, the total assets, the customer deposits again and the risk exposure, is
zero or negative.

**Validation:** the row of `CALC-10` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

<a id="checks-and-outcomes"></a>

### `CALC-11` Checks and outcomes

**Purpose:** say whether the results can be used, and where each indicator stands
against its limit. A failed check is an error of the calculation or of its data; a
breach is a result.

**Inputs:**

| Input | Dataset and field | Unit |
| --- | --- | --- |
| Results of every contract above, the cash shortfall of `CALC-02` included | Their outputs and status texts | As stated there |
| Limit, warning and direction of each indicator | `DS-18.limit`, `DS-18.warning`, `DS-18.direction` | Unit of `DS-18.unit` |
| Monthly tolerance | `DS-02.monthly_tolerance` | Reporting currency |

**Rules:**

| Step | Rule | Source |
| --- | --- | --- |
| 1 | Balance: in every month, before and after the actions, the closing balances are added again into the two sides, and the balance difference is calculated again with *result outside cash* and the cash shortfall, by step 15 of `CALC-02`. It equals the opening one | Identity |
| 2 | Stocks: for every item, except `cash`, balance of month 36 − balance of month 0 = sum of its movements of 36 months. The cash position of month 36 − the one of month 0 = sum of the net cash flows. In every month `cash` − cash shortfall = cash position, and one of the first two is zero. No closing balance other than equity is negative | Identity |
| 3 | Bridges: the reserve difference and the buffer difference are zero | Identity |
| 4 | Collateral: in every month, for each class, the collateral of the actions + the pledged market value of the plan ≤ market value; for each pool, free assets − the assets that the actions pledge ≥ 0; for the retained issues, value pledged ≤ value | Identity |
| 5 | Issuance: in every month, for each channel, issuance placed ≤ planned issuance, and the sum of a year ≤ its annual capacity | Identity |
| 6 | Credit lines: the undrawn lines are never negative | Identity |
| 7 | An amount passes a check within the monthly tolerance. When a check fails, every result of the scenario is withdrawn | Management choice |
| 8 | Outcome of an indicator in a month: for a `MINIMUM`, `BREACH` below the limit, `WARNING` from the limit to below the warning, `WITHIN LIMIT` from the warning up; for a `MAXIMUM`, the opposite. A value equal to the limit is not a breach, and one equal to the warning is within the limit | Management choice |
| 9 | The outcome reads the value after the actions. When the LCR before the actions is below its limit, its outcome is at least `WARNING`, with a note that it depends on the actions. In a month with a cash shortfall, the outcome of the LCR is `BREACH` whatever its value: after the actions that is its outcome, and before them it counts as a ratio below its limit | [Decisions on the LCR](#decisions) |
| 10 | An indicator without a value has the outcome `NOT CALCULATED`, which never counts as within the limit. `LIQUIDITY RESERVE` is the net liquidity reserve, and `FUNDING COST` has no value until the contract of [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) gives it one | Management choice |
| 11 | Outcome of the plan, for each indicator = the worst of its months, in the order `BREACH`, `NOT CALCULATED`, `WARNING`, `WITHIN LIMIT`, with the first month that has it. No total score adds the indicators | Management choice |

**Outputs:**

| Output | Quantity | Unit | Scope | Rounding |
| --- | --- | --- | --- | --- |
| Largest difference of a check | `check_difference` | Reporting currency | Check of steps 1 to 6 | None |
| Distance from the limit | `limit_distance` | Unit of the indicator | Indicator, month; positive on the side allowed | None |
| Months in breach | `months_in_breach` | Number | Indicator | None |
| First month of the outcome of the plan | `first_outcome_month` | Month | Indicator | None |

For example, a buffer of 300 and net outflows of 250 give an LCR of 120%. With a
cash shortfall of 400 the bank has already failed to pay, and the ratio does not
say so: neither its buffer nor its outflows hold the 400. The value stays 120%
and the outcome is `BREACH`. An action that brings 100 of cash against 100 of the
buffer then lowers the ratio to 80%, while the shortfall falls to 300.

**Limits and non-goals:** the checks show that the results agree with each other
and with their inputs, not that the inputs are right. The dashboard, its further
checks and the opinion belong to [#41](https://github.com/danielep71/K-FUNDING-PLAN/issues/41).

**Failure behaviour:** `checks_status` holds `COMPLETE`, or `CHECK FAILED` with the
check, the month and the difference. `limit_outcome_status` holds, for each
indicator, `WITHIN LIMIT`, `WARNING`, `BREACH` or `NOT CALCULATED`.

**Validation:** the row of `CALC-11` in the
[validation matrix](VALIDATION_PLAN.md#validation-matrix) and the rows of its
steps in the [traceability table](VALIDATION_PLAN.md#traceability).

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
| 2026-12-30 | Funding that is not renewed leaves as it falls due. The stock at month 0 matures by contract, and what was taken during the plan matures in the share that the stress has kept | The renewal rate is a share of the maturities. Applying it to the whole stock would take away in one month funding that is not due yet, and taking the planned maturities in full would make funding mature that was never renewed | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | A term deposit that is not renewed leaves once. The later maturities fall with the share of the term deposits taken during the plan that is still there | With the planned maturities in full, the same deposit went out again each time it would have fallen due, and short deposits ended below zero | [#89](https://github.com/danielep71/K-FUNDING-PLAN/issues/89) |
| 2026-12-30 | After the acute phase every item with a planned balance returns to its plan in the steps of the repo, not the repo alone | The reason of 2026-12-23 holds for interbank and short-term funding too: an immediate return is a cash inflow that nothing supports | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | In the acute phase a term deposit is renewed at the lower of the independent estimate and the rate of the scenario | A scenario must not renew more than the central case, and the data contract gives both rates | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | The access after the reopening reduces the issuance that was planned, not the ceilings. What is not placed is never recovered | A share of a wide ceiling would leave a small plan untouched, and the stress would show nothing | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | An issue of the plan takes its collateral before any action. An action can pledge only what is free in every month of its life, and the additional repo comes before the central bank | The same asset would otherwise back an issue and an action in different months, and the issuance would change with the actions | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | A retained issue uses the assets of its pool, brings no cash, and is collateral for the actions only, when its pool says that it is eligible and after its own haircut | The bank cannot sell to itself. The issue becomes liquidity only when a central bank lends against it | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | The extra haircut of a scenario lasts for the whole plan and does not change the haircuts of the liquidity buffer | A rise of the reserve at the end of the acute phase would come from no cash. The haircuts of the buffer come from the regulation | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | The LCR reads a buffer built by class of asset, with its haircuts and caps, and not the net liquidity reserve. A bridge explains the difference | The reserve holds assets that the buffer does not admit, and has no caps | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | In the NSFR the cash of an action and the collateral that it pledges follow the residual maturity of the action. Every other item keeps one average factor | A 12-month loan is stable funding on its first day and not in its last six months. The inputs hold no residual maturity for the other items | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | A ratio without a denominator has no value and is never within the limit | A blank or a zero can be read as a good result | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | The outcome of the LCR is a breach in every month with a cash shortfall. The ratio itself does not change | The shortfall is in no ratio, so the LCR of a bank that cannot pay could be within its limit, and an action that lowers the shortfall could look like a loss of liquidity | [#77](https://github.com/danielep71/K-FUNDING-PLAN/issues/77) |
