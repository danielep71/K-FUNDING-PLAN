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
| Aggregated, several items | The row is the sum of the items, with their factors | The sum |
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

The templates divide the balance sheet more finely than the model. Where a
row could stand in more than one item, the map makes these choices:

| Rows | Choice | Why |
| --- | --- | --- |
| Loans to governments and to other financial corporations, `P01.01` `190` and `197` | Customer loans, with those to households and companies | They earn the customer yield. Loans to credit institutions and central banks stay apart |
| Deposits from governments, `P01.02` `147` | Corporate deposits | The LCR gives them the outflow rate of non-financial customers (`SRC-02`, Article 28(1)) |
| Deposits from other financial corporations, `P01.02` `140` | Interbank funding, not corporate deposits | In the LCR a deposit of a financial customer runs off at 100% (`SRC-02`, Article 31a(1)), unlike one of a company |
| Repurchase agreements, `P01.02` `010` | Divided between the market and the central bank | The outflow rate depends on the counterparty (`SRC-02`, Article 28(3)); the row does not show it |
| Short-term debt securities, `P01.02` `150` | An item of its own | It is neither interbank funding nor one of the three long-term channels |
| Senior unsecured debt of a holding company, `P01.02` `195` | Senior non-preferred | Both rank below the senior preferred debt |
| Additional Tier 1, Tier 2, other subordinated debt, asset-backed and other secured securities | One item, other term debt, whose flows are other net cash flows | The model has issuance limits for senior preferred, senior non-preferred and covered bonds only |

