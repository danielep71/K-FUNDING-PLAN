# 📐 Methodology

These guides state, before and while the workbook is built, what each
calculation relies on, accepts, produces and how it is validated. Code review
and green checks show that the repository is consistent; only these guides,
and the evidence they require, show that the figures are right.

| Guide | States |
| --- | --- |
| [📚 Sources](SOURCES.md) | Every regulatory and technical source a rule relies on, the version used, and whether it has been verified. |
| [🗺️ EBA map](EBA_MAP.md) | For each row of the EBA funding plan templates, its item in the model or why the model does not cover it, and the inputs that the templates do not hold. |
| [🧾 Data contract](DATA_CONTRACT.md) | The input datasets, their layout, units and validation, and how an import is traced. |
| [🧮 Calculation contracts](CALCULATION_CONTRACTS.md) | For each calculation: inputs, rules with their sources, outputs, limits and failure behaviour. |
| [✅ Validation plan](VALIDATION_PLAN.md) | Who checks what, the reference values and cross-checks for each calculation, how each rule traces to its procedure, cases and status, what an evidence record contains, and which Excel host behaviour has been measured. |
| [🧪 Numerical test cases](TEST_CASES.md) | The format of the synthetic inputs and expected results, with their provenance and tolerances, that the checks enforce. |
| [📊 Workbook contract](WORKBOOK_CONTRACT.md) | The workbook's sheets, code names, defined names and areas, what each operation writes, and how a failure marks earlier results. |
| [🧪 VBA test harness](TEST_HARNESS.md) | The harness that runs the VBA suites in Excel, its outcomes, the log and certification formats, and the evidence an Excel run leaves. |

Read the first six in that order: a rule cites a source, consumes the data
contract's fields, which cite the EBA map, and is validated as the plan
describes, with test cases in the format the sixth guide defines. The workbook contract then places those
inputs and results in the workbook, and the harness guide says how the VBA
suites run in Excel and what evidence a run leaves.

## Support matrix

The workbook's scope, feature by feature. No calculation is implemented yet.
Until a contract or a dataset exists, the third column links the issue that
defines it; that issue replaces the link with the name of the contract or
dataset:

