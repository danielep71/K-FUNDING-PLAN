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