Some items have no equivalent in the prototype, which starts from the
liquidity reserve and not from a full balance sheet: money market assets, the
securities inside and outside the reserve, other assets, central bank funding
apart from repo, short-term debt, other term debt, other liabilities and
equity. [#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37) gives
each one its roll-forward, and
[#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) its input.

## What the templates do not hold

A funding plan in the EBA structure is not enough to run the model. The bank
gives these inputs apart; without them the analysis in the second column
returns *incomplete data*:

| Input | Needed by |
| --- | --- |
| Contractual maturities by month of term deposits, repo, interbank funding and debt | Monthly flows, 30-day outflows of the LCR, ladder |
| Monthly profile of the flows inside each year | Liquidity reserve by month, and its minimum |
| Composition of the reserve, with haircuts and free or pledged status | Liquidity reserve, LCR, survival days |
| Available collateral, cover pool capacity and pledged assets | Emergency actions, issuance limits, encumbrance |
| Largest depositors | Concentration of the ten largest |
| Renewal, outflow and inflow rates, stable funding coefficients | Scenarios, LCR, NSFR |
| Past issuance, market size, market share and investor shares | Issuance limits |
| Own funds, risk exposure, eligible liabilities and leverage exposure | CET1 and MREL |
| Rate sensitivity and duration of loans and funding | NII, ΔNII, ΔEVE |
| Yields and costs after year 1 | Funding cost and result of years 2 and 3 |
| Flows by currency, and transferable share | Currency deficit |
| Payments and receipts by hour | Intraday peak shortfall |
| Past plan with its actuals, and budget | Backtest, reconciliation |

## Templates

<!-- BEGIN generated: eba-map-templates -->
| Template | Content | Applies to | Rows | Direct | Aggregated | Split | Not covered |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `P01.01` | Assets | Every institution | 41 | 1 | 11 | 1 | 28 |
| `P01.02` | Liabilities | Every institution | 45 | 5 | 19 | 1 | 20 |
| `P01.03` | Liquidity ratios | Every institution | 10 | 10 | 0 | 0 | 0 |
| `P02.01` | Insured and uninsured deposits | Every institution | 3 | 0 | 0 | 0 | 3 |
| `P02.02` | Public sector and central bank funding | Every institution | 5 | 0 | 2 | 0 | 3 |
| `P02.03` | Innovative funding structures | Every institution | 4 | 0 | 0 | 0 | 4 |
| `P02.04` | Pricing of loans | Every institution | 18 | 0 | 4 | 0 | 14 |
| `P02.05` | Pricing of deposits and other liabilities | Every institution | 31 | 3 | 8 | 0 | 20 |
| `P02.06` | Assets and liabilities by currency | Institutions that are not small and non-complex | 11 | 0 | 0 | 0 | 11 |
| `P02.07` | Asset restructuring plan | Institutions that are not small and non-complex and plan a significant restructuring | 26 | 0 | 0 | 0 | 26 |
| `P02.08` | Liability restructuring plan | Institutions that are not small and non-complex and plan a significant restructuring | 22 | 0 | 0 | 0 | 22 |
| `P04.01` | Profit or loss | Institutions that are not small and non-complex | 32 | 3 | 16 | 2 | 11 |
| `P04.02` | Profit or loss, small and non-complex institutions | Small and non-complex institutions | 18 | 3 | 8 | 2 | 5 |
| `P05.00` | Issuances and redemptions of debt securities | Every institution | 26 | 5 | 21 | 0 | 0 |
| **Total** | | | 292 | 30 | 89 | 6 | 167 |
<!-- END generated: eba-map-templates -->

## Model items

A name here is the one the data contract and the calculation contracts use
for the same quantity.

<!-- BEGIN generated: eba-map-items -->
| Item | Kind | Content |
| --- | --- | --- |
| `cash` | Stock | Cash in hand and balances at central banks |
| `money_market_assets` | Stock | Reverse repurchase loans and loans to credit institutions and central banks |
| `customer_loans` | Stock | Loans to households, companies, governments and other financial corporations, net of impairment |
| `reserve_securities` | Stock | Debt securities that count in the liquidity reserve, before haircuts |
| `other_securities` | Stock | Debt securities outside the liquidity reserve |
| `other_assets` | Stock | Derivatives, equity instruments and every other asset |
| `repo_funding` | Stock | Repurchase agreements with market counterparties |
| `central_bank_funding` | Stock | Funding from central banks, as a repurchase agreement or as a deposit |
| `retail_deposits` | Stock | Deposits from households |
| `corporate_deposits` | Stock | Deposits from companies and governments |
| `interbank_funding` | Stock | Unsecured deposits from credit institutions and other financial corporations |
| `short_term_debt` | Stock | Debt securities issued with an original maturity under one year |
| `senior_preferred` | Stock | Long-term senior preferred debt |
| `senior_non_preferred` | Stock | Long-term senior non-preferred debt |
| `covered_bonds` | Stock | Covered bonds |
| `other_term_debt` | Stock | Long-term debt without an issuance channel: Additional Tier 1, Tier 2, other subordinated debt, asset-backed and other secured securities |
| `other_liabilities` | Stock | Derivatives and every other liability |
| `equity` | Stock | Accounting equity |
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
| `customer_loan_yield` | Rate | Average yield of the customer loans |
| `retail_deposit_cost` | Rate | Average cost of the retail deposits |
| `corporate_deposit_cost` | Rate | Average cost of the corporate deposits |
| `short_term_funding_cost` | Rate | Average cost of unsecured interbank funding, central bank deposits and short-term debt |
| `senior_preferred_cost` | Rate | Average cost of the senior preferred debt outstanding |
| `senior_non_preferred_cost` | Rate | Average cost of the senior non-preferred debt outstanding |
| `covered_bond_cost` | Rate | Average cost of the covered bonds outstanding |
| `loan_interest_income` | Flow | Interest on the customer loans |
| `funding_interest_expense` | Flow | Interest on the funding that has a cost in the model |
| `other_net_income` | Flow | Net income other than the two interest items, entered as one amount |
| `operating_costs` | Flow | Administrative expenses and depreciation |
| `cost_of_risk` | Flow | Impairment on financial assets |
| `result_before_tax` | Flow | Simplified result before tax |
| `result_after_tax` | Flow | Simplified result after tax |
| `senior_preferred_maturities` | Flow | Senior preferred debt that matures or is redeemed early |
| `senior_non_preferred_maturities` | Flow | Senior non-preferred debt that matures or is redeemed early |
| `covered_bond_maturities` | Flow | Covered bonds that mature or are redeemed early |
| `other_term_debt_maturities` | Flow | Other term debt that matures or is redeemed early; part of the other net cash flows |
| `senior_preferred_issuance` | Flow | Senior preferred debt placed on the market |
| `senior_non_preferred_issuance` | Flow | Senior non-preferred debt placed on the market |
| `covered_bond_issuance` | Flow | Covered bonds placed on the market |
| `other_term_debt_issuance` | Flow | Other term debt placed on the market; part of the other net cash flows |
| `retained_covered_bonds` | Flow | Covered bonds issued and retained: collateral, no cash |
| `retained_other_debt` | Flow | Other secured debt issued and retained: collateral, no cash |
<!-- END generated: eba-map-items -->

## Rows

*Unit and sign* are those of the template, so a row that is not covered has
them too.

<!-- BEGIN generated: eba-map-rows -->
### `P01.01` Assets

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Cash and cash balances at central banks | Direct | `cash` | Amount, positive | Value at year end |  |
| `020` | Reverse repurchase loans | Aggregated | `money_market_assets` | Amount, positive | Value at year end |  |
| `030` | Loans and advances to households (excl. reverse repurchase loans) | Aggregated | `customer_loans` | Amount, positive | Value at year end |  |
| `035` | o/w non-performing | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `040` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `041` | Accumulated impairment,accumulated negative changes in fair value due to credit risk for domestic activities (memo item) | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `070` | o/w Loans collateralised by residential immovable property | Not covered | — | Amount, positive | — | The model does not divide loans by type of collateral. |
| `091` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `092` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for other EEA countries activities (memo item) | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `093` | o/w Loans collateralised by residential immovable property | Not covered | — | Amount, positive | — | The model does not divide loans by type of collateral. |
| `096` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `097` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for non-EEA countries activities (memo item) | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `100` | Loans and advances to non-financial corporations (excl. reverse repurchase loans) | Aggregated | `customer_loans` | Amount, positive | Value at year end |  |
| `105` | o/w non-performing | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `110` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `111` | Accumulated impairment,accumulated negative changes in fair value due to credit risk for domestic activities (memo item) | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `140` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `150` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `161` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `162` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for other EEA countries activities (memo item) | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `163` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `164` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `167` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `168` | Accumulated impairment, accumulated negative changes in fair value due to credit risk for non-EEA countries activities (memo item) | Not covered | — | Amount, positive | — | The model holds loans net of impairment, without non-performing exposures or accumulated impairment. |
| `180` | Loans and advances to credit institutions (excl. reverse repurchase loans) | Aggregated | `money_market_assets` | Amount, positive | Value at year end |  |
| `181` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `182` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `183` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `190` | Loans and advances to other financial corporations (excl. reverse repurchase loans) | Aggregated | `customer_loans` | Amount, positive | Value at year end |  |
| `191` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `192` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `193` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `195` | Loans and advances to central banks (excl. reverse repurchase loans) | Aggregated | `money_market_assets` | Amount, positive | Value at year end |  |
| `197` | Loans and advances general governments (excl. reverse repurchase loans) | Aggregated | `customer_loans` | Amount, positive | Value at year end |  |
| `200` | Derivatives | Aggregated | `other_assets` | Amount, positive | Value at year end |  |
| `205` | Debt securities | Split | `reserve_securities` + `other_securities` | Amount, positive | Value at year end | The share of debt securities that counts in the liquidity reserve is given by the bank: the template does not hold the composition of the reserve. |
| `207` | Equity instruments | Aggregated | `other_assets` | Amount, positive | Value at year end |  |
| `211` | Other assets | Aggregated | `other_assets` | Amount, positive | Value at year end |  |
| `220` | Total Assets | Aggregated | `cash` + `money_market_assets` + `customer_loans` + `reserve_securities` + `other_securities` + `other_assets` | Amount, positive | Value at year end |  |
| `230` | Undrawn committed credit lines | Not covered | — | Amount, positive | — | The model takes the drawdown of a scenario as an amount and does not project the undrawn lines. |
| `240` | Loans and advances to group entities not within the prudential scope of consolidation (excl. reverse repurchase loans) | Not covered | — | Amount, positive | — | The model has no breakdown by group entity. |

### `P01.02` Liabilities

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Repurchase agreements | Split | `repo_funding` + `central_bank_funding` | Amount, positive | Value at year end | The central bank part of the repurchase agreements is the sum of P02.02 rows 005 and 010 less P01.02 row 145. The rest is repo with market counterparties. |
| `020` | Deposits from households (excl. repurchase agreements) | Direct | `retail_deposits` | Amount, positive | Value at year end |  |
| `030` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `051` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `052` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `060` | Deposits from non-financial corporations (excl. repurchase agreements) | Aggregated | `corporate_deposits` | Amount, positive | Value at year end |  |
| `070` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `090` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `100` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `111` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `112` | Small and Medium-sized Enterprises | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `113` | Non-financial corporations other than SMEs | Not covered | — | Amount, positive | — | The model does not divide companies by size. |
| `115` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `130` | Deposits from credit institutions (excl. repurchase agreements) | Aggregated | `interbank_funding` | Amount, positive | Value at year end |  |
| `131` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `132` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `133` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `140` | Deposits from other financial corporations (excl. repurchase agreements) | Aggregated | `interbank_funding` | Amount, positive | Value at year end |  |
| `141` | Domestic activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `142` | Other EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `143` | Non-EEA countries activities | Not covered | — | Amount, positive | — | The model has no breakdown by country. |
| `145` | Deposits from central banks (excl. repurchase agreements) | Aggregated | `central_bank_funding` | Amount, positive | Value at year end |  |
| `147` | Deposits from general governments (excl. repurchase agreements) | Aggregated | `corporate_deposits` | Amount, positive | Value at year end |  |
| `150` | Short-term debt securities issued (original maturity <1 year) | Direct | `short_term_debt` | Amount, positive | Value at year end |  |
| `160` | Short-term unsecured debt securities issued | Not covered | — | Amount, positive | — | The model does not divide short-term debt into secured and unsecured. |
| `170` | Short-term secured debt securities issued | Not covered | — | Amount, positive | — | The model does not divide short-term debt into secured and unsecured. |
| `180` | Long-term debt securities issued (original maturity >=1 year) | Aggregated | `senior_preferred` + `senior_non_preferred` + `covered_bonds` + `other_term_debt` | Amount, positive | Value at year end |  |
| `190` | Total long-term unsecured debt securities issued | Aggregated | `senior_preferred` + `senior_non_preferred` + `other_term_debt` | Amount, positive | Value at year end |  |
| `191` | Additional Tier 1 instruments | Aggregated | `other_term_debt` | Amount, positive | Value at year end |  |
| `192` | Tier 2 instruments | Aggregated | `other_term_debt` | Amount, positive | Value at year end |  |
| `193` | Subordinated instruments (not already T1 or T2) | Aggregated | `other_term_debt` | Amount, positive | Value at year end |  |
| `194` | Senior non-preferred | Aggregated | `senior_non_preferred` | Amount, positive | Value at year end |  |
| `195` | Senior unsecured (HoldCo) | Aggregated | `senior_non_preferred` | Amount, positive | Value at year end |  |
| `196` | Other long-term unsecured instruments | Direct | `senior_preferred` | Amount, positive | Value at year end |  |
| `220` | Total long-term secured debt securities issued | Aggregated | `covered_bonds` + `other_term_debt` | Amount, positive | Value at year end |  |
| `250` | Covered bonds | Direct | `covered_bonds` | Amount, positive | Value at year end |  |
| `280` | Asset backed securities | Aggregated | `other_term_debt` | Amount, positive | Value at year end |  |
| `310` | Other long-term secured debt securities | Aggregated | `other_term_debt` | Amount, positive | Value at year end |  |
| `340` | Total debt securities issued | Aggregated | `short_term_debt` + `senior_preferred` + `senior_non_preferred` + `covered_bonds` + `other_term_debt` | Amount, positive | Value at year end |  |
| `350` | o/w (original maturity >=3 year) | Not covered | — | Amount, positive | — | The model holds the residual maturity of debt, not the original one. |
| `360` | Derivatives | Aggregated | `other_liabilities` | Amount, positive | Value at year end |  |
| `370` | Total equity | Direct | `equity` | Amount, positive | Value at year end |  |
| `381` | Other liabilities | Aggregated | `other_liabilities` | Amount, positive | Value at year end |  |
| `390` | Total liabilities and Equity | Aggregated | `repo_funding` + `central_bank_funding` + `retail_deposits` + `corporate_deposits` + `interbank_funding` + `short_term_debt` + `senior_preferred` + `senior_non_preferred` + `covered_bonds` + `other_term_debt` + `other_liabilities` + `equity` | Amount, positive | Value at year end |  |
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
| `010` | Deposits covered by a Deposit Guarantee Scheme according to Directive 2014/49/EU or an equivalent deposit guarantee scheme in a third country. | Not covered | — | Amount, positive | — | The model does not divide deposits by guarantee scheme. The rows can support the choice of the outflow rates. |
| `020` | Deposits not covered by a Deposit Guarantee Scheme according to Directive 2014/49/EU or an equivalent deposit guarantee scheme in a third country. | Not covered | — | Amount, positive | — | The model does not divide deposits by guarantee scheme. The rows can support the choice of the outflow rates. |
| `030` | Deposit-like financial instruments which are like deposits but not deposits and are sold to retail customers. | Not covered | — | Amount, positive | — | The model does not single out instruments sold to retail customers. |

### `P02.02` Public sector and central bank funding

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `005` | National and supra-national term (less than one year) repo funding programmes | Aggregated | `central_bank_funding` | Amount, positive | Value at year end |  |
| `010` | National and supra-national term ( equal or greater than one year) repo funding programmes | Aggregated | `central_bank_funding` | Amount, positive | Value at year end |  |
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
| `010` | Loans and advances to households (excl. reverse repurchase loans) | Aggregated | `customer_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `020` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `031` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `032` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `050` | Loans to non-financial corporations (excl. reverse repurchase loans) | Aggregated | `customer_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `060` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `071` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `072` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `085` | Loans and advances to credit institutions (excl. reverse repurchase loans) | Not covered | — | Per cent, can be negative | — | The model has a yield for customer loans only. |
| `090` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `100` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `110` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `120` | Loans and advances to other financial corporations (excl. reverse repurchase loans) | Aggregated | `customer_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `130` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `140` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `150` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `160` | Loans and advances to central banks (excl. reverse repurchase loans) | Not covered | — | Per cent, can be negative | — | The model has a yield for customer loans only. |
| `170` | Loans and advances general governments (excl. reverse repurchase loans) | Aggregated | `customer_loan_yield` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |

### `P02.05` Pricing of deposits and other liabilities

| Row | Label | Coverage | Model items | Unit and sign | Annual value | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `010` | Deposits from households (excl. repurchase agreements) | Direct | `retail_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `020` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `031` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `032` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `050` | Deposits from non-financial corporations (excl. repurchase agreements) | Aggregated | `corporate_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `060` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `071` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `072` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `079` | Deposits from credit institutions (excl. repurchase agreements) | Aggregated | `short_term_funding_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `081` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `082` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `083` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `084` | Deposits from other financial corporations (excl. repurchase agreements) | Aggregated | `short_term_funding_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `085` | Domestic activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `086` | Other EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `087` | Non-EEA countries activities | Not covered | — | Per cent, can be negative | — | The model has no breakdown by country. |
| `088` | Deposits from central banks (excl. repurchase agreements) | Aggregated | `short_term_funding_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `089` | Deposits from general governments (excl. repurchase agreements) | Aggregated | `corporate_deposit_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `090` | Short-term debt securities issued (original maturity <1year) | Aggregated | `short_term_funding_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `100` | Long-term debt securities issued (original maturity >=1year) | Not covered | — | Per cent, can be negative | — | The row averages instruments that have no cost in the model. |
| `110` | Total long-term unsecured debt securities issued | Not covered | — | Per cent, can be negative | — | The row averages instruments that have no cost in the model. |
| `120` | Additional Tier 1 instruments | Not covered | — | Per cent, can be negative | — | The model has no cost for this instrument. |
| `130` | Tier 2 instruments | Not covered | — | Per cent, can be negative | — | The model has no cost for this instrument. |
| `140` | Subordinated instruments (not already T1 or T2) | Not covered | — | Per cent, can be negative | — | The model has no cost for this instrument. |
| `150` | Senior non-preferred | Aggregated | `senior_non_preferred_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `160` | Senior unsecured (HoldCo) | Aggregated | `senior_non_preferred_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `170` | Other long-term unsecured instruments | Direct | `senior_preferred_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `180` | Total long-term secured debt securities | Not covered | — | Per cent, can be negative | — | The row averages instruments that have no cost in the model. |
| `190` | Covered bonds | Direct | `covered_bond_cost` | Per cent, can be negative | Average rate, weighted by the balances at year end |  |
| `200` | Asset backed securities | Not covered | — | Per cent, can be negative | — | The model has no cost for this instrument. |
| `210` | Other long-term secured debt securities | Not covered | — | Per cent, can be negative | — | The model has no cost for this instrument. |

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
| `010` | Interest income | Split | `loan_interest_income` + `other_net_income` | Amount, can be negative | Sum of the months of the year | Interest on assets other than customer loans is given by the bank and belongs to other net income. |
| `090` | (Interest expenses) | Split | `funding_interest_expense` − `other_net_income` | Amount, can be negative | Sum of the months of the year | Interest on liabilities with no cost in the model, and the cost of hedges, are given by the bank and lower other net income. |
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
| `355` | TOTAL OPERATING INCOME, NET | Aggregated | `loan_interest_income` − `funding_interest_expense` + `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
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
| `010` | Interest income | Split | `loan_interest_income` + `other_net_income` | Amount, can be negative | Sum of the months of the year | Interest on assets other than customer loans is given by the bank and belongs to other net income. |
| `090` | (Interest expenses) | Split | `funding_interest_expense` − `other_net_income` | Amount, can be negative | Sum of the months of the year | Interest on liabilities with no cost in the model, and the cost of hedges, are given by the bank and lower other net income. |
| `200` | Fee and commission income | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `210` | (Fee and commission expenses) | Aggregated | − `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `297` | Operating gains or (-) losses from financial assets and liabilities | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `354` | Other items (+/-) contributing to total net operating income for small and non-complex institutions | Aggregated | `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
| `355` | TOTAL OPERATING INCOME, NET | Aggregated | `loan_interest_income` − `funding_interest_expense` + `other_net_income` | Amount, can be negative | Sum of the months of the year |  |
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
| `0010` | Total-long term unsecured: Maturing (gross outflow) | Aggregated | `senior_preferred_maturities` + `senior_non_preferred_maturities` + `other_term_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0020` | Total-long term unsecured: Issuance (gross inflows) | Aggregated | `senior_preferred_issuance` + `senior_non_preferred_issuance` + `other_term_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0030` | Additional Tier 1 instruments: Maturing (gross outflow) | Aggregated | `other_term_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0040` | Additional Tier 1 instruments: Issuance (gross inflows) | Aggregated | `other_term_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0050` | Tier 2 instruments: Maturing (gross outflow) | Aggregated | `other_term_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0060` | Tier 2 instruments: Issuance (gross inflows) | Aggregated | `other_term_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0070` | Subordinated instruments (not already T1 or T2): Maturing (gross outflow) | Aggregated | `other_term_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0080` | Subordinated instruments (not already T1 or T2): Issuance (gross inflows) | Aggregated | `other_term_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0090` | Senior non-preferred: Maturing (gross outflow) | Aggregated | `senior_non_preferred_maturities` | Amount, positive | Sum of the months of the year |  |
| `0100` | Senior non-preferred: Issuance (gross inflows) | Aggregated | `senior_non_preferred_issuance` | Amount, positive | Sum of the months of the year |  |
| `0110` | Senior unsecured (HoldCo): Maturing (gross outflow) | Aggregated | `senior_non_preferred_maturities` | Amount, positive | Sum of the months of the year |  |
| `0120` | Senior unsecured (HoldCo): Issuance (gross inflows) | Aggregated | `senior_non_preferred_issuance` | Amount, positive | Sum of the months of the year |  |
| `0130` | Other long-term unsecured instruments: Maturing (gross outflow) | Direct | `senior_preferred_maturities` | Amount, positive | Sum of the months of the year |  |
| `0140` | Other long-term unsecured instruments: Issuance (gross inflows) | Direct | `senior_preferred_issuance` | Amount, positive | Sum of the months of the year |  |
| `0150` | Total long-term secured: Maturing (gross outflow) | Aggregated | `covered_bond_maturities` + `other_term_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0160` | Total long-term secured: Non-retained issuance (gross inflows) | Aggregated | `covered_bond_issuance` + `other_term_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0170` | Total long-term secured: Issuances retained (memo item) | Aggregated | `retained_covered_bonds` + `retained_other_debt` | Amount, positive | Sum of the months of the year |  |
| `0180` | Covered bonds: Maturing (gross outflow) | Direct | `covered_bond_maturities` | Amount, positive | Sum of the months of the year |  |
| `0190` | Covered bonds: Non-retained issuance (gross inflows) | Direct | `covered_bond_issuance` | Amount, positive | Sum of the months of the year |  |
| `0200` | Covered bonds: Issuances retained (memo item) | Direct | `retained_covered_bonds` | Amount, positive | Sum of the months of the year |  |
| `0210` | Asset backed securities: Maturing (gross outflow) | Aggregated | `other_term_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0220` | Asset backed securities: Non-retained issuance (gross inflows) | Aggregated | `other_term_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0230` | Asset backed securities: Issuances retained (memo item) | Aggregated | `retained_other_debt` | Amount, positive | Sum of the months of the year |  |
| `0240` | Other secured long term debt: Maturing (gross outflow) | Aggregated | `other_term_debt_maturities` | Amount, positive | Sum of the months of the year |  |
| `0250` | Other secured long term debt: Non-retained issuance (gross inflows) | Aggregated | `other_term_debt_issuance` | Amount, positive | Sum of the months of the year |  |
| `0260` | Other secured long term debt: Issuances retained (memo item) | Aggregated | `retained_other_debt` | Amount, positive | Sum of the months of the year |  |
<!-- END generated: eba-map-rows -->

## Changing the map

Edit `eba-map.json`, then render the tables:

```sh
python tools/render_docs.py --write
```

`python tools/check_eba_map.py`, which **Repository integrity** runs, fails on
a missing, repeated or unknown code, on a row without the items, assumption or
reason that its coverage needs, and on an item of a kind that the annual rule
cannot aggregate. The codes it expects are written in the tool, apart from the
map.

The repository holds no copy of the official file. To compare the map with it,
download the file from the link of `SRC-05` and run:

```sh
python tools/check_eba_map.py --annex FILE
```

It refuses a file whose SHA-256 differs from the recorded one, then compares
each template, column code, row code and label. A new version of the
guideline is a new source and a new `guideline` entry: change the codes in the
tool and the map together.