| Feature | Status | Calculation or input | Notes |
| --- | --- | --- | --- |
| Choice of one of five scenarios: Base, Idiosincratico, Sistemico, Combinato, Personalizzato | Supported | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | One scenario at a time; its factors are entered |
| Import of a funding plan in the EBA structure, kept as the official plan S00 | Supported | [EBA map](EBA_MAP.md), [#45](https://github.com/danielep71/K-FUNDING-PLAN/issues/45) | Annual and frozen: the engine never simulates or changes it. The bank gives apart [what the templates do not hold](EBA_MAP.md#what-the-templates-do-not-hold) |
| Monthly values from annual ones | Supported | [#45](https://github.com/danielep71/K-FUNDING-PLAN/issues/45) | Linear, contractual schedule or a profile given by the bank; an estimated profile is declared |
| Flows, projected balances and funding gap for 36 months | Supported | [`CALC-02`](CALCULATION_CONTRACTS.md#balance-projection), [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Every month of every scenario balances |
| Issuance limits for each of nine debt channels: market closure, ticket, annual ceiling, market share, collateral | Supported | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | A channel can be disabled; a missing ceiling is never unlimited capacity. Retained issuance adds collateral and no cash |
| Emergency actions, with shared collateral, maturity and repayment | Supported | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Additional repo, central bank, term deposits, institutional loan |
| Liquidity reserve before and after the actions, and shortfall against the target | Supported | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Two separate measures: the capacity of the securities, and the net reserve. The cash of the income statement is excluded in the first cash flow mode; [#51](https://github.com/danielep71/K-FUNDING-PLAN/issues/51) and [#52](https://github.com/danielep71/K-FUNDING-PLAN/issues/52) bring it in |
| LCR and NSFR, as management ratios | Supported | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Aggregated projections, before and after the actions; they do not replace the regulatory calculation |
| Survival days, loan to deposit, wholesale share, encumbrance, top 10 depositors, MREL on TREA | Supported | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) | Management indicators |
| Funding cost, FTP, NII, ΔNII, ΔEVE and result before tax | Supported | [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) | ΔEVE is a linear estimate on two aggregates |
| Ladder: daily for the first month, then month ends | Supported | [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) | A peak inside a later month is not seen |
| LCR and NSFR with prudential adjustments, CET1, MREL on TREA and on leverage | Supported | [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) | The adjustments are entered |
| Reverse test on the target reserve | Supported | [#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) | Calculated before the actions |
| Backtest of the past plan against actuals | Supported | [#40](https://github.com/danielep71/K-FUNDING-PLAN/issues/40) | Needs 12 valid pairs |
| Intraday peak shortfall and currency deficit | Supported | [#40](https://github.com/danielep71/K-FUNDING-PLAN/issues/40) | Separate analyses, never added to the monthly gap |
| Differences from budget and reporting data | Supported | [#40](https://github.com/danielep71/K-FUNDING-PLAN/issues/40) | Both are entered |
| Dashboard with ten limits, and fourteen further checks | Supported | [#41](https://github.com/danielep71/K-FUNDING-PLAN/issues/41) | No weighted total score |
| State of the opinion: draft, complete, or on another scenario | Supported | [#41](https://github.com/danielep71/K-FUNDING-PLAN/issues/41) | A complete form is neither a signature nor a check of the judgement |
| Annual tables in the EBA structure by scenario, and differences from S00 | Supported | [#46](https://github.com/danielep71/K-FUNDING-PLAN/issues/46) | Labelled as simulated; a row that is not covered is shown as not available |
| Opening balances, monthly plan, maturities and renewal rates | Entered by the user | Core datasets, [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | A missing value is reported and never read as zero |
| Stress factors, coefficients, outflow rates, limits and warnings | Entered by the user | Core datasets, [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | Management choices to calibrate, not regulatory coefficients, except a rate that cites a registered source |
| Issuance capacity, market size and bank's market share | Entered by the user | Core datasets, [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | Demand does not react to the price |
| Amount, start, maturity, renewal and cost of each action | Entered by the user | Core datasets, [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) | The access to each line needs evidence outside the workbook |
| Judgements, reasons and conditions of the opinion | Entered by the user | [#41](https://github.com/danielep71/K-FUNDING-PLAN/issues/41) | No macro fills them in |
| Regulatory reporting, and import or export in the supervisory format | Not supported | — | The EBA tables are for analysis only |
| Regulatory calculation of LCR, NSFR, own funds and MREL | Not supported | — | Eligibility, caps and filters stay in the bank's official systems |
| Horizon other than 36 months | Not supported | — | The start date is an input |
| Complete projection of income statement and capital | Not supported | — | Result before tax and the CET1 bridge are simplified |
| Curve, basis and option effects on EVE | Not supported | — | Only a parallel shock |
| Probability of a scenario | Not supported | — | Scenarios are assumptions, not forecasts |

- **Supported:** in scope. The workbook calculates it, as the named
  [calculation contract](CALCULATION_CONTRACTS.md) states, once that
  contract's rules are implemented; *Supported* does not say that they are.
  The [traceability table](VALIDATION_PLAN.md#traceability) gives each rule's
  status, from *Not implemented* to *Validated*.
- **Not supported:** out of scope. The contract's *Limits and non-goals* say
  what happens when the input holds it: it is reported as unsupported scope,
  never calculated silently
  ([input and output contracts](../REPOSITORY_STRUCTURE.md#input-and-output-contracts)).
- **Entered by the user:** the workbook does not calculate it: the user
  enters the value, which the [data contract](DATA_CONTRACT.md) or the
  [workbook contract](WORKBOOK_CONTRACT.md) defines and validates, and the
  workbook uses it as entered. Name that input in the third column.

## Filling in the guides

An entry marked *Illustrative* only shows a format: it is neither a decision
nor a result of this project. The marked entries refer to one another, and the
checks, the test cases and the harness's example suite read them, so each
stays until the issue that replaces it:

| Illustrative entry | Where | Replaced in |
| --- | --- | --- |
| Source `SRC-01`, which `CALC-01` cites | [Sources](SOURCES.md#register) | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| Dataset `DS-01`, its fields and validation rule `DV-01` | [Data contract](DATA_CONTRACT.md) and `data-contract.json` | [#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12) |
| Calculation `CALC-01`, with its validation matrix and traceability rows | [Calculation contracts](CALCULATION_CONTRACTS.md#contract-template), [validation plan](VALIDATION_PLAN.md#validation-matrix) | [#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13) |
| Cases `illustrative-format-example` and `illustrative-file-import-example`, with their derivation scripts | [Test cases](TEST_CASES.md) | [#16](https://github.com/danielep71/K-FUNDING-PLAN/issues/16) |
| Accuracy contract `ACC-01` and invariant `INV-01` | `tests/accuracy/contracts.json` | [#16](https://github.com/danielep71/K-FUNDING-PLAN/issues/16) |
| `CaseIllustrativeResults` and the relation tests | `TEST_Examples.bas` and `TEST_Relations.bas` in `tests/modules/` | [#16](https://github.com/danielep71/K-FUNDING-PLAN/issues/16) |
| Sheets `Readme` and `Inputs`, with their names, area and operation | [Workbook contract](WORKBOOK_CONTRACT.md#sheets), `tools/devbuild/workbook.json` | [#15](https://github.com/danielep71/K-FUNDING-PLAN/issues/15) |

Replace those entries with the project's own and keep the columns. An entry
that another one still uses goes in the same change as that one. The data
contract's datasets and fields are edited in its
[machine-readable contract](DATA_CONTRACT.md#machine-readable-contract), which
renders their tables. Tables that define a format or a status, such as the
traceability statuses, describe the method and have no illustrative entry.

Record each decision, with the issue where it was taken, in the *Decisions*
table of the guide it concerns. [Sources](SOURCES.md), the
[data contract](DATA_CONTRACT.md), the
[calculation contracts](CALCULATION_CONTRACTS.md) and the
[workbook contract](WORKBOOK_CONTRACT.md) have one; while it is empty, nothing
has been decided in that guide. The numerical test cases and the VBA test
harness define formats and tools, and have none. Two tables of the
[validation plan](VALIDATION_PLAN.md) differ:

- **Open decisions** lists the questions the plan leaves open, with their
  options. Remove each question once the plan states the choice.
- **Host behaviour** has no illustrative entry: its entries record Excel
  behaviour that the repository's tools rely on. Keep them, and add the
  behaviour that the project's code relies on. Their *Issue* column cites
  this repository's evidence for each entry, or holds a dash until the
  behaviour is measured here: link the entry to that evidence once it is.

Byte-preserved copies of sources go under `docs/methodology/sources/`, whose
Git and editor rules are already set; [Sources](SOURCES.md) describes the
naming and the register entry, with its SHA-256, that each copy needs.
