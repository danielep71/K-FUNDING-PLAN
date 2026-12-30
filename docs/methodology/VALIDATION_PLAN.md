# ✅ Validation plan

This plan says how each [calculation contract](CALCULATION_CONTRACTS.md) is
shown to hold, and what evidence a result needs before anyone relies on it.

## Responsibilities

Implementing a calculation, checking it independently and accepting it are
separate steps, recorded separately even when one person does all three.
Code review and passing repository checks are necessary, but they are not
evidence that a figure is right: the static checks never run Excel or a
calculation.

## Reference values

An expected result is never taken from the workbook. Two kinds of value
validate a rule:

- **Published:** printed in a registered [source](SOURCES.md), such as a
  worked example of the regulation.
- **Independent:** computed by an external implementation by another author,
  registered in the source register with an `IMPL-` ID.

A value the project computes itself, by hand, in a separate spreadsheet that
shares no formulas with the workbook, or with a Python script under
`tests/derivations/`, is an `illustrative` cross-check: it catches defects,
but it validates no rule. Record how each value was derived and who derived
it. A reference script is a test tool, never a runtime dependency of the
workbook.

Each comparison has an absolute and a relative tolerance, with the reason for
them: the source's own rounding, or the precision of `Double` arithmetic.

The [numerical test cases](TEST_CASES.md) record each expected value with its
reference class (`published`, `independent` or `illustrative`), its source,
its derivation and its tolerance
([reference classes](TEST_CASES.md#reference-classes)). Only `published` and
`independent` values validate a rule: a rule reaches *Validated* in the
[traceability table](#traceability) only through one of them.

## Validation matrix

| Calculation | Reference values | Evidence | Status |
| --- | --- | --- | --- |
| *Illustrative:* `CALC-01` | `illustrative` cross-checks only: two `nominal` cases, a JSON fixture and a file-based case, whose total of two synthetic notional amounts a derivation script computes; empty input and invalid input rejected are still to cover; no `published` or `independent` value yet | Evidence record per release candidate | Not implemented |
| `CALC-02` | None yet. To cover: a roll-forward of each group of items; a renewal in full and in part; an action that starts and matures; negative cash with a positive reserve; charges, net reversals, a write-off and a recovery; a loan repaid in full at its gross amount, with the allowance reversed, and a security redeemed above its carrying amount, both accepted, and one above them by more than the tolerance, rejected; a run-off of the whole balance in three parts, accepted; a result of 50 after net impairment of 30, which adds 50 to equity and not 20; the same plan in two cash flow modes; the result not available; two classes of securities, with a pledge, a class not eligible and one too slow; the zero and the limit of each tolerance, with figures in euro, thousands and millions; an error after an accepted opening difference; each text of the status. The checks of step 20 run in every case | Evidence record per release candidate | Not implemented |
| `CALC-03` | None yet. To cover: the two examples of the contract, month by month; a renewal of 0% and of 100%, the second equal to the plan; planned growth and a planned fall of a stock; a return in 0 and in 12 months; a renewal estimate above and below the scenario; term deposits all of the opening, all of the plan and mixed; extra drawings above the undrawn lines, and extra drawings on a line that the plan draws later; margins in month 1 only; an extra haircut that passes 1; each text of the status | Evidence record per release candidate | Not implemented |
| `CALC-04` | None yet. To cover: each of the four limits of the annual capacity, and the ticket, as the one that binds; the first month after a closure; two issues in one year, and the capacity of the next; a missing ceiling; a disabled channel; a pool that ends, and one that a maturity fills again; a retained issue with no cash; a haircut of 1, before and only under the stress, with an existing security that matures | Evidence record per release candidate | Not implemented |
| `CALC-05` | None yet. To cover: two actions on the same class, in both orders of start; a pool that a later issue needs; a request above the collateral; a repayment inside the plan and a renewal; each source of collateral; the net liquidity reserve unchanged by a pledge at the same haircut; the actions disabled by the scenario | Evidence record per release candidate | Not implemented |
| `CALC-06` | None yet. To cover: a surplus; a shortfall with positive cash and none with negative cash; the same lowest reserve in two months; survival days with a negative reserve, with residual collateral, and with an outflow of zero | Evidence record per release candidate | Not implemented |
| `CALC-07` | None yet. To cover: lines that end; a security with a call before three years, one of exactly three years and a perpetual one; an issue placed and repaid inside the plan; the guaranteed share at 0 and 1 | Evidence record per release candidate | Not implemented |
| `CALC-08` | None yet. To cover: the example of the caps, and each cap as the one that binds; cash below the cash outside the reserve; `NOT HQLA` with a haircut below 1; a class that only the reserve admits, one that only the buffer admits and one that both admit; a planned renewal that does not lower the outflow; an action one month before its repayment; month 36; inflows above the cap; net outflows of zero; the ratio before the actions below the limit and after them above it | Evidence record per release candidate | Not implemented |
| `CALC-09` | None yet. To cover: an action at 12, 11, 6 and 5 months to its repayment, for cash and for collateral; a negative equity; a cash shortfall that changes neither part; a class with no market value; a required amount of zero | Evidence record per release candidate | Not implemented |
| `CALC-10` | None yet. To cover: a security that passes from 12 to 11 months of residual maturity; one already under a year at month 0; a new issue counted in part; a fall of the loans; encumbrance before and after an action, and with an empty class of securities; margins that stay encumbered after month 1; each denominator at zero | Evidence record per release candidate | Not implemented |
| `CALC-11` | None yet. To cover: a corrupted result for each check, which must fail; a cash shortfall and a *result outside cash* in a correct result, which must pass; a value equal to the limit and to the warning, for a minimum and a maximum; an indicator without a value; the LCR that depends on the actions; an LCR above its limit in a month with a cash shortfall | Evidence record per release candidate | Not implemented |

The *Status* of a calculation is the least advanced
[traceability](#traceability) status of its rules: *Validated* only when every
rule is.

Cover, for each calculation, with the case categories of the
[test-case format](TEST_CASES.md#categories):

- typical cases (`nominal`) and the boundaries of every rule (`boundary`);
- invalid and missing input, which the [data contract](DATA_CONTRACT.md)
  rejects (`invalid`).

Cover with VBA tests, which add no category
([relation, end-to-end and volume tests](TEST_CASES.md#other-tests)):

- failure: an operation that fails clears its earlier results and marks them
  `FAILED` ([status and staleness](WORKBOOK_CONTRACT.md#status-and-staleness));
- repeatability: the same input gives the same output.

A relation test or the end-to-end case runner of the
[harness guide](TEST_HARNESS.md) can check either.

## Traceability

Each rule is traced from the paragraph of its source to the step of the
calculation contract that states it, to the VBA procedure that implements it
and to the test cases that test it, with its validation status:

| Source | Paragraph | Calculation step | VBA procedure | Test cases | Status |
| --- | --- | --- | --- | --- | --- |
| *Illustrative:* `SRC-01` | Article 1(1) | `CALC-01.1` | — | `illustrative-format-example`, `illustrative-file-import-example` | Not implemented |
| — | Identity | `CALC-02.1` | — | — | Not implemented |
| — | Identity | `CALC-02.2` | — | — | Not implemented |
| — | Management choice | `CALC-02.3` | — | — | Not implemented |
| `SRC-04` | §§47–49 | `CALC-02.4` | — | — | Not implemented |
| — | Management choice | `CALC-02.5` | — | — | Not implemented |
| — | Identity | `CALC-02.6` | — | — | Not implemented |
| — | Identity | `CALC-02.7` | — | — | Not implemented |
| — | Identity | `CALC-02.8` | — | — | Not implemented |
| — | Identity | `CALC-02.9` | — | — | Not implemented |
| — | Management choice | `CALC-02.10` | — | — | Not implemented |
| — | Identity | `CALC-02.11` | — | — | Not implemented |
| — | Management choice | `CALC-02.12` | — | — | Not implemented |
| — | Identity | `CALC-02.13` | — | — | Not implemented |
| — | Management choice | `CALC-02.14` | — | — | Not implemented |
| — | Identity | `CALC-02.15` | — | — | Not implemented |
| — | Identity | `CALC-02.16` | — | — | Not implemented |
| — | Management choice | `CALC-02.17` | — | — | Not implemented |
| — | Management choice | `CALC-02.18` | — | — | Not implemented |
| — | Identity | `CALC-02.19` | — | — | Not implemented |
| — | Management choice | `CALC-02.20` | — | — | Not implemented |
| `SRC-06` | §154 | `CALC-03.1` | — | — | Not implemented |
| — | Management choice | `CALC-03.2` | — | — | Not implemented |
| — | Management choice | `CALC-03.3` | — | — | Not implemented |
| — | Management choice | `CALC-03.4` | — | — | Not implemented |
| — | Management choice | `CALC-03.5` | — | — | Not implemented |
| — | Management choice | `CALC-03.6` | — | — | Not implemented |
| — | Management choice | `CALC-03.7` | — | — | Not implemented |
| — | Management choice | `CALC-03.8` | — | — | Not implemented |
| — | Management choice | `CALC-03.9` | — | — | Not implemented |
| — | Management choice | `CALC-03.10` | — | — | Not implemented |
| — | Management choice | `CALC-03.11` | — | — | Not implemented |
| — | Management choice | `CALC-04.1` | — | — | Not implemented |
| — | Management choice | `CALC-04.2` | — | — | Not implemented |
| — | Management choice | `CALC-04.3` | — | — | Not implemented |
| — | Management choice | `CALC-04.4` | — | — | Not implemented |
| — | Management choice | `CALC-04.5` | — | — | Not implemented |
| — | Management choice | `CALC-04.6` | — | — | Not implemented |
| — | Management choice | `CALC-04.7` | — | — | Not implemented |
| — | Management choice | `CALC-04.8` | — | — | Not implemented |
| `SRC-04` | §§47–49 | `CALC-04.9` | — | — | Not implemented |
| — | Management choice | `CALC-04.10` | — | — | Not implemented |
| — | Management choice | `CALC-04.11` | — | — | Not implemented |
| — | Management choice | `CALC-05.1` | — | — | Not implemented |
| — | Management choice | `CALC-05.2` | — | — | Not implemented |
| — | Management choice | `CALC-05.3` | — | — | Not implemented |
| — | Management choice | `CALC-05.4` | — | — | Not implemented |
| — | Management choice | `CALC-05.5` | — | — | Not implemented |
| — | Management choice | `CALC-05.6` | — | — | Not implemented |
| — | Identity | `CALC-05.7` | — | — | Not implemented |
| — | Management choice | `CALC-05.8` | — | — | Not implemented |
| — | Management choice | `CALC-05.9` | — | — | Not implemented |
| — | Identity | `CALC-06.1` | — | — | Not implemented |
| `SRC-06` | §159 | `CALC-06.2` | — | — | Not implemented |
| — | Management choice | `CALC-06.3` | — | — | Not implemented |
| `SRC-06` | §159 | `CALC-06.4` | — | — | Not implemented |
| — | Management choice | `CALC-06.5` | — | — | Not implemented |
| `SRC-06` | §160(c) | `CALC-06.6` | — | — | Not implemented |
| — | Identity | `CALC-07.1` | — | — | Not implemented |
| — | Management choice | `CALC-07.2` | — | — | Not implemented |
| `SRC-04` | §§22–44 | `CALC-07.3` | — | — | Not implemented |
| `SRC-04` | §§22–44 | `CALC-07.4` | — | — | Not implemented |
| — | Management choice | `CALC-07.5` | — | — | Not implemented |
| `SRC-02` | Article 10(1)(a)–(b) | `CALC-08.1` | — | — | Not implemented |
| `SRC-02` | Articles 7(2) and 9 | `CALC-08.2` | — | — | Not implemented |
| `SRC-02` | Article 17(1) and (3), and Annex I | `CALC-08.3` | — | — | Not implemented |
| `SRC-02` | Articles 24, 25, 27, 28(1) and 31a(1) | `CALC-08.4` | — | — | Not implemented |
| `SRC-02` | Articles 22(2)(b), 28(3) and 31a(1) | `CALC-08.5` | — | — | Not implemented |
| `SRC-02` | Articles 22(2)(b) and 31a(1) | `CALC-08.6` | — | — | Not implemented |
| `SRC-02` | Article 28(3) | `CALC-08.7` | — | — | Not implemented |
| `SRC-02` | Article 31 | `CALC-08.8` | — | — | Not implemented |
| `SRC-02` | Article 22 | `CALC-08.9` | — | — | Not implemented |
| `SRC-02` | Article 33(1) and Annex II | `CALC-08.10` | — | — | Not implemented |
| `SRC-02` | Article 4(1) | `CALC-08.11` | — | — | Not implemented |
| — | Management choice | `CALC-08.12` | — | — | Not implemented |
| — | Identity | `CALC-08.13` | — | — | Not implemented |
| `SRC-09` | Articles 428j(1) and 428o(e) | `CALC-09.1` | — | — | Not implemented |
| `SRC-09` | Articles 428k(3)(c), 428l, 428m, 428n and 428o(e) | `CALC-09.2` | — | — | Not implemented |
| `SRC-09` | Article 428i | `CALC-09.3` | — | — | Not implemented |
| `SRC-09` | Articles 428p(4), 428ad(f) and 428ah(1)(a) | `CALC-09.4` | — | — | Not implemented |
| `SRC-09` | Article 428p(1) | `CALC-09.5` | — | — | Not implemented |
| `SRC-09` | Article 428b(1) | `CALC-09.6` | — | — | Not implemented |
| — | Management choice | `CALC-10.1` | — | — | Not implemented |
| — | Management choice | `CALC-10.2` | — | — | Not implemented |
| — | Management choice | `CALC-10.3` | — | — | Not implemented |
| — | Management choice | `CALC-10.4` | — | — | Not implemented |
| — | Management choice | `CALC-10.5` | — | — | Not implemented |
| — | Management choice | `CALC-10.6` | — | — | Not implemented |
| `SRC-09` | Article 72c(1) | `CALC-10.7` | — | — | Not implemented |
| — | Management choice | `CALC-10.8` | — | — | Not implemented |
| — | Management choice | `CALC-10.9` | — | — | Not implemented |
| — | Identity | `CALC-11.1` | — | — | Not implemented |
| — | Identity | `CALC-11.2` | — | — | Not implemented |
| — | Identity | `CALC-11.3` | — | — | Not implemented |
| — | Identity | `CALC-11.4` | — | — | Not implemented |
| — | Identity | `CALC-11.5` | — | — | Not implemented |
| — | Identity | `CALC-11.6` | — | — | Not implemented |
| — | Management choice | `CALC-11.7` | — | — | Not implemented |
| — | Management choice | `CALC-11.8` | — | — | Not implemented |
| — | Management choice | `CALC-11.9` | — | — | Not implemented |
| — | Management choice | `CALC-11.10` | — | — | Not implemented |
| — | Management choice | `CALC-11.11` | — | — | Not implemented |

- **Source and paragraph:** a `SRC-` ID of the [source register](SOURCES.md)
  and the exact paragraph, as in the step's *Source* column. A rule that no
  source states has `—` and one of two texts: `Identity`, for a rule that is
  true by arithmetic or accounting, or `Management choice`, for a decision of
  this project, recorded in the contract's *Decisions* table when it has
  alternatives.
- **Calculation step:** `CALC-NN.<step>`, a step of the *Rules* table of
  that [calculation contract](CALCULATION_CONTRACTS.md). A rule implemented
  in several steps has one row per step.
- **VBA procedure:** `Module.Procedure` of a component under `src/`, or `—`
  while none implements the rule. Name every procedure that applies the rule.
- **Test cases:** the IDs of the [test cases](TEST_CASES.md) that test the
  step, or `—`. Each case tests the row's calculation.
- **Status:** one of the four below.

| Status | Meaning | The row names |
| --- | --- | --- |
| Validated | A `published` or `independent` case passes for the rule on an Excel run of the release candidate ([completeness policy](TEST_CASES.md#completeness-policy)) | A procedure, and a case with a `published` or `independent` output whose `rule` is the row's step |
| Exercised | Cases run the rule, but none is a `published` or `independent` case that passed: they are `illustrative`, or the reference cases have not passed yet | A procedure and at least one case |
| Not validated | Implemented, but no case tests it | A procedure and no case |
| Not implemented | No procedure implements it yet; its cases may come first | No procedure |

`python tools/check_test_cases.py`, which **Repository integrity** runs,
fails a row whose source is neither in the register nor `—` with one of those
two texts, whose step is not one that
the *Rules* table of a declared calculation lists, whose procedure is not in
a component under `src/`, whose case does not exist or tests another
calculation, or whose status contradicts what the row names. It cannot see an Excel run: whether a
`Validated` rule's case passed on the release candidate is the
[evidence record](#evidence-record)'s to show.

## Evidence record

Each run of a check in Excel records:

- the commit of the source and the workbook it was built into;
- the case, its expected value, that value's provenance and the tolerance;
- the observed value and the outcome;
- the Excel build, its bitness and the Windows version;
- who ran it, who reviewed it, and when.

A check that was not run is recorded as `NOT RUN` with the reason. It is
never a pass.

An Excel run of the harness keeps the host, who ran it, when and how it
ended in its [host record](TEST_HARNESS.md#host-record), also when it stopped
early. `tools/check_excel_run.py` rejects a record that lacks one of them or
leaves who ran it, when or how it ended `UNKNOWN`, and accepts an outcome
other than `PASS` only as evidence of that outcome.

### What an accuracy contract proves

A frozen [accuracy contract](TEST_CASES.md#accuracy-contracts) whose results
pass on an Excel run of the candidate shows that, on that host, the worst
error of the calculation over its calibration and holdout cases stays within
the threshold. The threshold is the guarantee a release may publish. A
target, when the contract declares one, is only reported: a worst error
above it but within the threshold passes, marked `target missed`, and shows
that the calculation is less accurate than aimed for, not that the guarantee
fails. The holdout cases played no part in setting the threshold,
and their values are `published` or `independent`. The evidence for the
first is the [holdout exposure record](TEST_CASES.md#holdout-exposure-record):
the holdout stays sealed while the contract is draft, and the record binds
its first measurement under the contract's decision to the contract entry,
its threshold, the holdout's fixtures and expected files, and the design
document if any. The check fails when any of them changes, or the threshold
is lowered, under the same decision. The record shows what was measured with
the tools, not what someone computed by hand: a threshold is only as
independent of its holdout as the people who set it kept it. It proves
nothing outside those cases, regime and host. A draft contract, a frozen
contract with no recorded exposure, and any contract on `illustrative`
values, validate nothing. Record each contract's worst errors with the
evidence, with its threshold, its target and the number of exposures of its
holdout.

An [invariant](TEST_CASES.md#invariants) of the registry that the same run
passes shows that, on that host, the results of its cases keep its bounds,
its order or its sum, whatever the status of the contracts over them. It
proves only what its `basis` states, on those cases, and holds for no other
input. Record each invariant's line with the evidence, with the monotone
reversals it counted within the allowance.

<a id="host-behaviour"></a>

## Host behaviour

The code relies on how Excel and the VBE behave: which settings an operation
changes, how a name is re-cased, what an import needs, how a window or an
event behaves. Such behaviour can differ by Excel build, channel, bitness and
policy. Record each behaviour that the code or a guide relies on here, with
whether it was measured:

| ID | Behaviour | Status | Probe | Host | Date | Result | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `HB-01` | The VBE re-cases every use of a name to its latest spelling, so an exported module can differ from its source only in the letter case of code outside strings and comments | `assumed` | The next Excel run by hand: the `Note:` lines of `tools/check_excel_run.py` | — | — | Not measured: no Excel run has recorded a re-cased export yet. `tools/check_excel_run.py` tolerates it: it compares that code without letter case and reports each re-cased identifier as a note | — |
| `HB-02` | Excel started through COM can follow the user's macro setting (`AutomationSecurity` is `msoAutomationSecurityByUI`, set by policy). A workbook it opens then has its macros disabled, and `Application.Run` fails with *Excel 4.0 (XLM) macros have been disabled*, because the VBA procedure is not found | `measured` | By hand: in PowerShell, open the built workbook through COM and `Run` `'<workbook>'!TEST_Harness.LastResult` | Microsoft 365 Excel 16.0 build 20430, channel not recorded, 64-bit; Windows 11 Enterprise 25H2, build 26200.9711 | 2026-11-03 | `AutomationSecurity` was `ByUI`, and `Run` failed with that message. `tools/devbuild/excel_run.py` changes no macro setting: it waits for **Enable Content** | — |
| `HB-03` | `Application.Run` reaches a public procedure of an `Option Private Module` module when the name is qualified with the workbook (`'Book.xlsm'!Module.Procedure`) | `measured` | As `HB-02`, in a session whose macros were enabled | As `HB-02` | 2026-11-03 | `'Workbook-development.xlsm'!TEST_Harness.LastResult` ran | — |
| `HB-04` | In a workbook opened through COM with its macros disabled, **Enable Content** enables them without reopening, and `Application.Run` then reaches its procedures | `measured` | `python tools/devbuild/excel_run.py` on a host with `HB-02`: click **Enable Content** in the yellow bar | As `HB-02` | 2026-11-03 | Excel showed the yellow bar; after the click, the certification ran to `excel-run: PASS` without reopening the workbook | — |
| `HB-05` | The project that `tools/devbuild/vba_project.py` writes holds no compiled code (`_VBA_PROJECT` version `0xFFFF`, no performance cache), so Excel reads it from source and compiles each module when it is first used: the code that runs is the source the build wrote, and no Trust access to the VBA project object model is needed | `assumed` | By hand: open a development build in Excel, check that `? TEST_Harness.LastResult` runs in the Immediate window, which compiles that module on its first use, then check that **Debug → Compile VBAProject**, which compiles the other modules, completes | — | — | Not measured by a probe of its own. `tools/devbuild/build_workbook.py` relies on it, and so does the identity by rebuild of `tools/check_excel_run.py`, which proves that the workbook Excel ran holds the source of the commit, not that Excel compiled it | — |
| `HB-06` | **End** in an error dialog, or **Run → Reset** in the VBE, resets the project and clears every module-level variable, so the harness's active run and recovery flag are lost and the stop is not detected | `assumed` | By hand: set a breakpoint on the line `TEST_Harness.BeginCase "text-exact"` of `TEST_Examples.CaseExactText`, type `TEST_Examples.RunExampleTests "<fixtures>"` with the full path of `tests/fixtures/` in the Immediate window, and when the run pauses there, choose **Run → Reset**; then check that `? TEST_Harness.LastResult` is empty and that the next run is not refused | — | — | Not measured. The harness guides tell you to check Excel's state by hand after such a stop | — |
| `HB-07` | The Immediate window keeps only its last 200 lines | `assumed` | By hand: print 250 numbered lines with `Debug.Print`, then check that the first line left is line 51 | — | — | Not measured. The installation guide tells you to save the whole log with `TEST_Harness.SaveLog` | — |

- **Status:** `measured` when a probe ran on the named host and its output is
  kept; `assumed` otherwise.
- **Probe:** a `TEST_` procedure under `tests/modules/` that observes the
  behaviour and prints what it saw, run with the VBA test harness. A
  measurement found by hand names the steps instead.
- **Host:** the Excel product, version and build, its channel and bitness,
  and the Windows version, as in the [evidence record](#evidence-record).
- **Result:** what was observed, and the model it supports. A measurement
  holds for the named host only; it is never generalised to others.

A guide that states host behaviour the code relies on cites its `HB-` entry.
An `assumed` entry is listed under *Limits* in the
[release certification](../release/RELEASE_CERTIFICATION.md) until it is
measured.

## Open decisions

| Decision | Options | Issue |
| --- | --- | --- |
| Whether 12 months is a realistic maturity for the additional repo and the central bank funding | Confirm it with evidence on the lines available; set another maturity for each action; add an explicit renewal | [#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10) |

## Differences from the prototype

My prototype workbook, edition 2.1, is kept outside the repository. Its
results are a comparison, not a reference: each expected value follows the
calculation contracts. These differences are deliberate, and a comparison
explains each gap in the figures with one of them. A gap that none of them
explains is a defect until its cause is found.

| ID | Prototype | This workbook | Effect on the figures |
| --- | --- | --- | --- |
| `DIFF-01` | The dashboard shows the LCR after the actions only | It shows both ratios; a ratio below the limit before the actions gives at least a warning | None on the ratio after the actions; the outcome can change to a warning |
| `DIFF-02` | The additional repo adds no 30-day outflow | It adds one at the month-end before its maturity | Lower LCR just before a maturity |
| `DIFF-03` | The existing repo and interbank stock adds no 30-day outflow | The part that falls due in the next month adds one | Lower LCR in every scenario, *Base* included |
| `DIFF-04` | The actions stay to the end of the plan | Each has a maturity; the cash is repaid and the collateral released | Lower reserve and LCR, and higher shortfall, after a maturity that is not renewed |
| `DIFF-05` | After the acute phase the repo stock returns to its planned level at once | It returns in equal monthly steps, over 12 months by default, and the other funding with a planned balance does the same | Lower reserve during the return |
| `DIFF-06` | The reverse test starts from the reserve after the actions | It starts from the reserve before them | Smaller distance from the target wherever actions are used |
| `DIFF-07` | Total assets are estimated, with no balance against liabilities and equity | Every month balances, and the cash of the income statement either enters the reserve or is a visible line, *result outside cash*, by the cash flow mode | Total assets, and so encumbrance, can change. In `SIMPLIFIED` mode the reserve and the LCR change too |
| `DIFF-08` | A retained issuance has no place of its own | It uses the assets of its pool, adds collateral for the actions and brings no cash | None while the retained amount is zero |
| `DIFF-09` | Dates are fixed on 2027–2029 | The start date is an input | None with the same start date |
| `DIFF-10` | The reserve has no note on the income statement | A note beside it says what it leaves out | None |
| `DIFF-11` | There is no official plan apart from the monthly inputs, and no EBA tables | S00 is kept apart from *Base*, and the EBA tables show each scenario | None on the engine's results |
| `DIFF-12` | *START.HERE* is a guide sheet, and no sheet has a navigation panel | A front page and a home page replace it, with the visual standard of [#22](https://github.com/danielep71/K-FUNDING-PLAN/issues/22) | None |
| `DIFF-13` | Three issuance channels, and grouped loans and deposits | Nine channels and one item for each instrument and type of counterparty of the EBA templates | None when the added channels are disabled and the items of a group have the same rates |
| `DIFF-14` | Loans do not fall by impairment | Loans have a loss allowance, and net impairment lowers loans and equity each month | Slightly lower loans, loan to deposit and required stable funding; none on cash and on the reserve in `LIQUIDITY ONLY` mode |
| `DIFF-15` | The reserve is one amount, already after haircuts | It is the cash position, less the cash outside the reserve, plus the free and eligible securities of each class after their haircut | None while the bank does not trade or pledge reserve securities, and their value, haircut and eligibility and the cash outside the reserve do not change |
| `DIFF-16` | In the acute phase the stock of repo and interbank funding is the planned one × the renewal rate, from the first month | The funding leaves as it falls due, and the share renewed applies to what falls due | Higher reserve in the first months of the acute phase and lower later |
| `DIFF-17` | The extra drawings on the credit lines have no limit | They never exceed the undrawn lines of the month | Higher reserve when a scenario draws more than the lines hold; none otherwise |
| `DIFF-18` | The stress does not change the renewal of the term deposits | In the acute phase it is the lower of the estimate and the rate of the scenario | Lower deposits and reserve in a scenario with a lower rate |
| `DIFF-19` | The LCR reads the net liquidity reserve as its buffer, with a deposit of an action in the outflows at once | It reads a buffer by class of asset, with its haircuts and caps. An action enters the outflows only before its repayment | Different LCR. The bridge between the reserve and the buffer explains the first part |
| `DIFF-20` | In the NSFR the cash of an action counts only when it is a term deposit, and its collateral changes nothing | Both follow the residual maturity of the action | Higher NSFR after the actions while they have 12 months to go, and lower as they approach their repayment |
| `DIFF-21` | The market closure does not stop covered bonds | It is an input of each channel | None with a closure of zero months and full access for that channel |
| `DIFF-22` | One amount of collateral, outside the reserve, backs the secured actions, so their cash always raises the reserve | An action pledges a class of the reserve, a pool or the retained issues, and only what no planned issue needs | Lower proceeds when the collateral is needed elsewhere, and a reserve that a pledge of its own securities does not raise |
| `DIFF-23` | A term deposit that is not renewed is still in the later maturities | It leaves once: the later maturities fall with the term deposits that are left | Higher deposits and reserve when the estimated renewal is below the planned one |

The decisions behind `DIFF-01` to `DIFF-05`, `DIFF-09`, `DIFF-11` and `DIFF-13` are in the
*Decisions* tables of the [calculation contracts](CALCULATION_CONTRACTS.md#decisions)
and the [data contract](DATA_CONTRACT.md#decisions), and the one behind
`DIFF-10` in the [workbook contract](WORKBOOK_CONTRACT.md#decisions).
[#14](https://github.com/danielep71/K-FUNDING-PLAN/issues/14) defines `DIFF-06`, the [balance projection](CALCULATION_CONTRACTS.md#balance-projection) defines `DIFF-07`, `DIFF-14` and `DIFF-15`, and the contracts of the [core engine](CALCULATION_CONTRACTS.md#core-engine) define `DIFF-08` and `DIFF-16` to `DIFF-23`. Add a row
for each new deliberate difference, in the change that decides it.
