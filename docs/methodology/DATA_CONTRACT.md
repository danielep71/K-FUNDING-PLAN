# 🧾 Data contract

This contract defines every input the workbook accepts: where it comes from,
its layout and units, what makes it invalid, and how an import is traced.
The [calculation contracts](CALCULATION_CONTRACTS.md) refer to its datasets
and fields by name.

`DS-02` to `DS-19` are the inputs of the core engine: the balance sheet, the
plan, the issuance channels, the scenarios, the actions and the limits. The
inputs of the other analyses come with their contracts, in
[#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) and [#40](https://github.com/danielep71/K-FUNDING-PLAN/issues/40).

## Datasets

This table and the field tables are rendered from the
[machine-readable contract](#machine-readable-contract).

<!-- BEGIN generated: data-contract-datasets -->
| ID | Description | Provider | Frequency | Granularity | File or sheet | Encoding |
| --- | --- | --- | --- | --- | --- | --- |
| *Illustrative:* `DS-01` | Example positions | Upstream system or manual input | Per reporting date | One row per position | `positions.csv` | `UTF-8` |
| `DS-02` | Plan settings and single parameters | Bank and independent assessment | Once per plan | One row | `plan_settings.csv` | `UTF-8` |
| `DS-03` | Opening balances and coefficients of each item | Bank and independent assessment | Once per plan | One row per item of the balance sheet, `reserve_securities` excluded | `balance_items.csv` | `UTF-8` |
| `DS-04` | Monthly plan of each item | Bank | 36 months per plan | One row per item and month, `cash` and `reserve_securities` excluded | `item_plan.csv` | `UTF-8` |
| `DS-05` | Long-term debt securities outstanding | Bank | Once per plan | One row per security | `debt_securities.csv` | `UTF-8` |
| `DS-06` | Classes of the liquidity reserve | Bank and independent assessment | Once per plan | One row per class of asset | `reserve_classes.csv` | `UTF-8` |
| `DS-07` | Monthly plan of the liquidity reserve | Bank | 37 dates per plan | One row per class of asset and month, month 0 included | `reserve_plan.csv` | `UTF-8` |
| `DS-08` | Monthly amounts of the whole bank | Bank | 37 dates per plan | One row per month, month 0 included | `month_plan.csv` | `UTF-8` |
| `DS-09` | Monthly plan of the committed credit lines | Bank | 36 months per plan | One row per type of borrower and month | `credit_line_plan.csv` | `UTF-8` |
| `DS-10` | Transfers between items without cash | Bank | As they occur | One row per transfer; the file can hold the header only | `transfers.csv` | `UTF-8` |
| `DS-11` | Issuance channels | Bank and independent assessment | 3 years per plan | One row per channel and year of the plan | `channels.csv` | `UTF-8` |
| `DS-12` | Investors of each channel | Bank | Once per plan | One row per channel and type of investor | `investor_shares.csv` | `UTF-8` |
| `DS-13` | Collateral outside the liquidity reserve | Bank | Once per plan | One row per pool | `collateral_pools.csv` | `UTF-8` |
| `DS-14` | Factors of each scenario | Independent assessment | Once per assessment | One row per scenario | `scenarios.csv` | `UTF-8` |
| `DS-15` | Behaviour of each item in each scenario | Independent assessment | Once per assessment | One row per scenario and item | `scenario_items.csv` | `UTF-8` |
| `DS-16` | Market access in each scenario | Independent assessment | Once per assessment | One row per scenario and channel | `scenario_channels.csv` | `UTF-8` |
| `DS-17` | Emergency actions | Bank and independent assessment | Once per plan | One row per action | `actions.csv` | `UTF-8` |
| `DS-18` | Limits and warnings | Bank | Once per plan | One row per indicator | `limits.csv` | `UTF-8` |
| `DS-19` | Groups of items for the calculations and the reports | Independent assessment | Once per plan | One row per group and item | `aggregates.csv` | `UTF-8` |
<!-- END generated: data-contract-datasets -->

A name with an extension is a file; one without is a sheet. *Encoding* is the
encoding the workbook reads a file in, as a Python codec name such as `UTF-8`
or `cp1252`. For a file, an empty cell (`null` in the contract) means UTF-8; a
sheet has no encoding, and its cell is always empty. The
[file-based test cases](TEST_CASES.md#file-based-cases) hold only these files.
Outside an `invalid` case, each decodes in its dataset's encoding; an
`invalid` case may hold one that does not, because that is what it tests.

## File format

State, for each delimited text file the workbook imports, its encoding,
delimiter and decimal separator in `data-contract.json`. The rest of the
format is fixed, so that the [reference validator](#reference-validator) and
the workbook read a file the same way. In outline:

- dates are ISO 8601, `YYYY-MM-DD`;
- the first row is a header that names each column by its field name, and
  the columns may come in any order;
- a missing value is an empty cell, kept distinct from zero;
- a cell may be quoted with double quotes.

The [reference validator](#reference-validator) section gives the complete
rules, including how numbers and booleans are written, the line endings, a
blank line and a byte order mark.

A provider file in another format is converted before it reaches the
workbook, and the conversion is recorded as a *Decision* below.

## Conventions of the fields

- **Amounts** are in the reporting currency of `DS-02`, in units and not in
  thousands. A field with no lower limit can be negative, and its note says
  what a minus sign means. Any other amount is zero or more, and the name of
  the field says its direction.
- **Months** are numbers from 1 to 36, and month 0 is the reference date of
  `DS-02`. Every date and label of the plan follows from it.
- **Rates and shares** are decimal fractions: 0.05 is 5%. Shocks and spreads
  are in basis points, and their unit says so.
- **Zero is a value and an empty cell is not.** A bank that does not use an
  instrument enters zero. An empty optional cell means *not given* or *not
  applicable*; the rules of the dataset say where a value is required and
  where it has no meaning.
- **EBA row** is the row of the [EBA map](EBA_MAP.md) that the value belongs
  to, alone or with other values. *Row of the item* means the row that the map
  gives to the item of the record, or to its yield or cost. A dash marks a
  field outside the EBA templates. The column is the year, or the date at its
  end, and follows from the reference date and from the aggregation.
- **Origin** says who answers for the value: *set by the model*, *given by the
  bank*, *contractual*, *derived from other data*, *estimated*, or *assumption
  of the assessment*.
- **Aggregation** says how months become a year. The rules are those of the
  [EBA map](EBA_MAP.md#columns-signs-and-annual-values), plus those for a value
  that has no year.

<a id="lists-of-values"></a>

## Lists of values

Fields and rules share these lists. The items are those of the
[EBA map](EBA_MAP.md#model-items); `reserve_securities` is in none of them,
because `DS-06` and `DS-07` hold it by class of asset.

<!-- BEGIN generated: data-contract-lists -->
| List | Values |
| --- | --- |
| `balance_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans`, `cash`, `derivative_assets`, `other_securities`, `equity_instruments`, `other_assets`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt`, `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt`, `derivative_liabilities`, `other_liabilities`, `equity` |
| `monthly_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans`, `derivative_assets`, `other_securities`, `equity_instruments`, `other_assets`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt`, `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt`, `derivative_liabilities`, `other_liabilities`, `equity` |
| `loan_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans` |
| `non_loan_items` | `cash`, `derivative_assets`, `other_securities`, `equity_instruments`, `other_assets`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt`, `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt`, `derivative_liabilities`, `other_liabilities`, `equity` |
| `borrower_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans` |
| `rated_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans`, `central_bank_loans`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt` |
| `funding_items` | `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt`, `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt` |
| `deposit_items` | `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `interbank_funding`, `central_bank_deposits` |
| `customer_deposit_items` | `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits` |
| `planned_balance_items` | `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt` |
| `maturity_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans`, `other_securities`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt` |
| `new_business_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans`, `other_securities`, `equity_instruments`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt`, `equity` |
| `early_repayment_items` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans`, `central_bank_loans`, `reverse_repo_loans`, `other_securities`, `equity_instruments`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits` |
| `cash_change_items` | `derivative_assets`, `derivative_liabilities`, `other_assets`, `other_liabilities`, `equity` |
| `non_cash_change_items` | `other_securities`, `equity_instruments`, `derivative_assets`, `derivative_liabilities`, `other_assets`, `other_liabilities` |
| `transfer_items` | `derivative_assets`, `other_securities`, `equity_instruments`, `other_assets`, `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt`, `derivative_liabilities`, `other_liabilities` |
| `channels` | `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt` |
| `dated_channels` | `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred`, `covered_bonds`, `asset_backed_securities`, `other_secured_debt` |
| `secured_channels` | `covered_bonds`, `asset_backed_securities`, `other_secured_debt` |
| `stressed_items` | `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt`, `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans`, `credit_institution_loans` |
| `stressed_funding_items` | `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `interbank_funding`, `short_term_unsecured_debt`, `short_term_secured_debt` |
| `scenarios` | `Base`, `Idiosincratico`, `Sistemico`, `Combinato`, `Personalizzato` |
| `asset_classes` | `LEVEL 1`, `LEVEL 1 COVERED BONDS`, `LEVEL 2A`, `LEVEL 2B`, `NOT HQLA` |
| `actions` | `ADDITIONAL REPO`, `CENTRAL BANK FUNDING`, `TERM DEPOSITS`, `INSTITUTIONAL LOAN` |
| `secured_actions` | `ADDITIONAL REPO`, `CENTRAL BANK FUNDING` |
| `limits` | `LCR`, `NSFR`, `SURVIVAL DAYS`, `LOAN TO DEPOSIT`, `WHOLESALE SHARE`, `ENCUMBRANCE`, `TOP 10 DEPOSITORS`, `MREL ON TREA MARGIN`, `LIQUIDITY RESERVE`, `FUNDING COST` |
<!-- END generated: data-contract-lists -->

## Fields

One table per dataset, after the file or sheet it is read from, then the rules
of the dataset:

<!-- BEGIN generated: data-contract-fields -->
### *Illustrative:* `DS-01` Example positions

Read from `positions.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| *Illustrative:* `position_id` | Text | — | Yes | Any | — | — | — | Identifies the position |
| *Illustrative:* `currency` | Currency code, ISO 4217 | — | Yes | Any | — | — | — | Currency of the position's amounts |
| *Illustrative:* `notional` | Decimal | Currency in field `currency` | Yes | ≥ 0 | — | — | — | Absolute amount, never negative |

### `DS-02` Plan settings and single parameters

Read from `plan_settings.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `plan_id` | Text | — | Yes | Any | — | Given by the bank | Identifies the row | Name of the plan, with no name of an organisation |
| `reference_date` | Date, `YYYY-MM-DD` | — | Yes | Any | — | Given by the bank | One value, not by month | Month 0. Months 1 to 36 are the month-ends that follow, so it is a month-end |
| `reporting_currency` | Currency code, ISO 4217 | — | Yes | Any | — | Given by the bank | One value, not by month | Currency of every amount of the set |
| `amount_step` | Decimal | Reporting currency | Yes | ≥ 0.01 | — | Given by the bank | One value, not by month | Smallest step of the bank's figures, such as 0.01, 1000 or 1000000 |
| `monthly_tolerance` | Decimal | Reporting currency | Yes | ≥ 0 | — | Assumption of the assessment | One value, not by month | Tolerance of the monthly checks: 1 euro or its equivalent by default |
| `cash_flow_mode` | Text | — | Yes | `LIQUIDITY ONLY`, `SIMPLIFIED`, `INTEGRATED` | — | Assumption of the assessment | One value, not by month | The engine starts with `LIQUIDITY ONLY` |
| `reserve_horizon_days` | Integer | Days | Yes | 1 to 365 | — | Assumption of the assessment | One value, not by month | Longest time to turn a reserve security into cash; 30 by default |
| `target_reserve` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | One value, not by month | Liquidity reserve that the bank wants to keep |
| `repo_return_months` | Integer | Months | Yes | 0 to 36 | — | Assumption of the assessment | One value, not by month | Equal steps in which the repo stock returns to its plan after the acute phase; 12 by default |
| `inflow_cap` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Largest share of the 30-day outflows that inflows can cover |
| `daily_absorption` | Decimal | Reporting currency | Yes | ≥ 0 | — | Estimated | One value, not by month | Net outflow of a day, for the survival days |
| `other_encumbered_assets` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | One value, not by month | Encumbered assets at the reference date, other than the pledged reserve securities |
| `floating_loan_share` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Given by the bank | One value, not by month | Share of the loans whose rate follows the market at once |
| `asset_duration` | Decimal | Years | Yes | ≥ 0 | — | Given by the bank | One value, not by month | Duration of the loans |
| `funding_duration` | Decimal | Years | Yes | ≥ 0 | — | Given by the bank | One value, not by month | Duration of the funding |
| `liquidity_premium` | Decimal | Decimal fraction per year | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Premium added to the internal transfer price |
| `tax_rate` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Tax on the result |
| `trea` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | One value, not by month | Total risk exposure amount at the reference date |
| `rwa_density` | Decimal | Decimal fraction | Yes | ≥ 0 | — | Estimated | One value, not by month | Risk exposure of each unit of loan growth; it can be above 1 |
| `eligible_resources` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | One value, not by month | Own funds and eligible liabilities at the reference date |
| `mrel_trea_target` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Given by the bank | One value, not by month | Target of the MREL on the risk exposure |
| `cet1` | Decimal | Reporting currency | Yes | Any | — | Given by the bank | One value, not by month | Common Equity Tier 1 at the reference date; it can be negative |
| `cet1_target` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Given by the bank | One value, not by month | Target of the CET1 ratio, buffers included |
| `leverage_adjustment` | Decimal | Reporting currency | Yes | Any | — | Given by the bank | One value, not by month | Leverage exposure less total assets, at the reference date |
| `mrel_leverage_target` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Given by the bank | One value, not by month | Target of the MREL on the leverage exposure |

Rules of the dataset:

- Exactly one row.

### `DS-03` Opening balances and coefficients of each item

Read from `balance_items.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `item` | Text | — | Yes | List `balance_items` | — | Set by the model | Identifies the row | Item of the EBA map |
| `opening_balance` | Decimal | Reporting currency | No | Any | Row of the item | Given by the bank | Value at year end | Balance at month 0. Only equity can be negative |
| `opening_gross_carrying_amount` | Decimal | Reporting currency | No | ≥ 0 | Row of the item | Given by the bank | Value at year end | Before the loss allowance. The EBA row is net of it |
| `opening_loss_allowance` | Decimal | Reporting currency | No | ≥ 0 | `P01.01 041`, `P01.01 092`, `P01.01 097`, `P01.01 111`, `P01.01 162`, `P01.01 168` | Given by the bank | Value at year end | The EBA rows are for households and companies only, and divide the amount by country |
| `annual_charge_rate` | Decimal | Decimal fraction per year | No | 0 to 1 | — | Estimated | One value, not by month | Impairment charges on the opening balance of the month |
| `annual_reversal_rate` | Decimal | Decimal fraction per year | No | 0 to 1 | — | Estimated | One value, not by month | Impairment reversals on the opening balance of the month |
| `opening_undrawn_lines` | Decimal | Reporting currency | No | ≥ 0 | `P01.01 230` | Given by the bank | Value at year end | Committed credit lines not drawn. The EBA row is their total |
| `undrawn_outflow_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | 30-day outflow of the undrawn lines |
| `undrawn_stable_funding_factor` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | Stable funding that the undrawn lines require |
| `stable_funding_factor` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Average factor: funding required by an asset, or given by a liability or equity |
| `outflow_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | 30-day outflow rate of what falls due or is on demand, before the shares below |
| `guaranteed_share` | Decimal | Decimal fraction | No | 0 to 1 | `P02.01 010`, `P02.01 020` | Given by the bank | One value, not by month | Share covered by a deposit guarantee scheme |
| `guaranteed_outflow_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | 30-day outflow rate of the guaranteed share |
| `operational_share` | Decimal | Decimal fraction | No | 0 to 1 | — | Given by the bank | One value, not by month | Share shown to be operational, never estimated |
| `operational_outflow_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | 30-day outflow rate of the operational share |
| `collateral_is_hqla` | `true` or `false` | — | No | Any | — | Given by the bank | One value, not by month | Whether the collateral of the existing stock qualifies as HQLA |
| `rate_beta` | Decimal | Decimal fraction | No | 0 to 1 | — | Estimated | One value, not by month | Part of a rate shock that reaches the cost of the deposits |
| `opening_term_deposits` | Decimal | Reporting currency | No | ≥ 0 | — | Given by the bank | Value at year end | Part of `opening_balance` with a maturity date |
| `maturities_after_plan` | Decimal | Reporting currency | No | ≥ 0 | — | Contractual | One value, not by month | Maturities of the month after the plan, for the 30-day outflows of month 36 |

Rules of the dataset:

- One row for each `item`, and none missing.
- `opening_balance`: required when `item` is in the list `non_loan_items`, and empty in every other row.
- `opening_gross_carrying_amount`, `opening_loss_allowance`, `annual_charge_rate` and `annual_reversal_rate`: required when `item` is in the list `loan_items`, and empty in every other row.
- `opening_undrawn_lines`, `undrawn_outflow_rate` and `undrawn_stable_funding_factor`: required when `item` is in the list `borrower_items`, and empty in every other row.
- `outflow_rate`: required when `item` is in the list `funding_items`, and empty in every other row.
- `guaranteed_share` and `guaranteed_outflow_rate`: required when `item` is in the list `deposit_items`, and empty in every other row.
- `operational_share` and `operational_outflow_rate`: required when `item` is `other_financial_corporations_deposits`, and empty in every other row.
- `collateral_is_hqla`: required when `item` is `repo_funding` or `central_bank_repo`, and empty in every other row.
- `rate_beta` and `opening_term_deposits`: required when `item` is in the list `customer_deposit_items`, and empty in every other row.
- `maturities_after_plan`: required when `item` is in the list `stressed_funding_items`, and empty in every other row.
- `opening_loss_allowance` is not above `opening_gross_carrying_amount`, when both are given.
- `opening_term_deposits` is not above `opening_balance`, when both are given.

### `DS-04` Monthly plan of each item

Read from `item_plan.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `item` | Text | — | Yes | List `monthly_items` | — | Set by the model | Identifies the row | Item of the EBA map |
| `month` | Integer | — | Yes | 1 to 36 | — | Set by the model | Identifies the row | Month of the plan |
| `planned_balance` | Decimal | Reporting currency | No | ≥ 0 | Row of the item | Given by the bank | Value at year end | Balance that the bank renews to, before the stress |
| `new_business` | Decimal | Reporting currency | No | ≥ 0 | `P05.00 0040`, `P05.00 0060`, `P05.00 0080`, `P05.00 0100`, `P05.00 0120`, `P05.00 0140`, `P05.00 0190`, `P05.00 0220`, `P05.00 0250` | Given by the bank | Sum of the months of the year | New lending, drawings of credit lines included; purchases; inflows of deposits; planned issuance; capital raised. The EBA rows are those of the nine channels |
| `maturities` | Decimal | Reporting currency | No | ≥ 0 | — | Contractual | Sum of the months of the year | Contractual maturities. Those of long-term debt come from `DS-05` |
| `early_repayments` | Decimal | Reporting currency | No | ≥ 0 | — | Estimated | Sum of the months of the year | Prepayments, sales and outflows of deposits. Calls and buybacks of long-term debt come from `DS-05` |
| `write_offs` | Decimal | Reporting currency | No | ≥ 0 | — | Estimated | Sum of the months of the year | Loans written off, up to the loss allowance |
| `cash_changes` | Decimal | Reporting currency | No | Any | — | Estimated | Sum of the months of the year | Net payments, margins and, for equity, distributions with a minus sign |
| `non_cash_result` | Decimal | Reporting currency | No | Any | — | Estimated | Sum of the months of the year | Change of value, depreciation or accrual that is part of the result. It has the sign of the change of the balance, so more of a liability is a cost |
| `non_cash_equity` | Decimal | Reporting currency | No | Any | — | Estimated | Sum of the months of the year | Change of value recorded directly in equity, with the sign of the change of the balance |
| `retained_issuance` | Decimal | Reporting currency | No | ≥ 0 | `P05.00 0200`, `P05.00 0230`, `P05.00 0260` | Given by the bank | Sum of the months of the year | Issued and kept: collateral, and no cash |
| `annual_rate` | Decimal | Decimal fraction per year | No | -1 to 1 | Row of the item | Estimated | Average rate, weighted by the balances at year end | Average yield of a loan item or cost of a funding item. Repurchase agreements have no EBA row |
| `new_term_deposits` | Decimal | Reporting currency | No | ≥ 0 | — | Given by the bank | Sum of the months of the year | Term deposits taken in the month, renewals included, already in `new_business` |
| `planned_renewal_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Given by the bank | Used by month only | Share of the maturing term deposits that the plan renews, already in `new_term_deposits` |
| `estimated_renewal_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | Used by month only | Share that the independent assessment expects to be renewed |

Rules of the dataset:

- One row for each `item` and `month`, and none missing.
- `planned_balance`: required when `item` is in the list `planned_balance_items`, and empty in every other row.
- `new_business`: required when `item` is in the list `new_business_items`, and empty in every other row.
- `maturities`: required when `item` is in the list `maturity_items`, and empty in every other row.
- `early_repayments`: required when `item` is in the list `early_repayment_items`, and empty in every other row.
- `write_offs`: required when `item` is in the list `loan_items`, and empty in every other row.
- `cash_changes`: required when `item` is in the list `cash_change_items`, and empty in every other row.
- `non_cash_result` and `non_cash_equity`: required when `item` is in the list `non_cash_change_items`, and empty in every other row.
- `retained_issuance`: required when `item` is in the list `secured_channels`, and empty in every other row.
- `annual_rate`: required when `item` is in the list `rated_items`, and empty in every other row.
- `new_term_deposits`, `planned_renewal_rate` and `estimated_renewal_rate`: required when `item` is in the list `customer_deposit_items`, and empty in every other row.
- `new_term_deposits` is not above `new_business`, when both are given.

### `DS-05` Long-term debt securities outstanding

Read from `debt_securities.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `security_id` | Text | — | Yes | Any | — | Given by the bank | Identifies the row | Invented code of the security, never an ISIN |
| `item` | Text | — | Yes | List `channels` | Row of the item | Given by the bank | One value, not by month | Item of the security |
| `carrying_amount` | Decimal | Reporting currency | Yes | ≥ 0 | Row of the item | Given by the bank | Value at year end | Amount outstanding at month 0. From three years of original maturity it is in `P01.02` `350` too |
| `issue_date` | Date, `YYYY-MM-DD` | — | Yes | Any | — | Contractual | One value, not by month | With the two dates below, it gives the original and the residual maturity |
| `maturity_date` | Date, `YYYY-MM-DD` | — | No | Any | — | Contractual | One value, not by month | Empty for a perpetual instrument |
| `first_call_date` | Date, `YYYY-MM-DD` | — | No | Any | — | Contractual | One value, not by month | Empty when the issuer cannot call it |
| `early_repayment_month` | Integer | — | No | 1 to 36 | `P05.00 0030`, `P05.00 0050`, `P05.00 0070`, `P05.00 0090`, `P05.00 0110`, `P05.00 0130`, `P05.00 0180`, `P05.00 0210`, `P05.00 0240` | Given by the bank | Sum of the months of the year | Month in which the plan calls or buys back the whole security; empty when it does not. A part bought back is a security of its own. The EBA rows add the maturities |
| `annual_cost` | Decimal | Decimal fraction per year | Yes | -1 to 1 | `P02.05 120`, `P02.05 130`, `P02.05 140`, `P02.05 150`, `P02.05 160`, `P02.05 170`, `P02.05 190`, `P02.05 200`, `P02.05 210` | Contractual | Average rate, weighted by the balances at year end | Cost of the amount outstanding |
| `mrel_eligible` | `true` or `false` | — | Yes | Any | — | Given by the bank | One value, not by month | Whether it counts for the MREL while its residual maturity is one year or more |

Rules of the dataset:

- No two rows have the same `security_id`.
- `maturity_date`: required when `item` is in the list `dated_channels`.
- `issue_date` is below `maturity_date`, when both are given.
- `issue_date` is below `first_call_date`, when both are given.
- `first_call_date` is not above `maturity_date`, when both are given.

### `DS-06` Classes of the liquidity reserve

Read from `reserve_classes.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `asset_class` | Text | — | Yes | List `asset_classes` | — | Set by the model | Identifies the row | Class of asset |
| `opening_carrying_amount` | Decimal | Reporting currency | Yes | ≥ 0 | `P01.01 205` | Given by the bank | Value at year end | Part of the EBA row, with `other_securities` |
| `days_to_cash` | Integer | Days | Yes | ≥ 0 | — | Estimated | One value, not by month | Days needed to turn the securities into cash |
| `buffer_haircut` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Haircut in the liquidity buffer of the LCR; 1 for a class that the buffer does not admit |
| `stable_funding_factor` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Stable funding that the free securities require |

Rules of the dataset:

- One row for each `asset_class`, and none missing.

### `DS-07` Monthly plan of the liquidity reserve

Read from `reserve_plan.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `asset_class` | Text | — | Yes | List `asset_classes` | — | Set by the model | Identifies the row | Class of asset |
| `month` | Integer | — | Yes | 0 to 36 | — | Set by the model | Identifies the row | Month of the plan; 0 is the reference date |
| `market_value` | Decimal | Reporting currency | Yes | ≥ 0 | — | Estimated | Value at year end | Market value of the class, pledged securities included |
| `pledged_market_value` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | Value at year end | Part already pledged, before the actions |
| `eligible` | `true` or `false` | — | Yes | Any | — | Assumption of the assessment | Used by month only | Whether the class counts in the counterbalancing capacity |
| `haircut` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | Used by month only | Management haircut, before the stress |
| `purchases` | Decimal | Reporting currency | No | ≥ 0 | — | Given by the bank | Sum of the months of the year | Amount paid |
| `redemptions` | Decimal | Reporting currency | No | ≥ 0 | — | Contractual | Sum of the months of the year | Amount collected at maturity |
| `sales` | Decimal | Reporting currency | No | ≥ 0 | — | Given by the bank | Sum of the months of the year | Amount collected |
| `transfers_market_value` | Decimal | Reporting currency | No | Any | — | Given by the bank | Sum of the months of the year | Moved from `other_securities`; negative when moved to it |
| `transfers_carrying_amount` | Decimal | Reporting currency | No | Any | — | Given by the bank | Sum of the months of the year | Carrying amount of the same transfers |
| `carrying_amount_result` | Decimal | Reporting currency | No | Any | — | Estimated | Sum of the months of the year | Change of carrying amount that is part of the result, gains of sales included |
| `carrying_amount_equity` | Decimal | Reporting currency | No | Any | — | Estimated | Sum of the months of the year | Change of carrying amount recorded directly in equity |

Rules of the dataset:

- One row for each `asset_class` and `month`, and none missing.
- `pledged_market_value` is not above `market_value`, when both are given.
- `purchases`, `redemptions`, `sales`, `transfers_market_value`, `transfers_carrying_amount`, `carrying_amount_result` and `carrying_amount_equity`: required when `month` is 1 or more, and empty in every other row.

### `DS-08` Monthly amounts of the whole bank

Read from `month_plan.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `month` | Integer | — | Yes | 0 to 36 | — | Set by the model | Identifies the row | Month of the plan; 0 is the reference date |
| `cash_outside_reserve` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | Value at year end | Cash that does not count in the reserve, such as the minimum reserves at the central bank |
| `central_bank_programmes` | Decimal | Reporting currency | Yes | ≥ 0 | `P02.02 005`, `P02.02 010` | Given by the bank | Value at year end | Memo: part of the central bank items, never added to them |
| `other_outflows_30_days` | Decimal | Reporting currency | No | ≥ 0 | — | Estimated | Value at year end | 30-day outflows that no other input gives |
| `inflows_30_days` | Decimal | Reporting currency | No | ≥ 0 | — | Estimated | Value at year end | 30-day inflows, before their cap |
| `top_10_share` | Decimal | Decimal fraction | No | 0 to 1 | — | Given by the bank | Used by month only | Share of `corporate_deposits` held by the ten largest depositors |
| `other_interest_income` | Decimal | Reporting currency | No | Any | `P04.01 010`, `P04.02 010` | Estimated | Sum of the months of the year | Interest on the assets with no yield in the model |
| `other_interest_expense` | Decimal | Reporting currency | No | Any | `P04.01 090`, `P04.02 090` | Estimated | Sum of the months of the year | Interest on the liabilities with no cost in the model, and cost of hedges |
| `other_net_income` | Decimal | Reporting currency | No | Any | `P04.01 200`, `P04.02 200` | Estimated | Sum of the months of the year | Net income other than interest, as one amount. The EBA map lists its other rows |
| `operating_costs` | Decimal | Reporting currency | No | ≥ 0 | `P04.01 360`, `P04.01 390`, `P04.02 360`, `P04.02 390` | Estimated | Sum of the months of the year | Administrative expenses and depreciation |

Rules of the dataset:

- One row for each `month`, and none missing.
- `other_outflows_30_days`, `inflows_30_days`, `top_10_share`, `other_interest_income`, `other_interest_expense`, `other_net_income` and `operating_costs`: required when `month` is 1 or more, and empty in every other row.

### `DS-09` Monthly plan of the committed credit lines

Read from `credit_line_plan.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `item` | Text | — | Yes | List `borrower_items` | — | Set by the model | Identifies the row | Loan item of the borrower |
| `month` | Integer | — | Yes | 1 to 36 | — | Set by the model | Identifies the row | Month of the plan |
| `new_lines` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | Sum of the months of the year | New commitments |
| `reopened_lines` | Decimal | Reporting currency | Yes | ≥ 0 | — | Estimated | Sum of the months of the year | Repayments that can be drawn again |
| `drawings` | Decimal | Reporting currency | Yes | ≥ 0 | — | Estimated | Sum of the months of the year | Planned drawings, already in `new_business` of the loan item |
| `closed_lines` | Decimal | Reporting currency | Yes | ≥ 0 | — | Estimated | Sum of the months of the year | Lines cancelled or expired |

Rules of the dataset:

- One row for each `item` and `month`, and none missing.

### `DS-10` Transfers between items without cash

Read from `transfers.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `transfer_id` | Text | — | Yes | Any | — | Given by the bank | Identifies the row | Code of the transfer |
| `month` | Integer | — | Yes | 1 to 36 | — | Set by the model | Identifies the row | Month of the plan |
| `from_item` | Text | — | Yes | List `transfer_items` | Row of the item | Given by the bank | One value, not by month | Item that falls |
| `to_item` | Text | — | Yes | List `transfer_items` | Row of the item | Given by the bank | One value, not by month | Item that rises, on the same side of the balance sheet |
| `amount` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | Sum of the months of the year | A transfer between two long-term debt items is a maturity of the first and an issuance of the second; any other is a non-cash change of both |

Rules of the dataset:

- No two rows have the same `transfer_id`.

### `DS-11` Issuance channels

Read from `channels.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `channel` | Text | — | Yes | List `channels` | — | Set by the model | Identifies the row | Channel, with the name of its item |
| `plan_year` | Integer | — | Yes | 1 to 3 | — | Set by the model | Identifies the row | Year of the plan |
| `enabled` | `true` or `false` | — | Yes | Any | — | Given by the bank | One value, not by month | A disabled channel issues nothing in the year |
| `annual_ceiling` | Decimal | Reporting currency | No | ≥ 0 | — | Assumption of the assessment | One value, not by month | Largest issuance of the year. An enabled channel without it gives *incomplete data* |
| `past_issuance_maximum` | Decimal | Reporting currency | No | ≥ 0 | — | Given by the bank | One value, not by month | Largest issuance of a past year |
| `issuance_windows` | Integer | Number | No | 0 to 12 | — | Assumption of the assessment | One value, not by month | Times the bank can issue in the year |
| `largest_ticket` | Decimal | Reporting currency | No | ≥ 0 | — | Assumption of the assessment | One value, not by month | Largest amount of one issue |
| `market_size` | Decimal | Reporting currency | No | ≥ 0 | — | Estimated | One value, not by month | Yearly demand of the market for the instrument |
| `market_share` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | Largest share of that demand that the bank can take |
| `annual_cost` | Decimal | Decimal fraction per year | No | -1 to 1 | `P02.05 120`, `P02.05 130`, `P02.05 140`, `P02.05 150`, `P02.05 160`, `P02.05 170`, `P02.05 190`, `P02.05 200`, `P02.05 210` | Estimated | Average rate, weighted by the balances at year end | Cost of a new issue before the stress; the EBA rows need the securities outstanding too |
| `original_maturity_years` | Decimal | Years | No | 1 to 100 | — | Given by the bank | One value, not by month | Original maturity of a new issue; empty for a perpetual instrument |
| `first_call_years` | Decimal | Years | No | 1 to 100 | — | Given by the bank | One value, not by month | Years to the first call date; empty when there is none |
| `mrel_eligible_share` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | Share of a new issue that counts for the MREL |

Rules of the dataset:

- One row for each `channel` and `plan_year`, and none missing.
- `annual_ceiling`, `past_issuance_maximum`, `issuance_windows`, `largest_ticket`, `market_size`, `market_share`, `annual_cost` and `mrel_eligible_share`: required when `enabled` is `true`.
- `original_maturity_years`: required when `enabled` is `true` and `channel` is in the list `dated_channels`.
- `first_call_years` is not above `original_maturity_years`, when both are given.

### `DS-12` Investors of each channel

Read from `investor_shares.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `channel` | Text | — | Yes | List `channels` | — | Set by the model | Identifies the row | Channel, with the name of its item |
| `investor_type` | Text | — | Yes | `BANKS`, `FUNDS`, `INSURERS`, `OTHER` | — | Set by the model | Identifies the row | Type of investor |
| `share` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Estimated | One value, not by month | Expected share of the issues of the channel |

Rules of the dataset:

- One row for each `channel` and `investor_type`, and none missing.
- `share` adds up to 1 for each `channel`.

### `DS-13` Collateral outside the liquidity reserve

Read from `collateral_pools.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `pool` | Text | — | Yes | `COVER POOL`, `SECURITISATION`, `OTHER` | — | Set by the model | Identifies the row | Pool. No asset is in two pools |
| `available_amount` | Decimal | Reporting currency | Yes | ≥ 0 | — | Given by the bank | One value, not by month | Free assets at the reference date |
| `haircut` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Haircut before the stress |
| `overcollateralisation` | Decimal | Decimal fraction | Yes | ≥ 0 | — | Contractual | One value, not by month | Assets needed above the amount issued |
| `retained_eligible` | `true` or `false` | — | Yes | Any | — | Assumption of the assessment | One value, not by month | Whether the actions can pledge an issue that the bank keeps |
| `retained_haircut` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Haircut of such an issue, before the stress |

Rules of the dataset:

- One row for each `pool`, and none missing.

### `DS-14` Factors of each scenario

Read from `scenarios.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `scenario_id` | Text | — | Yes | List `scenarios` | — | Set by the model | Identifies the row | Scenario |
| `acute_months` | Integer | Months | Yes | 1 to 36 | — | Assumption of the assessment | One value, not by month | Length of the acute phase |
| `extra_haircut` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Added to the haircuts of the collateral and of the reserve |
| `rate_shock` | Decimal | Basis points | Yes | -500 to 10000 | — | Assumption of the assessment | One value, not by month | Parallel shock of the rates |
| `downgrade_notches` | Integer | Notches | Yes | 0 to 21 | — | Assumption of the assessment | One value, not by month | Downgrade of the bank |
| `margin_per_notch` | Decimal | Reporting currency | Yes | ≥ 0 | — | Estimated | One value, not by month | Margins to post for each notch |
| `deposit_premium` | Decimal | Basis points | Yes | 0 to 10000 | — | Assumption of the assessment | One value, not by month | Added to the cost of the deposits |
| `repo_spread` | Decimal | Basis points | Yes | 0 to 10000 | — | Assumption of the assessment | One value, not by month | Added to the cost of the short-term market funding |
| `extra_daily_absorption` | Decimal | Reporting currency | Yes | ≥ 0 | — | Assumption of the assessment | One value, not by month | Added to `daily_absorption` |
| `actions_enabled` | `true` or `false` | — | Yes | Any | — | Assumption of the assessment | One value, not by month | Whether the emergency actions are used |
| `delayed_intraday_receipts` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Share of the receipts of the day that arrive late |
| `blocked_currency_receipts` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Share of the receipts in other currencies that cannot be used |
| `conversion_haircut` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Loss on converting one currency into another |

Rules of the dataset:

- One row for each `scenario_id`, and none missing.

### `DS-15` Behaviour of each item in each scenario

Read from `scenario_items.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `scenario_id` | Text | — | Yes | List `scenarios` | — | Set by the model | Identifies the row | Scenario |
| `item` | Text | — | Yes | List `stressed_items` | — | Set by the model | Identifies the row | Item of the EBA map |
| `run_off_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | Share of the deposits lost over the acute phase |
| `renewal_rate` | Decimal | Decimal fraction | No | 0 to 1 | — | Assumption of the assessment | One value, not by month | Share of the maturities renewed in the acute phase |
| `extra_drawings` | Decimal | Reporting currency | No | ≥ 0 | — | Assumption of the assessment | One value, not by month | Drawings above the plan over the acute phase, never above the undrawn lines |

Rules of the dataset:

- One row for each `scenario_id` and `item`, and none missing.
- `run_off_rate`: required when `item` is in the list `customer_deposit_items`, and empty in every other row.
- `renewal_rate`: required when `item` is in the list `stressed_funding_items`, and empty in every other row.
- `extra_drawings`: required when `item` is in the list `borrower_items`, and empty in every other row.
- `scenario_id` is one of `DS-14.scenario_id`.

### `DS-16` Market access in each scenario

Read from `scenario_channels.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `scenario_id` | Text | — | Yes | List `scenarios` | — | Set by the model | Identifies the row | Scenario |
| `channel` | Text | — | Yes | List `channels` | — | Set by the model | Identifies the row | Channel, with the name of its item |
| `closure_months` | Integer | Months | Yes | 0 to 36 | — | Assumption of the assessment | One value, not by month | Months without access to the market |
| `access_after_reopening` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Share of the planned issuance that the market takes after the closure |
| `capacity_cut` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Part of the collateral capacity that is lost; 0 for an unsecured channel |
| `spread` | Decimal | Basis points | Yes | 0 to 10000 | — | Assumption of the assessment | One value, not by month | Added to the cost of a new issue |

Rules of the dataset:

- One row for each `scenario_id` and `channel`, and none missing.
- `scenario_id` is one of `DS-14.scenario_id`.

### `DS-17` Emergency actions

Read from `actions.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `action` | Text | — | Yes | List `actions` | — | Set by the model | Identifies the row | Action |
| `item` | Text | — | Yes | `repo_funding`, `central_bank_repo`, `central_bank_deposits`, `household_deposits`, `corporate_deposits`, `government_deposits`, `other_financial_corporations_deposits`, `interbank_funding` | Row of the item | Given by the bank | One value, not by month | Item that the action increases, by its legal form and counterparty |
| `enabled` | `true` or `false` | — | Yes | Any | — | Given by the bank | One value, not by month | A disabled action does nothing |
| `start_month` | Integer | — | Yes | 1 to 36 | — | Assumption of the assessment | One value, not by month | Month in which the cash arrives |
| `amount` | Decimal | Reporting currency | Yes | ≥ 0 | — | Assumption of the assessment | One value, not by month | Gross amount asked for |
| `realisation_rate` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | Share of the amount that can be obtained |
| `maturity_months` | Integer | Months | Yes | 1 to 36 | — | Assumption of the assessment | One value, not by month | Months to the repayment: 12 by default for the repo and the central bank, 36 for the term deposits |
| `renewed` | `true` or `false` | — | Yes | Any | — | Assumption of the assessment | One value, not by month | Whether the action is renewed at maturity for the same term |
| `annual_cost` | Decimal | Decimal fraction per year | Yes | -1 to 1 | — | Estimated | One value, not by month | Cost of the action, premium of the scenario included |
| `outflow_rate` | Decimal | Decimal fraction | Yes | 0 to 1 | — | Assumption of the assessment | One value, not by month | 30-day outflow rate when it falls due |
| `collateral_source` | Text | — | No | `RESERVE`, `OTHER`, `RETAINED` | — | Assumption of the assessment | One value, not by month | Reserve securities, the pool `OTHER` of `DS-13`, or the issues that the bank keeps |
| `asset_class` | Text | — | No | List `asset_classes` | — | Assumption of the assessment | One value, not by month | Class of the reserve securities pledged |
| `collateral_is_hqla` | `true` or `false` | — | No | Any | — | Assumption of the assessment | One value, not by month | Whether the collateral qualifies as HQLA; an issue that the bank keeps never does |

Rules of the dataset:

- One row for each `action`, and none missing.
- `collateral_source` and `collateral_is_hqla`: required when `action` is in the list `secured_actions`, and empty in every other row.
- `asset_class`: required when `collateral_source` is `RESERVE`, and empty in every other row.

### `DS-18` Limits and warnings

Read from `limits.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `indicator` | Text | — | Yes | List `limits` | — | Set by the model | Identifies the row | Indicator, after the actions |
| `unit` | Text | — | Yes | `RATIO`, `DAYS`, `AMOUNT`, `RATE` | — | Set by the model | One value, not by month | `AMOUNT` is in the reporting currency; `RATIO` and `RATE` are decimal fractions |
| `direction` | Text | — | Yes | `MINIMUM`, `MAXIMUM` | — | Set by the model | One value, not by month | Whether the limit is a floor or a ceiling |
| `limit` | Decimal | — | Yes | Any | — | Given by the bank | One value, not by month | Beyond it, the indicator is in breach |
| `warning` | Decimal | — | Yes | Any | — | Given by the bank | One value, not by month | Beyond it, the indicator is in warning |

Rules of the dataset:

- One row for each `indicator`, and none missing.

### `DS-19` Groups of items for the calculations and the reports

Read from `aggregates.csv`, delimited text in `UTF-8`, with `,` between cells and `.` as the decimal separator.

| Field | Type | Unit or currency | Required | Allowed values or range | EBA row | Origin | Aggregation | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `aggregate` | Text | — | Yes | Any | — | Assumption of the assessment | Identifies the row | Name of the group. By default, the aggregates of the EBA map |
| `item` | Text | — | Yes | List `balance_items` | — | Set by the model | Identifies the row | Item of the group |

Rules of the dataset:

- No two rows have the same `aggregate` and `item`.
<!-- END generated: data-contract-fields -->

A dataset's identifier field is its required `text` field whose name ends in
`_id`, such as the illustrative `position_id`. A dataset whose records a
[JSON fixture](TEST_CASES.md#fixture-format) lists has exactly one, and its
value is the record's `id`.

Most datasets of the core engine have a key of several fields, such as an item
and a month, so their test cases are
[file-based](TEST_CASES.md#file-based-cases).

State the unit of every amount, rate and period explicitly: a percentage, a
decimal fraction and basis points are different fields, not different
formats.

<a id="machine-readable-contract"></a>

## Machine-readable contract

[`data-contract.json`](data-contract.json), beside this guide, holds the
datasets and their fields. Edit it, never the generated tables, then run
`python tools/render_docs.py --write`. **Repository integrity** fails while a
table differs from it, and `python tools/check_data_contract.py`, which it
also runs, checks the file itself.

| Key | Holds |
| --- | --- |
| `schema_version`, `kind` | `1` and `data-contract` |
| `lists` | Optional. Named lists of texts that fields and rules share |
| `datasets` | One object per dataset, holding the columns of the *Datasets* table as `id`, `illustrative` (`true` or `false`), `description`, `provider`, `frequency`, `granularity`, `source` (the file or sheet) and `encoding` (a Python codec name for a file, `null` for a sheet), then `delimiter`, `decimal_separator`, `fields` and, optionally, `rules` |
| `delimiter`, `decimal_separator` | For a delimited text file, the one character between cells, and `.` or `,`; both `null` for a sheet or for a file of another kind |
| `fields` | One object per field: `name` (lower snake case, unique in the dataset), `type`, `unit`, `required` (`true` or `false`), `allowed`, `eba`, `origin`, `aggregation` and `notes`. An illustrative dataset can leave out `eba`, `origin` and `aggregation` |
| `type` | `text`, `integer`, `decimal`, `date` (ISO `YYYY-MM-DD`), `boolean` (`true` or `false`) or `currency` (three upper-case letters, ISO 4217) |
| `unit` | `null`, a text such as `Decimal fraction` or `Years`, or `{"currency_field": "<name>"}` for an amount whose currency is in a `currency` field of the same dataset |
| `allowed` | `null`; `{"values": [...]}` or `{"list": "<name>"}`, texts matched exactly, for a `text`, `integer`, `date` or `currency` field; or `{"min": x, "max": y}`, either bound optional and both inclusive, for an `integer` or `decimal` field |
| `eba` | `null` for a field outside the EBA templates, `"item"` for the row of the item of the record, or a list of rows such as `["P01.01 205"]`, which the EBA map must cover |
| `origin` | `model`, `bank`, `contractual`, `derived`, `estimated` or `assumption` |
| `aggregation` | `identifies`, `fixed`, `year_end`, `year_sum`, `year_end_weighted` or `monthly` |
| `rules` | One object per rule, with its `kind` and the keys of the table below |

| Kind of rule | Keys | Holds when |
| --- | --- | --- |
| `one_row` | None | The dataset has one row, neither none nor more |
| `unique` | `fields` | No two rows have the same values of the fields |
| `complete` | `fields` | As `unique`, and every combination of the allowed values has its row |
| `required_when` | `fields`, `when` | The fields are not empty in the rows that meet the condition |
| `applies` | `fields`, `when` | As `required_when`, and the fields are empty in every other row |
| `order` | `low`, `high`, `strict` | The first value is not above the second or, when `strict`, is below it. A row without both is not checked |
| `sum` | `field`, `by`, `total` | The values add up exactly to the total in each group |
| `reference` | `field`, `dataset`, `to` | The value is one of those of a field of another dataset |

A condition is `{"field": "<name>"}` with `values`, a `list` or, for an integer,
`min`. A list of conditions holds when all of them do.

The file is strict JSON, with no duplicate key and no non-finite number, and
a text shown in a table cell holds no `|` and no line break.

<a id="reference-validator"></a>

### Reference validator

`python tools/check_data_contract.py --dataset DS-NN FILE...` validates input
files of a delimited text dataset against the contract.
`tools/check_test_cases.py` runs the same validator on every variant file of
a [file-based case](TEST_CASES.md#file-based-cases), except in an `invalid`
case. `python tools/check_data_contract.py --folder DIR` validates a complete
set: the file of every dataset that is not illustrative, and the references
from one to another. It reads a file this way:

- The file decodes in the dataset's encoding. A byte order mark stays part of
  the first column's name unless the encoding, such as `utf-8-sig` or
  `UTF-16`, removes it.
- The first row is a header that names each column by its field name, in any
  order. Every required field has a column.
- Each further row has one cell per column; a blank line is a row with no
  cell. LF and CRLF line endings are both read, and a cell may be quoted with
  double quotes.
- An empty cell is a missing value. Each other cell is matched whole: a
  number is written in ASCII digits, with an optional sign and the dataset's
  decimal separator, and no thousands separator, exponent, surrounding blank
  or line break; a boolean is `true` or `false`, in lower case; and a quoted
  line break makes a code, date or boolean invalid too.

It checks the layout and the values of a file and the rules of its dataset,
never what the values mean: a reconciliation against control totals and the
other rules of the next section belong to the import itself. When the layout
is broken, it does not check the rules of the dataset. Each finding carries one
of these codes, which keep their meaning, and the outcome that the workbook
gives to the same defect:

<!-- BEGIN generated: data-contract-codes -->
| Code | Finding | Outcome |
| --- | --- | --- |
| `DC-ENCODING` | The file does not decode in the dataset's encoding | `INVALID INPUT` |
| `DC-SYNTAX` | The file is not readable as delimited text, such as a quote left open | `INVALID INPUT` |
| `DC-HEADER` | The file has no header row | `INCOMPLETE DATA` |
| `DC-DUPLICATE-COLUMN` | The header names a column twice | `INVALID INPUT` |
| `DC-UNKNOWN-COLUMN` | The header names a column that is not a field of the dataset | `INVALID INPUT` |
| `DC-MISSING-COLUMN` | A required field has no column | `INCOMPLETE DATA` |
| `DC-CELL-COUNT` | A row, a blank line included, has more or fewer cells than the header | `INVALID INPUT` |
| `DC-REQUIRED` | A required field is empty | `INCOMPLETE DATA` |
| `DC-TYPE` | A value is not of its field's type | `INVALID INPUT` |
| `DC-VALUE` | A value is not one of its field's allowed values | `INVALID INPUT` |
| `DC-RANGE` | A number is outside its field's range | `INVALID INPUT` |
| `DC-CURRENCY` | An amount is given without a currency in its currency field | `INCOMPLETE DATA` |
| `DC-FILE` | A dataset of the set has no file, or a file belongs to no dataset | `INCOMPLETE DATA` |
| `DC-DUPLICATE-KEY` | Two rows have the same key, or a dataset of one row has more | `INVALID INPUT` |
| `DC-INCOMPLETE` | A row that the dataset must have is missing | `INCOMPLETE DATA` |
| `DC-NOT-APPLICABLE` | A value is given in a row where its field has no meaning | `INVALID INPUT` |
| `DC-ORDER` | Two values of a row are in the wrong order | `INVALID INPUT` |
| `DC-SUM` | The shares of a group do not add up to their total | `INVALID INPUT` |
| `DC-REFERENCE` | A value is not in the dataset that it refers to | `INVALID INPUT` |
<!-- END generated: data-contract-codes -->

The codes belong to the validator. The rules below are the workbook's, and the
workbook reports its own rule IDs, `DV-02` beside the code.

## Validation and invalid input

| Rule | Rejects | Effect |
| --- | --- | --- |
| *Illustrative:* `DV-01` | A required field that is empty | The import stops and lists every row that fails |
| `DV-02` | Any defect that a code of the [reference validator](#reference-validator) names | The outcome beside the code: `INCOMPLETE DATA` when something is missing, `INVALID INPUT` when something is wrong. When both occur, `INVALID INPUT` |
| `DV-03` | A reference date that is not the last day of a month, or a monthly tolerance below the minimum of [`CALC-02`](CALCULATION_CONTRACTS.md#tolerances) | `INVALID INPUT` |
| `DV-04` | An opening balance sheet whose two sides differ by more than the [opening tolerance](CALCULATION_CONTRACTS.md#tolerances) | `INVALID INPUT`, with the difference |
| `DV-05` | An opening balance below zero, except that of `equity` | `INVALID INPUT` |
| `DV-06` | Securities of `DS-05` that do not add up to the opening balance of their item, within the number of figures compared × `amount_step` / 2; a security issued after the reference date, or due on or before it; an early repayment that is not in a month before the maturity | `INVALID INPUT`, with the item and the difference |
| `DV-07` | Drawings plus closed lines of a month above its undrawn lines, which are those of the month before plus the new and the reopened ones; or drawings above `new_business` of the loan item | `INVALID INPUT`, with the first item and month |
| `DV-08` | Guaranteed and operational shares of one item that add up to more than 1 | `INVALID INPUT` |
| `DV-09` | A transfer of `DS-10` from an item to itself, between an asset and a liability, or between a long-term debt item and an item of another kind | `INVALID INPUT` |
| `DV-10` | An action whose item is not one of [its items](CALCULATION_CONTRACTS.md#items-of-the-actions) | `INVALID INPUT` |
| `DV-11` | A warning beyond its limit: below a minimum or above a maximum | `INVALID INPUT` |
| `DV-12` | Term deposits that the plan renews, `maturities` × `planned_renewal_rate`, above `new_term_deposits` of the item in the month | `INVALID INPUT`, with the first item and month |
| `DV-13` | Maturities of the term deposits of an item, in a month, above the term deposits before them: `opening_term_deposits`, plus `new_term_deposits` and less `maturities` of the months before | `INVALID INPUT`, with the first item and month |
| `DV-14` | A `DS-19` without the group `customer_loans` or the group `customer_deposits`, which `CALC-10` reads; an item of `customer_loans` that is not a loan, or one of `customer_deposits` that is not a funding item | `INCOMPLETE DATA` for a missing group, `INVALID INPUT` for a wrong item, with the group |

- `DV-02` to `DV-14` stop the whole import. No row is left out, no value is
  corrected, and the workbook lists every finding.
- An enabled channel without a ceiling is `INCOMPLETE DATA`, because its rule
  requires the ceiling. A disabled channel needs no value and issues nothing:
  what the plan foresees for it is shown as not placed.
- A movement that an item cannot have, such as maturities above the balance,
  shows only month by month: the [status of `CALC-02`](CALCULATION_CONTRACTS.md#balance-projection) reports it.
- Each rule has an identifier that the workbook reports with its finding.
- Invalid input is reported, never silently corrected, rounded or defaulted.
- State whether a rule stops the whole import or excludes the row, and where
  excluded rows are listed.
- After a failed import, the workbook shows no results from earlier data as if
  they were current.

## Point-in-time data

Use only data that was known on the reporting date. State, for each dataset,
which date decides that: the reporting date, a market data cut-off, or the
date a record was booked.

For the inputs of the core engine it is the `reference_date` of `DS-02`. The
plan, the scenarios and the estimates look forward, but use only what was known
on that date.

## Volume

Excel worksheets hold at most 1,048,576 rows and 16,384 columns. State the
expected and the largest supported volume, and how the workbook imports data
beyond a sheet's limits, if it needs to.

The keys of the datasets fix the number of rows of most of them: the largest
is `DS-04`, with 1,188. Only `DS-05`, `DS-10` and `DS-19` have a free number of
rows. The supported volume is 5,000 securities, 1,000 transfers and 500 rows of
groups, far below the limits of a sheet.

## Lineage

Each import records, where the workbook can read it later:

- the file name and its SHA-256;
- the number of rows read, accepted and rejected;
- the reporting date and the import time;
- the commit of the workbook's source, when the build records it.

## Synthetic data

The repository holds synthetic data only: no real positions, counterparties,
clients or amounts. Test fixtures say they are synthetic and how they were
made.

`tests/datasets/synthetic-bank/` holds one file for each dataset of the core
engine and fills every field. `python tests/datasets/make_synthetic_bank.py`
writes it: every figure is invented there, with round numbers, and none
describes a real institution. The scenarios and the coefficients are examples
of a format, not a calibration.

## Decisions

| Date | Decision | Reason | Issue |
| --- | --- | --- | --- |
| 2026-12-23 | The horizon is fixed at 36 months. The start date of the plan is an input, and every date, label and year follows from it | The model is reused for the next plan without rebuilding its calendar | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | The maturity of each action, its renewal, its 30-day outflow rate, whether its collateral qualifies as HQLA, and the months of the repo's return are inputs | They are assumptions to calibrate, not constants of the calculation | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | The part of the existing repo and interbank stock that matures within 30 days, its counterparty, whether its collateral qualifies as HQLA, and its 30-day outflow rate are inputs | The total stock alone does not say what falls due. A missing value is reported and never read as zero | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | The bank's own plan is kept as scenario S00, the official plan. It is annual and frozen: no calculation simulates it or changes a value, and an adjustment is a separate record with its reason | The plan that was submitted must stay readable as it was. A correction made inside it would hide what the bank had planned | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-23 | An analysis whose inputs are missing gives the outcome *incomplete data*. There are no separate operating modes | One rule for every analysis is simpler to read and to test than several modes with different scopes | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |
| 2026-12-24 | The model keeps every instrument and type of counterparty that the EBA templates tell apart. Groups are configured afterwards, for calculations and reports | A total cannot be divided again. The [EBA map](EBA_MAP.md#choices-of-the-map) lists the items and the default groups | [#44](https://github.com/danielep71/K-FUNDING-PLAN/issues/44) |
| 2026-12-24 | The central bank part of the repurchase agreements is given by the bank. The amount derived from template `P02.02` is only a check | The templates do not hold an accounting identity between the two | [#44](https://github.com/danielep71/K-FUNDING-PLAN/issues/44) |
| 2026-12-29 | The inputs of the core engine are 18 small tables by item, month, class, channel or scenario. The 22 factors of a scenario are in three of them | A new item, channel or class adds rows and no field. The key of each table says which rows are missing | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) |
| 2026-12-29 | Missing data and wrong data have two outcomes, `INCOMPLETE DATA` and `INVALID INPUT`, and either stops the whole import | The bank has to send the first and to correct the second. An import that leaves rows out would give a plan that nobody wrote | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) |
| 2026-12-29 | An action names one class of reserve securities, or the pool of the other collateral | The capacity falls by class, so the class must be known. An action with several classes is several actions | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) |
| 2026-12-30 | A call or buyback of long-term debt is a month of the security in `DS-05`, not an amount of its item in `DS-04` | An amount by item does not say which security ends, so the same debt could be repaid twice: once when called and once at maturity | [#76](https://github.com/danielep71/K-FUNDING-PLAN/issues/76) |
| 2026-12-30 | Each pool says whether an issue that the bank keeps can be pledged, and at which haircut. An action can name those issues as its collateral | Without the two fields a retained issue had no use in the calculations, or an assumed one | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| 2026-12-30 | The bank gives the term deposits inside the opening balance of each customer deposit item, and those that it takes in each month, apart from the net inflow of sight deposits | Without them the model does not know how much of a maturity has already left. An assumed share would hide the answer in a number that nobody gave | [#89](https://github.com/danielep71/K-FUNDING-PLAN/issues/89) |
