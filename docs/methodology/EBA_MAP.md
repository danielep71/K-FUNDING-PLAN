# 🗺️ EBA map

This guide says where each row of the EBA funding plan templates stands in
the model, and which rows the model does not cover. The import of the
official plan ([#45](https://github.com/danielep71/K-FUNDING-PLAN/issues/45))
and the annual tables by scenario
([#46](https://github.com/danielep71/K-FUNDING-PLAN/issues/46)) will read it,
and the [data contract](DATA_CONTRACT.md) will cite its codes. Nothing reads
it yet.

The templates are Annex II of EBA/GL/2019/05
([`SRC-05`](SOURCES.md#register)), and the instructions are its Annex I
(`SRC-04`). Source of the codes and labels: European Banking Authority. They
keep the [EBA's own terms](SOURCES.md#reuse-terms), not the licence of this
repository. The map is for analysis: it does not claim full compatibility with
the templates, and its tables are not a regulatory report.

## The file

[`eba-map.json`](eba-map.json) is the map, and the tables below are rendered
from it. A row is identified by its template and its row code, never by its
position in a sheet; a value also needs its column code and, in `P02.06`, its
currency.

| Field | Meaning |
| --- | --- |
| `guideline` | The version of the templates that the map follows, its entry in [Sources](SOURCES.md) and the SHA-256 of the official file |
| `items` | The items of the model that the rows refer to, each a stock, a flow, a rate or a ratio |
| `aggregates` | Named groups of items for the calculations and the reports |
| `assumptions` | What the bank or the model must assume to divide a row among items |
| `reasons` | Why the model does not cover a row |
| `templates` | For each template: whom it applies to, its columns with their period, the default unit, sign and annual rule of its rows, and the rows |
| `terms` of a row | Its items, each with the factor `1` or `-1` with which it enters the row |

A row states its own unit, sign, annual rule or columns only where they differ
from those of its template.

| Coverage | Meaning | In the simulated tables |
| --- | --- | --- |
| Direct | The row is one item, and no other row of the template is part of it | The value of the item |
| Aggregated, one item | The row is a part of the item, together with other rows | No value for the row alone: the comparison is on the total of the rows that share the item |
| Aggregated, several items | The row is the sum of the items, with their factors, or their weighted average when they are rates | The sum or the average |
| Split | The row holds several items, divided by a named assumption | The sum; the division depends on the assumption |
| Not covered | The model has no such item, for the stated reason | Not available, never zero |

A subtotal and its details are both in the map, so an import never adds up all
the rows of a template.

## Columns, signs and annual values

- **Balances:** `P01.01` to `P02.03` and `P02.06` to `P02.08` have columns
  `010`, `030`, `040` and `050`: the reference date and the ends of years 1
  to 3. There is no column `020`.
- **Flows:** `P04.01`, `P04.02` and `P05.00` have columns `010` to `040`: the
  year that ends at the reference date, then years 1 to 3.
- **One year only:** the LCR rows of `P01.03` and the pricing templates stop at
  year 1 (`SRC-04`, §8). A later value in this workbook is a management
  projection.
- **Year:** a year is twelve months of the plan. Year 1 begins the day after
  the reference date.
- **Signs** (`SRC-04`, §7): amounts are positive, redemptions included. A
  deficit of the NSFR or of the LCR is negative, and so are a yield or a cost
  under negative rates, and a restructuring in which disposals exceed
  acquisitions. In `P04.01` and `P04.02` a label in brackets is an expense: the
  map reads its amount as positive and subtracts it from the result. Annex I
  leaves that convention to Regulation (EU) No 680/2014, which is not a
  registered source; #45 registers it before it checks an imported result.
- **Annual value:** a balance is that of the last month of the year. A flow is
  the sum of the twelve months. A rate is weighted by the balances at year end
  (`SRC-04`, §22), never averaged over the months. A ratio is calculated again
  from its components at year end, never summed or averaged.

## Applicability

- `P04.01` and `P04.02` are alternatives: the second is for small and
  non-complex institutions, the first for the others (`SRC-04`, §§42–43).
- `P02.06` is not for small and non-complex institutions (`SRC-04`, §25). It is
  repeated for the reporting currency and for each of the two largest
  significant currencies.
- `P02.07` and `P02.08` are only for the other institutions that plan a
  significant restructuring (`SRC-04`, §33).

Annex I and Annex II disagree on the codes of `P02.06`: Annex I (§§29–32)
names the rows 015 to 037 and 045 to 080, while Annex II has `0105` and
`0405` where Annex I has 015 and 045. The map follows Annex II, because a file
in the templates' structure carries those codes.

## Choices of the map

The model keeps apart every type of loan, deposit and debt security that the
templates keep apart. Groups are made afterwards, in the
[aggregates](#aggregates): an item can always be added to others, while a
total cannot be divided again.

The rule covers instruments and types of counterparty. Breakdowns by country,
company size, currency and restructuring are not projected: where rows divide
an item only by country, as those of the loss allowance do, the map holds their
total. The official plan
S00 still keeps those rows as the bank gave them ([#45](https://github.com/danielep71/K-FUNDING-PLAN/issues/45)): the map says what
the engine projects, not what an import discards.

| Rows | Choice | Why |
| --- | --- | --- |
| Loans, `P01.01` `030`, `100`, `190` and `197` | Four items: households, non-financial corporations, other financial corporations, governments | They differ in yield, growth, behaviour and credit risk |
| Deposits from governments, `P01.02` `147` | An item of its own | They can differ from corporate deposits in season, concentration and renewal, even when the LCR rate is the same (`SRC-02`, Article 28(1)) |
| Deposits from other financial corporations, `P01.02` `140` | An item of its own, apart from the deposits of credit institutions, with an outflow rate that is an input | An insurer, a fund and a bank behave differently, and no single rate fits them all (see below) |
| Repurchase agreements, `P01.02` `010` | Divided between the market and the central bank, on an amount that the bank gives | The outflow rate depends on the counterparty (`SRC-02`, Article 28(3)); the row does not show it |
| Short-term debt securities, `P01.02` `160` and `170` | Two items, unsecured and secured | They differ in collateral; each issue also needs its [dates and renewal](#inputs-of-each-funding-item) |
| Senior non-preferred debt and senior debt of a holding company, `P01.02` `194` and `195` | Two items | The first is subordinated by its ranking, the second by the structure of the group (`SRC-04`, rows 194 and 195). The difference matters for the MREL, the resolution strategy, the cost and the level of consolidation |
| The other long-term debt securities, `P01.02` `191` to `193`, `196`, `250`, `280` and `310` | One item each, as in `P05.00` | Capital instruments, subordinated debt and secured debt have different costs, limits and collateral |

`P01.02` `196` holds every long-term unsecured security that the other rows
leave out, and Annex I says that it is mainly senior preferred debt; the item
has that name. An Additional Tier 1 instrument that the bank records in equity
is in row `370`, not in row `191`: the balance sheet holds it once.

### Memo items

A memo item measures a part of other items, or an amount off the balance
sheet. It enters no total, no [aggregate](#aggregates) and no balance check:

| Item | Rows | Value at each month-end |
| --- | --- | --- |
| `household_loan_loss_allowance`, `corporate_loan_loss_allowance` | `P01.01` `041`, `092`, `097`; `111`, `162`, `168` | The loss allowance of the loan item, by step 6 of [`CALC-02`](CALCULATION_CONTRACTS.md#balance-projection). The rows divide it by country and the model does not, so only their total is compared |
| `undrawn_credit_lines` | `P01.01` `230` | Undrawn lines of the month before + new and reopened lines − drawings − lines cancelled or expired |
| `guaranteed_deposits` | `P02.01` `010` | Sum, over the deposit items, of the closing balance × the guaranteed share of the item |
| `unguaranteed_deposits` | `P02.01` `020` | Sum of the closing balances of the deposit items, less `guaranteed_deposits` |
| `long_original_maturity_debt` | `P01.02` `350` | Balance of the securities whose original maturity or, when earlier, first call date at issuance is three years or more. Time never moves a security out of the row |

- **Undrawn lines:** the drawings of a month never exceed the undrawn lines
  available in that month. The LCR reads the undrawn amount too, because its
  outflow is a percentage of what can be drawn (`SRC-02`, Article 31(2)–(8)).
- **Guaranteed deposits:** the deposit items are those of rows `020` to `147`
  of `P01.02`, because row `020` of `P02.01` holds every deposit outside row
  `010` (`SRC-04`). Repurchase agreements are not deposits here. The guarantee
  can lower the outflow rate: for a retail deposit from 10% to 5%, when the
  relationship is established or the account transactional (`SRC-02`,
  Articles 24(1) and 25(1)), and for a deposit of a non-financial customer or
  a public body from 40% to 20% (`SRC-02`, Article 28(1)). The guaranteed
  share alone therefore does not decide the rate.
- [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) defines the inputs of these items, and [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) the rules of the last
  four rows of the table.

`P01.01` `035` and `105` stay out. The model holds no credit stage and no
default of a borrower, and a share of non-performing loans kept constant would
look like a projection without being one.

### Outflow of the deposits of other financial corporations

The rate is an input of the item, with these references for the part that
falls due within 30 days:

| Deposit | LCR outflow rate | Source |
| --- | --- | --- |
| Not covered by another article | 100% | `SRC-02`, Article 31a(1) |
| Operational, for clearing, custody, cash management or comparable services in an established relationship | 25% | `SRC-02`, Article 27(1)(a) |
| The part of that operational deposit covered by a deposit guarantee scheme | 5% | `SRC-02`, Article 27(2) |
| With a residual maturity over 30 days | No 30-day outflow | `SRC-02`, Article 31a(1) |

A bank that does not show that a deposit is operational starts from 100%. The
operational share is an input, never estimated.

### Central bank part of the repurchase agreements

The bank gives the central bank part of row `010` of `P01.02`. The templates
allow only a comparison:

`P02.02` `005` + `P02.02` `010` − `P01.02` `145`

It is not an accounting identity. `P02.02` takes funding programmes whatever
their legal form (`SRC-04`, rows 005 and 010), while `P01.02` divides
repurchase agreements from deposits. The two differ when, for example, a
central bank deposit is outside a programme, or a repurchase agreement with a
central bank is. So:

- a difference from the bank's amount is shown, with its size, and asks for an
  explanation; it never corrects the amount;
- a result below zero or above row `010` shows that the formula does not
  apply;
- when the bank does not give the amount, the analyses that need it return
  *incomplete data*: the formula never fills the gap.

### Issuance channels

Each row of `P05.00` is a channel of its own. The names are those of the
[model items](#model-items):

| Channel | Ceiling | Cost | Collateral |
| --- | --- | --- | --- |
| `additional_tier_1` | Yes | Yes | — |
| `tier_2` | Yes | Yes | — |
| `other_subordinated_debt` | Yes | Yes | — |
| `senior_non_preferred` | Yes | Yes | — |
| `senior_holdco` | Yes | Yes | — |
| `senior_preferred` | Yes | Yes | — |
| `covered_bonds` | Yes | Yes | Cover pool |
| `asset_backed_securities` | Yes | Yes | Assets available for securitisation |
| `other_secured_debt` | Yes | Yes | Other available collateral |

A channel can be disabled, and then it issues nothing. An enabled channel
without a ceiling gives *incomplete data*: a missing limit never means
unlimited capacity. The three secured channels never use the same asset twice.

### New items compared with the prototype

The prototype starts from the liquidity reserve, with three issuance channels,
and not from a full balance sheet. Most of the model items are therefore new.
[`CALC-02`](CALCULATION_CONTRACTS.md#balance-projection) gives each one its roll-forward, [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) its inputs and [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) the
limits of its channel. A bank that does not use an instrument enters zero or
disables the channel: a missing value is not zero.

## Inputs of each funding item

The regulatory treatment and the expected behaviour of an item are separate
inputs, even when their values are equal:

| Input | Items |
| --- | --- |
| LCR outflow rate and stable funding coefficient | Every funding item |
| Run-off and renewal rate in each scenario | Every funding item |
| Original maturity, residual maturity and first call date | Debt securities. The templates place a security by its original maturity or, when earlier, its first call date at issuance (`SRC-04`, rows 150 and 180) |
| Cost of the amount outstanding, and cost of refinancing | Every funding item with a cost |
| Ceiling, and whether the channel is enabled | Each issuance channel |

## What the templates do not hold

A funding plan in the EBA structure is not enough to run the model. The bank
gives these inputs apart; without them the analysis in the second column
returns *incomplete data*:

| Input | Needed by |
| --- | --- |
| Contractual maturities by month of term deposits, repo, interbank funding and debt, with the first call date of each debt security | Monthly flows, 30-day outflows of the LCR, ladder |
| Monthly profile of the flows inside each year | Liquidity reserve by month, and its minimum |
| Composition of the reserve by class of asset: market value, pledged part, eligibility, haircut and days to cash | Liquidity reserve, LCR, survival days |
| Central bank part of the repurchase agreements | 30-day outflows of the LCR, collateral |
| Operational share of the deposits of financial counterparties | LCR |
| Guaranteed share of each deposit item | LCR, `P02.01` by scenario |
| Undrawn committed credit lines by type of borrower, with new, reopened, cancelled and expired lines | Limit of the drawings, LCR |
| Original maturity, or first call date at issuance, of the securities outstanding and of those that each channel issues | `P01.02` `350` by scenario |
| Available collateral, cover pool, assets available for securitisation, and pledged assets | Emergency actions, issuance limits, encumbrance |
| Gross carrying amount and loss allowance of the loans, with charges, reversals and write-offs | Loans net of impairment, by month |
| Depreciation, non-cash gains, and changes of accrued income and expenses | Cash of the result |
| Smallest step of the bank's figures | Tolerance of the opening balance |
| Largest depositors | Concentration of the ten largest |
| Renewal, outflow and inflow rates, stable funding coefficients | Scenarios, LCR, NSFR |
| Ceiling and status of each issuance channel, past issuance, market size, market share and investor shares | Issuance limits |
| Own funds, risk exposure, eligible liabilities and leverage exposure | CET1 and MREL |
| Rate sensitivity and duration of loans and funding | NII, ΔNII, ΔEVE |
| Yields and costs after year 1 | Funding cost and result of years 2 and 3 |
| Interest on the assets with no yield in the model, on the liabilities with no cost, and on hedges | Interest rows of `P04.01` and `P04.02`, result before tax |
| Flows by currency, and transferable share | Currency deficit |
| Payments and receipts by hour | Intraday peak shortfall |
| Past plan with its actuals, and budget | Backtest, reconciliation |

## Templates

<!-- BEGIN generated: eba-map-templates -->
| Template | Content | Applies to | Rows | Direct | Aggregated | Split | Not covered |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `P01.01` | Assets | Every institution | 41 | 12 | 7 | 1 | 21 |
| `P01.02` | Liabilities | Every institution | 45 | 21 | 6 | 1 | 17 |
| `P01.03` | Liquidity ratios | Every institution | 10 | 10 | 0 | 0 | 0 |
| `P02.01` | Insured and uninsured deposits | Every institution | 3 | 2 | 0 | 0 | 1 |
| `P02.02` | Public sector and central bank funding | Every institution | 5 | 0 | 2 | 0 | 3 |
| `P02.03` | Innovative funding structures | Every institution | 4 | 0 | 0 | 0 | 4 |
| `P02.04` | Pricing of loans | Every institution | 18 | 6 | 0 | 0 | 12 |
| `P02.05` | Pricing of deposits and other liabilities | Every institution | 31 | 16 | 3 | 0 | 12 |
| `P02.06` | Assets and liabilities by currency | Institutions that are not small and non-complex | 11 | 0 | 0 | 0 | 11 |
| `P02.07` | Asset restructuring plan | Institutions that are not small and non-complex and plan a significant restructuring | 26 | 0 | 0 | 0 | 26 |
| `P02.08` | Liability restructuring plan | Institutions that are not small and non-complex and plan a significant restructuring | 22 | 0 | 0 | 0 | 22 |
| `P04.01` | Profit or loss | Institutions that are not small and non-complex | 32 | 3 | 16 | 2 | 11 |
| `P04.02` | Profit or loss, small and non-complex institutions | Small and non-complex institutions | 18 | 3 | 8 | 2 | 5 |
| `P05.00` | Issuances and redemptions of debt securities | Every institution | 26 | 21 | 5 | 0 | 0 |
| **Total** | | | 292 | 94 | 47 | 6 | 145 |
<!-- END generated: eba-map-templates -->

## Model items

A name here is the one the data contract and the calculation contracts use
for the same quantity.

<!-- BEGIN generated: eba-map-items -->
| Item | Kind | Content |
| --- | --- | --- |
| `cash` | Stock | Cash in hand and balances at central banks |
| `reverse_repo_loans` | Stock | Reverse repurchase loans |
| `household_loans` | Stock | Loans to households, net of impairment |
| `corporate_loans` | Stock | Loans to non-financial corporations, net of impairment |
| `credit_institution_loans` | Stock | Loans to credit institutions, other than reverse repurchase loans |
| `other_financial_corporations_loans` | Stock | Loans to other financial corporations, net of impairment |
| `central_bank_loans` | Stock | Loans to central banks, other than balances in cash |
| `government_loans` | Stock | Loans to general governments, net of impairment |
| `derivative_assets` | Stock | Derivatives with a positive value |
| `reserve_securities` | Stock | Debt securities of the liquidity reserve, by class of asset, pledged ones included, before haircuts |
| `other_securities` | Stock | Debt securities outside the liquidity reserve |
| `equity_instruments` | Stock | Equity instruments held |
| `other_assets` | Stock | Every other asset |
| `repo_funding` | Stock | Repurchase agreements with market counterparties |
| `central_bank_repo` | Stock | Repurchase agreements with central banks |
| `household_deposits` | Stock | Deposits from households |
| `corporate_deposits` | Stock | Deposits from non-financial corporations |
| `interbank_funding` | Stock | Unsecured deposits from credit institutions |
| `other_financial_corporations_deposits` | Stock | Deposits from other financial corporations, such as insurers and investment funds |
| `central_bank_deposits` | Stock | Deposits from central banks, other than repurchase agreements |
| `government_deposits` | Stock | Deposits from general governments |
| `short_term_unsecured_debt` | Stock | Unsecured debt securities with an original maturity, or a first call date at issuance, under one year |
| `short_term_secured_debt` | Stock | Secured debt securities with an original maturity, or a first call date at issuance, under one year |
| `additional_tier_1` | Stock | Additional Tier 1 instruments, issued as debt securities |
| `tier_2` | Stock | Tier 2 instruments |
| `other_subordinated_debt` | Stock | Other subordinated debt, which is not own funds |
| `senior_non_preferred` | Stock | Senior non-preferred debt, subordinated by its ranking |
| `senior_holdco` | Stock | Senior unsecured debt of a holding company, subordinated by the structure of the group |
| `senior_preferred` | Stock | Other long-term unsecured debt, mainly senior preferred |
| `covered_bonds` | Stock | Covered bonds |
| `asset_backed_securities` | Stock | Asset-backed securities |
| `other_secured_debt` | Stock | Other long-term secured debt securities |
| `derivative_liabilities` | Stock | Derivatives with a negative value |
| `equity` | Stock | Accounting equity |
| `other_liabilities` | Stock | Every other liability |
| `central_bank_programmes` | Stock | Memo: funding under central bank programmes, whatever its legal form. It is part of central_bank_repo and central_bank_deposits, never added to them |
| `household_loan_loss_allowance` | Stock | Memo: loss allowance of the loans to households, for the credit risk of loans at fair value too. household_loans is already net of it |
| `corporate_loan_loss_allowance` | Stock | Memo: loss allowance of the loans to non-financial corporations, for the credit risk of loans at fair value too. corporate_loans is already net of it |
| `undrawn_credit_lines` | Stock | Memo: nominal amount of the committed credit lines that customers have not drawn. It is off the balance sheet, never added to the assets |
| `guaranteed_deposits` | Stock | Memo: part of the deposits covered by a deposit guarantee scheme. It is part of the deposit items, never added to them |
| `unguaranteed_deposits` | Stock | Memo: rest of the deposits, the part above the limit of the guarantee included. It is part of the deposit items, never added to them |
| `long_original_maturity_debt` | Stock | Memo: debt securities with an original maturity, or a first call date at issuance, of three years or more. It is part of the debt items, never added to them |
| `available_stable_funding` | Stock | Numerator of the NSFR |
| `required_stable_funding` | Stock | Denominator of the NSFR |
| `nsfr` | Ratio | Available over required stable funding |
| `nsfr_surplus` | Stock | Available less required stable funding |
| `liquidity_buffer` | Stock | Numerator of the LCR |
| `gross_outflows` | Stock | Outflows within 30 days, before inflows |
| `capped_inflows` | Stock | Inflows within 30 days, after their cap |
| `net_outflows` | Stock | Denominator of the LCR |
| `lcr` | Ratio | Liquidity buffer over net outflows |
| `lcr_surplus` | Stock | Liquidity buffer less net outflows |
| `household_loan_yield` | Rate | Average yield of the loans to households |
| `corporate_loan_yield` | Rate | Average yield of the loans to non-financial corporations |
| `credit_institution_loan_yield` | Rate | Average yield of the loans to credit institutions |
| `other_financial_corporations_loan_yield` | Rate | Average yield of the loans to other financial corporations |
| `central_bank_loan_yield` | Rate | Average yield of the loans to central banks |
| `government_loan_yield` | Rate | Average yield of the loans to general governments |
| `household_deposit_cost` | Rate | Average cost of the deposits from households |
| `corporate_deposit_cost` | Rate | Average cost of the deposits from non-financial corporations |
| `interbank_funding_cost` | Rate | Average cost of the deposits from credit institutions |
| `other_financial_corporations_deposit_cost` | Rate | Average cost of the deposits from other financial corporations |
| `central_bank_deposit_cost` | Rate | Average cost of the deposits from central banks |
| `government_deposit_cost` | Rate | Average cost of the deposits from general governments |
| `short_term_debt_cost` | Rate | Average cost of the short-term debt securities, secured or not |
| `additional_tier_1_cost` | Rate | Average cost of the Additional Tier 1 instruments, on the amount outstanding |
| `tier_2_cost` | Rate | Average cost of the Tier 2 instruments, on the amount outstanding |
| `other_subordinated_debt_cost` | Rate | Average cost of the other subordinated debt, on the amount outstanding |
| `senior_non_preferred_cost` | Rate | Average cost of the senior non-preferred debt, on the amount outstanding |
| `senior_holdco_cost` | Rate | Average cost of the senior unsecured debt of a holding company, on the amount outstanding |
| `senior_preferred_cost` | Rate | Average cost of the other long-term unsecured debt, on the amount outstanding |
| `covered_bond_cost` | Rate | Average cost of the covered bonds, on the amount outstanding |
| `asset_backed_securities_cost` | Rate | Average cost of the asset-backed securities, on the amount outstanding |
| `other_secured_debt_cost` | Rate | Average cost of the other long-term secured debt securities, on the amount outstanding |
| `loan_interest_income` | Flow | Interest on the loans that have a yield in the model |
| `funding_interest_expense` | Flow | Interest on the deposits and debt securities that have a cost in the model |
| `other_interest_income` | Flow | Interest on the assets that have no yield in the model |
| `other_interest_expense` | Flow | Interest on the liabilities that have no cost in the model, and the cost of hedges |
| `other_net_income` | Flow | Net operating income other than interest, entered as one amount |
| `operating_costs` | Flow | Administrative expenses and depreciation |
| `cost_of_risk` | Flow | Impairment on financial assets |
| `result_before_tax` | Flow | Simplified result before tax |
| `result_after_tax` | Flow | Simplified result after tax |
| `additional_tier_1_maturities` | Flow | Additional Tier 1 instruments that mature or are redeemed early |
| `additional_tier_1_issuance` | Flow | Additional Tier 1 instruments placed on the market |
| `tier_2_maturities` | Flow | Tier 2 instruments that mature or are redeemed early |
| `tier_2_issuance` | Flow | Tier 2 instruments placed on the market |
| `other_subordinated_debt_maturities` | Flow | Other subordinated debt that matures or is redeemed early |
| `other_subordinated_debt_issuance` | Flow | Other subordinated debt placed on the market |
| `senior_non_preferred_maturities` | Flow | Senior non-preferred debt that matures or is redeemed early |
| `senior_non_preferred_issuance` | Flow | Senior non-preferred debt placed on the market |
| `senior_holdco_maturities` | Flow | Senior unsecured debt of a holding company that matures or is redeemed early |
| `senior_holdco_issuance` | Flow | Senior unsecured debt of a holding company placed on the market |
| `senior_preferred_maturities` | Flow | Other long-term unsecured debt that matures or is redeemed early |
| `senior_preferred_issuance` | Flow | Other long-term unsecured debt placed on the market |
| `covered_bond_maturities` | Flow | Covered bonds that mature or are redeemed early |
| `covered_bond_issuance` | Flow | Covered bonds placed on the market |
| `asset_backed_securities_maturities` | Flow | Asset-backed securities that mature or are redeemed early |
| `asset_backed_securities_issuance` | Flow | Asset-backed securities placed on the market |
| `other_secured_debt_maturities` | Flow | Other long-term secured debt securities that mature or are redeemed early |
| `other_secured_debt_issuance` | Flow | Other long-term secured debt securities placed on the market |
| `retained_covered_bonds` | Flow | Covered bonds issued and retained: collateral, no cash |
| `retained_asset_backed_securities` | Flow | Asset-backed securities issued and retained: collateral, no cash |
| `retained_other_secured_debt` | Flow | Other secured debt issued and retained: collateral, no cash |
<!-- END generated: eba-map-items -->

## Aggregates

The default groups of the calculations and the reports. A group never replaces
its items, and changing a group does not change the map of the rows.
[#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) makes them inputs, so that a report can group the items in another
way; each calculation contract names the group that it uses.

<!-- BEGIN generated: eba-map-aggregates -->
| Aggregate | Items | Content |
| --- | --- | --- |
| `customer_loans` | `household_loans`, `corporate_loans`, `other_financial_corporations_loans`, `government_loans` | Loans to every counterparty except credit institutions and central banks |
| `money_market_assets` | `reverse_repo_loans`, `credit_institution_loans`, `central_bank_loans` | Reverse repurchase loans, and loans to credit institutions and central banks |
| `customer_deposits` | `household_deposits`, `corporate_deposits`, `government_deposits` | Deposits from customers that are not financial |
| `central_bank_funding` | `central_bank_repo`, `central_bank_deposits` | Funding from central banks in every legal form |
| `short_term_debt` | `short_term_unsecured_debt`, `short_term_secured_debt` | Short-term debt securities |
| `long_term_unsecured_debt` | `additional_tier_1`, `tier_2`, `other_subordinated_debt`, `senior_non_preferred`, `senior_holdco`, `senior_preferred` | Long-term unsecured debt securities |
| `long_term_secured_debt` | `covered_bonds`, `asset_backed_securities`, `other_secured_debt` | Long-term secured debt securities |
<!-- END generated: eba-map-aggregates -->

## Rows

*Unit and sign* are those of the template, so a row that is not covered has
them too.

<!-- BEGIN generated: eba-map-rows -->
### `P01.01` Assets

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Cash and cash balances at central banks | Direct | `cash` | Amount, positive | Value at year end |  |
| `020` | Reverse repurchase loans | Direct | `reverse_repo_loans` | Amount, positive | Value at year end |  |
| `030` | Loans and advances to households (excl. reverse repurchase loans) | Direct | `household_loans` | Amount, positive | Value at year end |  |
| `035` | o/w non-performing | Not covered | — | Amount, positive | — | The model holds the gross carrying amount and the loss allowance of the loans, and does not project which loans are non-performing. |
| `040` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `041` | Accumulated impairment,accumulated negative changes in fair value due to credit risk for domestic activities (memo item) | Aggregated | `household_loan_loss_allowance` | Amount, positive | Value at year end |  |
| `070` | o/w Loans collateralised by residential immovable property | Not covered | — | Amount, positive | — | The model does not divide loans by type of collateral. |
| `091` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `092` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for other EEA countries activities (memo item) | Aggregated | `household_loan_loss_allowance` | Amount, positive | Value at year end |  |
| `093` | o/w Loans collateralised by residential immovable property | Not covered | — | Amount, positive | — | The model does not divide loans by type of collateral. |
| `096` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `097` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for non-EEA countries activities (memo item) | Aggregated | `household_loan_loss_allowance` | Amount, positive | Value at year end |  |
| `100` | Loans and advances to non-financial corporations (excl. reverse repurchase loans) | Direct | `corporate_loans` | Amount, positive | Value at year end |  |
| `105` | o/w non-performing | Not covered | — | Amount, positive | — | The model holds the gross carrying amount and the loss allowance of the loans, and does not project which loans are non-performing. |
| `110` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `111` | Accumulated impairment,accumulated negative changes in fair value due to credit risk for domestic activities (memo item) | Aggregated | `corporate_loan_loss_allowance` | Amount, positive | Value at year end |  |
| `140` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `150` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `161` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `162` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for other EEA countries activities (memo item) | Aggregated | `corporate_loan_loss_allowance` | Amount, positive | Value at year end |  |
| `163` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `164` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `167` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `168` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for non-EEA countries activities (memo item) | Aggregated | `corporate_loan_loss_allowance` | Amount, positive | Value at year end |  |
| `180` | Loans and advances to credit institutions (excl. reverse repurchase loans) | Direct | `credit_institution_loans` | Amount, positive | Value at year end |  |
| `181` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `182` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `183` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `190` | Loans and advances to other financial corporations (excl. reverse repurchase loans) | Direct | `other_financial_corporations_loans` | Amount, positive | Value at year end |  |
| `191` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `192` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `193` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `195` | Loans and advances to central banks (excl. reverse repurchase loans) | Direct | `central_bank_loans` | Amount, positive | Value at year end |  |
| `197` | Loans and advances general governments (excl. reverse repurchase loans) | Direct | `government_loans` | Amount, positive | Value at year end |  |
| `200` | Derivatives | Direct | `derivative_assets` | Amount, positive | Value at year end |  |
| `205` | Debt securities | Split | `reserve_securities` + `other_securities` | Amount, positive | Value at year end | The share of debt securities that counts in the liquidity reserve is given by the bank: the template does not hold the composition of the reserve. |
| `207` | Equity instruments | Direct | `equity_instruments` | Amount, positive | Value at year end |  |
| `211` | Other assets | Direct | `other_assets` | Amount, positive | Value at year end |  |
| `220` | Total Assets | Aggregated | `cash` + `reverse_repo_loans` + `household_loans` + `corporate_loans` + `credit_institution_loans` + `other_financial_corporations_loans` + `central_bank_loans` + `government_loans` + `derivative_assets` + `reserve_securities` + `other_securities` + `equity_instruments` + `other_assets` | Amount, positive | Value at year end |  |
| `230` | Undrawn committed credit lines | Direct | `undrawn_credit_lines` | Amount, positive | Value at year end |  |
| `240` | Loans and advances to group entities not within the prudential scope of consolidation (excl. reverse repurchase loans) | Not covered | — | Amount, positive | — | The model has no breakdown by group entity. |

### `P01.02` Liabilities

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Repurchase agreements | Split | `repo_funding` + `central_bank_repo` | Amount, positive | Value at year end | The bank gives the central bank part of its repurchase agreements; the rest is repo with market counterparties. The template P02.02 only checks that amount: it is not an accounting identity. |
| `020` | Deposits from households (excl. repurchase agreements) | Direct | `household_deposits` | Amount, positive | Value at year end |  |
| `030` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `051` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `052` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `060` | Deposits from non-financial corporations (excl. repurchase agreements) | Direct | `corporate_deposits` | Amount, positive | Value at year end |  |
| `070` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `090` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `100` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `111` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `112` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `113` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `115` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `130` | Deposits from credit institutions (excl. repurchase agreements) | Direct | `interbank_funding` | Amount, positive | Value at year end |  |
| `131` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `132` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `133` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `140` | Deposits from other financial corporations (excl. repurchase agreements) | Direct | `other_financial_corporations_deposits` | Amount, positive | Value at year end |  |
| `141` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `142` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `143` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `145` | Deposits from central banks (excl. repurchase agreements) | Direct | `central_bank_deposits` | Amount, positive | Value at year end |  |
| `147` | Deposits from general governments (excl. repurchase agreements) | Direct | `government_deposits` | Amount, positive | Value at year end |  |
| `150` | Short-term debt securities issued (original maturity <1 year) | Aggregated | `short_term_unsecured_debt` + `short_term_secured_debt` | Amount, positive | Value at year end |  |
| `160` | Short-term unsecured debt securities issued | Direct | `short_term_unsecured_debt` | Amount, positive | Value at year end |  |
| `170` | Short-term secured debt securities issued | Direct | `short_term_secured_debt` | Amount, positive | Value at year end |  |
| `180` | Long-term debt securities issued (original maturity >=1 year) | Aggregated | `additional_tier_1` + `tier_2` + `other_subordinated_debt` + `senior_non_preferred` + `senior_holdco` + `senior_preferred` + `covered_bonds` + `asset_backed_securities` + `other_secured_debt` | Amount, positive | Value at year end |  |
| `190` | Total long-term unsecured debt securities issued | Aggregated | `additional_tier_1` + `tier_2` + `other_subordinated_debt` + `senior_non_preferred` + `senior_holdco` + `senior_preferred` | Amount, positive | Value at year end |  |
| `191` | Additional Tier 1 instruments | Direct | `additional_tier_1` | Amount, positive | Value at year end |  |
| `192` | Tier 2 instruments | Direct | `tier_2` | Amount, positive | Value at year end |  |
| `193` | Subordinated instruments (not already T1 or T2) | Direct | `other_subordinated_debt` | Amount, positive | Value at year end |  |
| `194` | Senior non-preferred | Direct | `senior_non_preferred` | Amount, positive | Value at year end |  |
| `195` | Senior unsecured (HoldCo) | Direct | `senior_holdco` | Amount, positive | Value at year end |  |
| `196` | Other long-term unsecured instruments | Direct | `senior_preferred` | Amount, positive | Value at year end |  |
| `220` | Total long-term secured debt securities issued | Aggregated | `covered_bonds` + `asset_backed_securities` + `other_secured_debt` | Amount, positive | Value at year end |  |
| `250` | Covered bonds | Direct | `covered_bonds` | Amount, positive | Value at year end |  |
| `280` | Asset backed securities | Direct | `asset_backed_securities` | Amount, positive | Value at year end |  |
| `310` | Other long-term secured debt securities | Direct | `other_secured_debt` | Amount, positive | Value at year end |  |
| `340` | Total debt securities issued | Aggregated | `short_term_unsecured_debt` + `short_term_secured_debt` + `additional_tier_1` + `tier_2` + `other_subordinated_debt` + `senior_non_preferred` + `senior_holdco` + `senior_preferred` + `covered_bonds` + `asset_backed_securities` + `other_secured_debt` | Amount, positive | Value at year end |  |
| `350` | o/w (original maturity >=3 year) | Direct | `long_original_maturity_debt` | Amount, positive | Value at year end |  |
| `360` | Derivatives | Direct | `derivative_liabilities` | Amount, positive | Value at year end |  |
| `370` | Total equity | Direct | `equity` | Amount, positive | Value at year end |  |
| `381` | Other liabilities | Direct | `other_liabilities` | Amount, positive | Value at year end |  |
| `390` | Total liabilities and Equity | Aggregated | `repo_funding` + `central_bank_repo` + `household_deposits` + `corporate_deposits` + `interbank_funding` + `other_financial_corporations_deposits` + `central_bank_deposits` + `government_deposits` + `short_term_unsecured_debt` + `short_term_secured_debt` + `additional_tier_1` + `tier_2` + `other_subordinated_debt` + `senior_non_preferred` + `senior_holdco` + `senior_preferred` + `covered_bonds` + `asset_backed_securities` + `other_secured_debt` + `derivative_liabilities` + `equity` + `other_liabilities` | Amount, positive | Value at year end |  |
| `400` | Deposits from other group entities not within the prudential scope of consolidation (excl. repurchase agreements) | Not covered | — | Amount, positive | — | The model has no breakdown by group entity. |

### `P01.03` Liquidity ratios

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Net Stable Funding Ratio (per cent) | Direct | `nsfr` | Per cent, positive | Recalculated from its components at year end |  |
| `012` | Available stable funding | Direct | `available_stable_funding` | Amount, positive | Value at year end |  |
| `014` | Required stable funding | Direct | `required_stable_funding` | Amount, positive | Value at year end |  |
| `020` | NSFR surplus/(deficit) | Direct | `nsfr_surplus` | Amount, can be negative | Value at year end |  |
| `030` | Liquidity Coverage Ratio (per cent) | Direct | `lcr` | Per cent, positive | Recalculated from its components at year end |  |
| `032` | Liquidity buffer | Direct | `liquidity_buffer` | Amount, positive | Value at year end |  |
| `034` | Net liquidity outflow | Direct | `net_outflows` | Amount, positive | Value at year end |  |
| `035` | Total outflows | Direct | `gross_outflows` | Amount, positive | Value at year end |  |
| `036` | Total redemption for inflows | Direct | `capped_inflows` | Amount, positive | Value at year end |  |
| `040` | LCR surplus/(deficit) | Direct | `lcr_surplus` | Amount, can be negative | Value at year end |  |

### `P02.01` Insured and uninsured deposits

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Deposits covered by a Deposit Guarantee Scheme according to Directive 2014/49/EU or an equivalent deposit guarantee scheme in a third country. | Direct | `guaranteed_deposits` | Amount, positive | Value at year end |  |
| `020` | Deposits not covered by a Deposit Guarantee Scheme according to Directive 2014/49/EU or an equivalent deposit guarantee scheme in a third country. | Direct | `unguaranteed_deposits` | Amount, positive | Value at year end |  |
| `030` | Deposit-like financial instruments which are like deposits but not deposits and are sold to retail customers. | Not covered | — | Amount, positive | — | The model does not single out instruments sold to retail customers. |

### `P02.02` Public sector and central bank funding

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `005` | National and supra-national term (less than one year) repo funding programmes | Aggregated | `central_bank_programmes` | Amount, positive | Value at year end |  |
| `010` | National and supra-national term ( equal or greater than one year) repo funding programmes | Aggregated | `central_bank_programmes` | Amount, positive | Value at year end |  |
| `020` | National and supra-national term (equal or greater than one year) credit guarantee funding programmes | Not covered | — | Amount, positive | — | The model does not single out debt or loans with public support. |
| `030` | National and supra-national term ( equal or greater than one year) credit supply incentive scheme to the real economy | Not covered | — | Amount, positive | — | The model does not single out debt or loans with public support. |
| `040` | National and supra-national term (equal or greater than one year) credit supply scheme to the real economy - loans granted | Not covered | — | Amount, positive | — | The model does not single out debt or loans with public support. |

### `P02.03` Innovative funding structures

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Current debt or debt-like innovative funding structures | Not covered | — | Amount, positive | — | The model does not single out innovative funding structures. |
| `020` | o/w sold to SME | Not covered | — | Amount, positive | — | The model does not single out innovative funding structures. |
| `030` | o/w sold to households | Not covered | — | Amount, positive | — | The model does not single out innovative funding structures. |
| `040` | - o/w sold to households already holding bank deposits | Not covered | — | Amount, positive | — | The model does not single out innovative funding structures. |

### `P02.04` Pricing of loans

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Loans and advances to households (excl. reverse repurchase loans) | Direct | `household_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `020` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `031` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `032` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `050` | Loans to non-financial corporations (excl. reverse repurchase loans) | Direct | `corporate_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `060` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `071` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `072` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `085` | Loans and advances to credit institutions (excl. reverse repurchase loans) | Direct | `credit_institution_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `090` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `100` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `110` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `120` | Loans and advances to other financial corporations (excl. reverse repurchase loans) | Direct | `other_financial_corporations_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `130` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `140` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `150` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `160` | Loans and advances to central banks (excl. reverse repurchase loans) | Direct | `central_bank_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `170` | Loans and advances general governments (excl. reverse repurchase loans) | Direct | `government_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |

### `P02.05` Pricing of deposits and other liabilities

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Deposits from households (excl. repurchase agreements) | Direct | `household_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `020` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `031` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `032` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `050` | Deposits from non-financial corporations (excl. repurchase agreements) | Direct | `corporate_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `060` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `071` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `072` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `079` | Deposits from credit institutions (excl. repurchase agreements) | Direct | `interbank_funding_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `081` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `082` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `083` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `084` | Deposits from other financial corporations (excl. repurchase agreements) | Direct | `other_financial_corporations_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `085` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `086` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `087` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `088` | Deposits from central banks (excl. repurchase agreements) | Direct | `central_bank_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `089` | Deposits from general governments (excl. repurchase agreements) | Direct | `government_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `090` | Short-term debt securities issued (original maturity <1year) | Direct | `short_term_debt_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `100` | Long-term debt securities issued (original maturity >=1year) | Aggregated | `additional_tier_1_cost` + `tier_2_cost` + `other_subordinated_debt_cost` + `senior_non_preferred_cost` + `senior_holdco_cost` + `senior_preferred_cost` + `covered_bond_cost` + `asset_backed_securities_cost` + `other_secured_debt_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `110` | Total long-term unsecured debt securities issued | Aggregated | `additional_tier_1_cost` + `tier_2_cost` + `other_subordinated_debt_cost` + `senior_non_preferred_cost` + `senior_holdco_cost` + `senior_preferred_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `120` | Additional Tier 1 instruments | Direct | `additional_tier_1_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `130` | Tier 2 instruments | Direct | `tier_2_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `140` | Subordinated instruments (not already T1 or T2) | Direct | `other_subordinated_debt_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `150` | Senior non-preferred | Direct | `senior_non_preferred_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `160` | Senior unsecured (HoldCo) | Direct | `senior_holdco_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `170` | Other long-term unsecured instruments | Direct | `senior_preferred_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `180` | Total long-term secured debt securities | Aggregated | `covered_bond_cost` + `asset_backed_securities_cost` + `other_secured_debt_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `190` | Covered bonds | Direct | `covered_bond_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `200` | Asset backed securities | Direct | `asset_backed_securities_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `210` | Other long-term secured debt securities | Direct | `other_secured_debt_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |

### `P02.06` Assets and liabilities by currency

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `0105` | Loans and advances to households and non-financial corporations (exc reverse repurchase loans) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `032` | Loans to credit institutions (exc reverse repurchase loans) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `035` | Loans to other financial corporations (exc reverse repurchase loans) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `037` | Debt securities | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `038` | Other financial assets | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `0405` | Deposits from households and non-financial corporations (exc repurchase agreements) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `062` | Deposits from credit institutions (exc repurchase agreements) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `065` | Deposits from other financial corporations (exc repurchase agreements) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `070` | Short-term debt securities issued (<1year) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `080` | Long-term debt securities issued (>=1year) | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |
| `090` | Other finacial liabilities | Not covered | — | Amount, positive | — | The model projects in the reporting currency. Its currency analysis takes liquidity by currency, not the balance sheet. |

### `P02.07` Asset restructuring plan

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Loans and advances to households (excl. reverse repurchase loans) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `020` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `021` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for domestic activities (memo item) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `050` | o/w Loans collateralised by residential immovable property | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `071` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `072` | o/w Loans collateralised by residential immovable property | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `075` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `080` | Loans to non-financial corporations (excl. reverse repurchase loans) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `090` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `091` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for domestic activities (memo item) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `120` | Small and Medium-sized Enterprises | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `130` | Non-financial corporations other than SMEs | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `141` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `142` | Small and Medium-sized Enterprises | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `143` | Non-financial corporations other than SMEs | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `145` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `160` | Loans and advances to credit institutions (excl. reverse repurchase loans) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `161` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `162` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `163` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `170` | Loans and advances to other financial corporations (excl. reverse repurchase loans) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `171` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `172` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `173` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `180` | Loans and advances to central banks (excl. reverse repurchase loans) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `190` | Loans and advances general governments (excl. reverse repurchase loans) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |

### `P02.08` Liability restructuring plan

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Deposits from households (excl. repurchase agreements) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `020` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `041` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `045` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `050` | Deposits from non-financial corporations (excl. repurchase agreements) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `060` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `080` | Small and Medium-sized Enterprises | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `090` | Non-financial corporations other than SMEs | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `101` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `102` | Small and Medium-sized Enterprises | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `103` | Non-financial corporations other than SMEs | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `105` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `120` | Deposits from credit institutions (excl. repurchase agreements) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `121` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `122` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `123` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `130` | Deposits from other financial corporations (excl. repurchase agreements) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `131` | Domestic activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `132` | Other EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `133` | Non-EEA countries activities | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `140` | Deposits from central banks (excl. repurchase agreements) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |
| `150` | Deposits from general governments (excl. repurchase agreements) | Not covered | — | Amount, can be negative | — | The model has no separate restructuring plan. Its effect is already in the balances of P01.01 and P01.02. |

### `P04.01` Profit or loss

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Interest income | Split | `loan_interest_income` + `other_interest_income` | Amount, can be negative | Sum of the months of the year | Interest on reverse repurchase loans, debt securities and the other assets with no yield in the model is given by the bank as other interest income. |
| `090` | (Interest expenses) | Split | `funding_interest_expense` + `other_interest_expense` | Amount, can be negative | Sum of the months of the year | Interest on liabilities with no cost in the model, and the cost of hedges, are given by the bank as other interest expense. |
| `160` | Dividend income | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `200` | Fee and commission income | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `210` | (Fee and commission expenses) | Aggregated | − `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `220` | Gains or (-) losses on derecognition of financial assets and liabilities not measured at fair value through profit or loss, net | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `280` | Gains or (-) losses on financial assets and liabilities held for trading, net | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `285` | Gains or (-) losses on trading financial assets and liabilities, net | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `287` | Gains or (-) losses on non-trading financial assets mandatorily at fair value through profit or loss, net | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `290` | Gains or (-) losses on financial assets and liabilities designated at fair value through profit or loss, net | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `295` | Gains or (-) losses on non-trading financial assets and liabilities, net | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `340` | Other operating income | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `350` | (Other operating expenses) | Aggregated | − `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `354` | Other items (+/-) contributing to total net operating income, net | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `355` | TOTAL OPERATING INCOME, NET | Aggregated | `loan_interest_income` + `other_interest_income` − `funding_interest_expense` − `other_interest_expense` + `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `360` | (Administrative expenses) | Aggregated | `operating_costs` | Amount, can be negative | Sum of the months of the year |  |
| `370` | (Staff expenses) | Not covered | — | Amount, can be negative | — | The model holds operating costs as one amount. |
| `380` | (Other administrative expenses) | Not covered | — | Amount, can be negative | — | The model holds operating costs as one amount. |
| `390` | (Depreciation) | Aggregated | `operating_costs` | Amount, can be negative | Sum of the months of the year |  |
| `425` | Modification gains or (-) losses, net | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `430` | (Provisions or (-) reversal of provisions) | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `455` | (Increases or (-) decreases of the fund for general banking risks, net) | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `460` | (Impairment or (-) reversal of impairment on financial assets not measured at fair value through profit or loss) | Direct | `cost_of_risk` | Amount, can be negative | Sum of the months of the year |  |
| `520` | (Impairment or (-) reversal of impairment on non-financial assets) | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `590` | Share of the profit or (-) loss of investments in subsidiaries, joint ventures and associates accounted for using the equity method | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `609` | Other items (+/-)contributing to the profit or (-)loss before tax from continuing operations | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `610` | PROFIT OR (-) LOSS BEFORE TAX FROM CONTINUING OPERATIONS | Direct | `result_before_tax` | Amount, can be negative | Sum of the months of the year |  |
| `620` | (Tax expense or (-) income related to profit or loss from continuing operations) | Aggregated | `result_before_tax` − `result_after_tax` | Amount, can be negative | Sum of the months of the year |  |
| `630` | PROFIT OR (-) LOSS AFTER TAX FROM CONTINUING OPERATIONS | Direct | `result_after_tax` | Amount, can be negative | Sum of the months of the year |  |
| `632` | Extraordinary profit or (-) loss after tax | Not covered | — | Amount, can be negative | — | The model has no extraordinary or discontinued items. |
| `640` | Profit or (-) loss after tax from discontinued operations | Not covered | — | Amount, can be negative | — | The model has no extraordinary or discontinued items. |
| `670` | PROFIT OR (-) LOSS FOR THE YEAR | Not covered | — | Amount, can be negative | — | The row equals row 630 only when rows 632 and 640 are zero. |

### `P04.02` Profit or loss, small and non-complex institutions

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Interest income | Split | `loan_interest_income` + `other_interest_income` | Amount, can be negative | Sum of the months of the year | Interest on reverse repurchase loans, debt securities and the other assets with no yield in the model is given by the bank as other interest income. |
| `090` | (Interest expenses) | Split | `funding_interest_expense` + `other_interest_expense` | Amount, can be negative | Sum of the months of the year | Interest on liabilities with no cost in the model, and the cost of hedges, are given by the bank as other interest expense. |
| `200` | Fee and commission income | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `210` | (Fee and commission expenses) | Aggregated | − `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `297` | Operating gains or (-) losses from financial assets and liabilities | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `354` | Other items (+/-) contributing to total net operating income for small and non-complex institutions | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `355` | TOTAL OPERATING INCOME, NET | Aggregated | `loan_interest_income` + `other_interest_income` − `funding_interest_expense` − `other_interest_expense` + `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `360` | (Administrative expenses) | Aggregated | `operating_costs` | Amount, can be negative | Sum of the months of the year |  |
| `390` | (Depreciation) | Aggregated | `operating_costs` | Amount, can be negative | Sum of the months of the year |  |
| `455` | (Increases or (-) decreases of the fund for general banking risks, net) | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `460` | (Impairment or (-) reversal of impairment on financial assets not measured at fair value through profit or loss) | Direct | `cost_of_risk` | Amount, can be negative | Sum of the months of the year |  |
| `609` | Other items (+/-)contributing to the profit or (-)lost before tax from continuing operations for small and non-complex institutions | Not covered | — | Amount, can be negative | — | Between operating costs and the result before tax the model has only the cost of risk. The amount appears as a difference on row 610. |
| `610` | PROFIT OR (-) LOSS BEFORE TAX FROM CONTINUING OPERATIONS | Direct | `result_before_tax` | Amount, can be negative | Sum of the months of the year |  |
| `620` | (Tax expense or (-) income related to profit or loss from continuing operations) | Aggregated | `result_before_tax` − `result_after_tax` | Amount, can be negative | Sum of the months of the year |  |
| `630` | PROFIT OR (-) LOSS AFTER TAX FROM CONTINUING OPERATIONS | Direct | `result_after_tax` | Amount, can be negative | Sum of the months of the year |  |
| `632` | Extraordinary profit or (-) loss after tax | Not covered | — | Amount, can be negative | — | The model has no extraordinary or discontinued items. |
| `640` | Profit or (-) loss after tax from discontinued operations | Not covered | — | Amount, can be negative | — | The model has no extraordinary or discontinued items. |
| `670` | PROFIT OR (-) LOSS FOR THE YEAR | Not covered | — | Amount, can be negative | — | The row equals row 630 only when rows 632 and 640 are zero. |

### `P05.00` Issuances and redemptions of debt securities

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `0010` | Total-long term unsecured: Maturing (gross outflow) | Aggregated | `additional_tier_1_maturities` + `tier_2_maturities` + `other_subordinated_debt_maturities` + `senior_non_preferred_maturities` + `senior_holdco_maturities` + `senior_preferred_maturities` | Amount, positive | Sum of the months of the year |  |
| `0020` | Total-long term unsecured: Issuance (gross inflows) | Aggregated | `additional_tier_1_issuance` + `tier_2_issuance` + `other_subordinated_debt_issuance` + `senior_non_preferred_issuance` + `senior_holdco_issuance` + `senior_preferred_issuance` | Amount, positive | Sum of the months of the year |  |
| `0030` | Additional Tier 1 instruments: Maturing (gross outflow) | Direct | `additional_tier_1_maturities` | Amount, positive | Sum of the months of the year |  |
| `0040` | Additional Tier 1 instruments: Issuance (gross inflows) | Direct | `additional_tier_1_issuance` | Amount, positive | Sum of the months of the year |  |
| `0050` | Tier 2 instruments: Maturing (gross outflow) | Direct | `tier_2_maturities` | Amount, positive | Sum of the months of the year |  |
| `0060` | Tier 2 instruments: Issuance (gross inflows) | Direct | `tier_2_issuance` | Amount, positive | Sum of the months of the year |  |
| `0070` | Subordinated instruments (not already T1 or T2): Maturing (gross outflow) | Direct | `other_subordinated_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0080` | Subordinated instruments (not already T1 or T2): Issuance (gross inflows) | Direct | `other_subordinated_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0090` | Senior non-preferred: Maturing (gross outflow) | Direct | `senior_non_preferred_maturities` | Amount, positive | Sum of the months of the year |  |
| `0100` | Senior non-preferred: Issuance (gross inflows) | Direct | `senior_non_preferred_issuance` | Amount, positive | Sum of the months of the year |  |
| `0110` | Senior unsecured (HoldCo): Maturing (gross outflow) | Direct | `senior_holdco_maturities` | Amount, positive | Sum of the months of the year |  |
| `0120` | Senior unsecured (HoldCo): Issuance (gross inflows) | Direct | `senior_holdco_issuance` | Amount, positive | Sum of the months of the year |  |
| `0130` | Other long-term unsecured instruments: Maturing (gross outflow) | Direct | `senior_preferred_maturities` | Amount, positive | Sum of the months of the year |  |
| `0140` | Other long-term unsecured instruments: Issuance (gross inflows) | Direct | `senior_preferred_issuance` | Amount, positive | Sum of the months of the year |  |
| `0150` | Total long-term secured: Maturing (gross outflow) | Aggregated | `covered_bond_maturities` + `asset_backed_securities_maturities` + `other_secured_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0160` | Total long-term secured: Non-retained issuance (gross inflows) | Aggregated | `covered_bond_issuance` + `asset_backed_securities_issuance` + `other_secured_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0170` | Total long-term secured: Issuances retained (memo item) | Aggregated | `retained_covered_bonds` + `retained_asset_backed_securities` + `retained_other_secured_debt` | Amount, positive | Sum of the months of the year |  |
| `0180` | Covered bonds: Maturing (gross outflow) | Direct | `covered_bond_maturities` | Amount, positive | Sum of the months of the year |  |
| `0190` | Covered bonds: Non-retained issuance (gross inflows) | Direct | `covered_bond_issuance` | Amount, positive | Sum of the months of the year |  |
| `0200` | Covered bonds: Issuances retained (memo item) | Direct | `retained_covered_bonds` | Amount, positive | Sum of the months of the year |  |
| `0210` | Asset backed securities: Maturing (gross outflow) | Direct | `asset_backed_securities_maturities` | Amount, positive | Sum of the months of the year |  |
| `0220` | Asset backed securities: Non-retained issuance (gross inflows) | Direct | `asset_backed_securities_issuance` | Amount, positive | Sum of the months of the year |  |
| `0230` | Asset backed securities: Issuances retained (memo item) | Direct | `retained_asset_backed_securities` | Amount, positive | Sum of the months of the year |  |
| `0240` | Other secured long term debt: Maturing (gross outflow) | Direct | `other_secured_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0250` | Other secured long term debt: Non-retained issuance (gross inflows) | Direct | `other_secured_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0260` | Other secured long term debt: Issuances retained (memo item) | Direct | `retained_other_secured_debt` | Amount, positive | Sum of the months of the year |  |
<!-- END generated: eba-map-rows -->

## Changing the map

Edit `eba-map.json`, then render the tables:

```sh
python tools/render_docs.py --write
```

`python tools/check_eba_map.py`, which **Repository integrity** runs, fails on
a missing, repeated or unknown code, on a row without the items, assumption or
reason that its coverage needs, and on an item of a kind that the annual rule
cannot aggregate. It also fails on an aggregate of unknown items or of items
of different kinds. The codes it expects are written in the tool, apart from
the map.

The repository holds no copy of the official file. To compare the map with it,
download the file from the link of `SRC-05` and run:

```sh
python tools/check_eba_map.py --annex FILE
```

It refuses a file whose SHA-256 differs from the recorded one, then compares
each template, column code, row code and label. A new version of the
guideline is a new source and a new `guideline` entry: change the codes in the
tool and the map together.
