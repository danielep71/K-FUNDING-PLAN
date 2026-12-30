# 📜 Changelog

Notable changes to this repository, from a user's point of view. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). It is
neither a commit log nor release evidence.

## 🧭 Maintenance policy

- Add a material change under `[Unreleased]` in the pull request that makes
  it. A change nobody would notice, such as a typo or a refactor with no
  effect, needs no entry.
- Describe the observable result: what exists, what a user or contributor
  can now do, what changed in a contract, and what to do about it.
- Link the issue or pull request that holds the detail.
- Record only evidence that was produced. A static check is not an Excel run:
  say what was and was not run in Excel.
- Once a version has been released, edit an existing entry of the next
  version rather than adding one that describes a change to its unreleased
  work: an entry describes what the release contains. The first release's
  section also records, as **Changed** and **Fixed**, how its additions
  changed while it was prepared.
- Entries move into a dated section only when a release is prepared, as
  [RELEASING.md](RELEASING.md) describes. After that, until the tag exists,
  a fix for a release gate that failed on the candidate records its change in
  the dated section being released
  ([step 2](RELEASING.md#2-integrate-and-freeze-the-candidate)). A published section is not
  rewritten; a demonstrable error is corrected in review, with a line
  `Corrected after release on YYYY-MM-DD: <reason>` in that section.

<a id="date-and-version-rules"></a>

### Date and version rules

`python tools/check_changelog.py` checks the headings, dates, order, link
references and `VERSION`, and that this introduction, the *Current status* of
[RELEASING.md](RELEASING.md#current-status) and the README describe the same
release state; **Repository integrity** also checks that every link reference
points to this repository. Once a release's tag exists, its section must equal
that section at the tag, unless it holds the dated correction line above; a
correction is reported as a note. What a version number means is checked
in review.

| Rule | Standard |
| --- | --- |
| Version | `MAJOR.MINOR.PATCH`, without a leading `v` in headings |
| Release heading | `## [X.Y.Z] - YYYY-MM-DD`, with a real calendar date |
| Order | `[Unreleased]` first, then releases from newest to oldest, by version and date |
| Link references | One for `[Unreleased]` and one for every release; a release's points to `.../releases/tag/vX.Y.Z` |
| `0.y.z` | Initial development: no compatibility is promised between versions |
| Patch, minor, major | From `1.0.0`: a compatible correction, a compatible capability, an incompatible change to a calculation result, an input or output layout, or the supported VBA API |

| Category | Use for |
| --- | --- |
| **Added** | New capabilities, files, checks or tests |
| **Changed** | Changes to existing behaviour, contracts, tooling or documentation |
| **Fixed** | Corrected defects |
| **Security** | Safely disclosed security corrections |
| **Validation** | Evidence actually produced |
| **Known limitations** | Deliberate, unresolved boundaries |

Use only the categories an entry needs.

## [Unreleased]

### Added

- The README shows *Funding plan at a glance*, a one-page poster on how an EU
  bank plans its funding: the rules, the EBA templates, the steps, the limits
  and a worked example. It gives the context and is not a source of the model
  ([#80](https://github.com/danielep71/K-FUNDING-PLAN/issues/80)).
- The data contract defines every input of the core engine in 18 datasets, from
  the opening balance sheet to the scenarios, the actions and the limits. Each
  field has its unit, its limits, its row in the EBA templates or none, its
  origin and the rule that brings months to a year, and each invalid input has a
  stated outcome. The rules between rows and files, such as a complete key or an
  enabled channel without a ceiling, are part of the contract, and
  `python tools/check_data_contract.py --folder` checks them on a complete set.
  A synthetic bank in `tests/datasets/synthetic-bank/` fills every field
  ([#12](https://github.com/danielep71/K-FUNDING-PLAN/issues/12)).
- The model gives its first numbers. `python tests/prototype/balances.py`
  calculates the monthly balances, the cash position, the net liquidity reserve
  and the uncovered need of the synthetic bank over 36 months, as `CALC-02`
  says, and `--stress` adds the movements of a stress. It is a prototype in
  Python, and it validates no rule
  ([#76](https://github.com/danielep71/K-FUNDING-PLAN/issues/76)).
- The calculation contracts of the core engine are written, from `CALC-03` to
  `CALC-11`: the scenario and its stress, the nine issuance channels with their
  collateral, the four emergency actions, the funding gap and the shortfall, the
  memo items, the LCR with a bridge from the net liquidity reserve to its buffer,
  the NSFR, the other indicators, and the checks with the outcome against each
  limit. Each rule names its source or says that it is a management choice, and
  a ratio without a denominator is never within its limit. The data contract
  gains the use and the haircut of the issues that the bank keeps. The bank gives
  its term deposits and the new ones of each month, so that a deposit that is not
  renewed leaves once
  ([#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13),
  [#89](https://github.com/danielep71/K-FUNDING-PLAN/issues/89)).
- The prototype runs the five scenarios. `python tests/prototype/engine.py` gives
  the reserve, the shortfall, the LCR, the NSFR and the survival days of the
  synthetic bank, before and after the four emergency actions, with the outcome
  against each limit. Its README says that the method holds, and what the VBA
  engine must take into account. The outcome of the LCR is now a breach in every
  month in which the bank has no cash, because the ratio does not show it
  ([#77](https://github.com/danielep71/K-FUNDING-PLAN/issues/77)).
- A plan without the groups of customer loans or customer deposits, which the
  indicators read, is refused as incomplete: before, each missing group counted as
  zero ([#93](https://github.com/danielep71/K-FUNDING-PLAN/issues/93)).

### Changed

- The EBA map covers ten more rows: the loss allowance of the loans to
  households and companies, the undrawn credit lines, the deposits with and
  without a guarantee, and the debt with an original maturity of three years or
  more. They are memo items, which enter no total. The two rows on
  non-performing loans stay out, with an updated reason: the map now leaves out
  145 rows of 292 ([#75](https://github.com/danielep71/K-FUNDING-PLAN/issues/75)).

## [0.1.0] - 2026-12-28

The repository is configured for the funding plan project, and its method has
a first agreed base. It holds no workbook and no calculation code.

### Added

- The repository settings baseline is applied and recorded in
  [SETTINGS_EVIDENCE.md](docs/repo_governance/SETTINGS_EVIDENCE.md): `main`
  accepts changes only through a pull request merged with a merge commit,
  `release/**` only through a pull request squashed or merged, and both require
  **Repository integrity**; release branches and `v*` tags cannot be deleted or
  rewritten; Dependabot alerts and security updates are on. Since the
  repository is public, private vulnerability reporting, secret scanning and
  push protection are on too
  ([#3](https://github.com/danielep71/K-FUNDING-PLAN/issues/3),
  [#24](https://github.com/danielep71/K-FUNDING-PLAN/pull/24),
  [#64](https://github.com/danielep71/K-FUNDING-PLAN/issues/64)).
- The method decisions of the funding plan model: the LCR before and after the
  emergency actions, the maturity of those actions and its effect on the 30-day
  outflows, the same rule for the existing repo and interbank stock, the return
  of the repo stock, the exclusion of the income statement from the reserve, and
  the 36-month horizon. Within 30 days means the next month of the plan. One
  question stays open in the validation plan
  ([#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10)).
- The scope of the workbook: the support matrix, the bank's official plan S00
  kept apart from the *Base* scenario, and the list of deliberate differences
  from the prototype
  ([#10](https://github.com/danielep71/K-FUNDING-PLAN/issues/10)).
- The source register: seven official sources with their version and link, the
  table that tells regulatory rules from management choices, the SREP paragraphs
  linked to the sheets, and the reuse terms. The seven entries are verified
  ([#11](https://github.com/danielep71/K-FUNDING-PLAN/issues/11)).
- The EBA map: each row of the funding plan templates has its item in the model,
  with sign, unit and annual rule, or the reason why the model does not cover
  it. Each loan, deposit and debt instrument of the templates is an item of its
  own, with default aggregates and nine issuance channels, and the guide lists
  the inputs that the templates do not hold.
  **Repository integrity** fails on a missing, repeated or unknown code, and
  `python tools/check_eba_map.py --annex FILE` compares the map with the
  official file ([#44](https://github.com/danielep71/K-FUNDING-PLAN/issues/44)).
- The contract of the monthly balance projection, `CALC-02`: how each item moves
  from one month to the next, the balance and reserve checks with their
  tolerances and outcomes, the loss allowance of the loans, the reserve
  securities by class of asset, and the cash flow mode, which says whether the
  cash of the result enters the reserve. No code implements it yet ([#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37)).
- A traceability row can hold a rule that no source states, as an identity or a
  management choice ([#37](https://github.com/danielep71/K-FUNDING-PLAN/issues/37)).

### Changed

- The rules for closing an issue: a fixed first line for its Resolution, stale
  notes, public text and dependent issues.
- The README, its banner and the social preview describe this project, and say
  that the workbook and its calculations are not in the repository yet
  ([#4](https://github.com/danielep71/K-FUNDING-PLAN/issues/4)).
- The optional traffic collection stays and is enabled, and the traffic badges
  of the README show its data
  ([#2](https://github.com/danielep71/K-FUNDING-PLAN/issues/2)).
- The certification record asks for `NOT RUN` with the reason when the CodeQL
  analysis was skipped, as on a private repository, never `None`
  ([#5](https://github.com/danielep71/K-FUNDING-PLAN/issues/5)).
- The guides state the supported host, Microsoft 365 Excel desktop on Windows,
  64-bit, and that no macro starts a program, creates a shell object or calls a
  Windows API
  ([#8](https://github.com/danielep71/K-FUNDING-PLAN/issues/8)).
- The methodology guides list each entry that only shows a format, with the
  issue that replaces it, and no longer present an example as a supported
  feature or a decision
  ([#6](https://github.com/danielep71/K-FUNDING-PLAN/issues/6)).
- The contribution, security, pull request and distribution guides match this
  project: task pull requests are squashed, commit subjects carry no type
  prefix, the synthetic-data rules name balance sheet, funding and liquidity
  data, and the distribution review has tested search patterns. The license
  stays MPL-2.0 ([#7](https://github.com/danielep71/K-FUNDING-PLAN/issues/7)).
- The history scan of the distribution review also covers pull request
  branches, milestones, the wiki and workflow artifacts, with patterns for bank
  identifiers, machine names, private addresses and home folders. The decision
  to stay public is recorded
  ([#31](https://github.com/danielep71/K-FUNDING-PLAN/issues/31)).

### Fixed

- **Closing keywords** skips a closed pull request: editing one whose branch
  was deleted no longer leaves a failed check on it
  ([#28](https://github.com/danielep71/K-FUNDING-PLAN/issues/28)).
- **OpenSSF Scorecard** reads a clone instead of the source archive, which
  leaves out `.github`, so its checks see the workflows and the Dependabot
  configuration. The security policy links the private reporting form
  ([#55](https://github.com/danielep71/K-FUNDING-PLAN/issues/55)).

### Security

- The CodeQL Action is pinned to v4.39.7, which fixes the advisory
  [GHSA-r4rr-x8p7-qv2x](https://github.com/github/codeql-action/security/advisories/GHSA-r4rr-x8p7-qv2x).
  No workflow here used the inputs that it concerns
  ([#63](https://github.com/danielep71/K-FUNDING-PLAN/issues/63)).

### Validation

- The test harness and its example suite ran in Excel on the supported host on
  2026-12-28, at commit `1e8d8c9`: `excel-run: PASS`, `Binding: VERIFIED`. The
  relation tests were imported but not run
  ([report](https://github.com/danielep71/K-FUNDING-PLAN/issues/65#issuecomment-8156766661)).

### Known limitations

- No code calculates a funding plan: the balance projection and the EBA map are
  documents, and the calculation contracts of the core engine are still to be
  written ([#13](https://github.com/danielep71/K-FUNDING-PLAN/issues/13)).
- The entries marked *Illustrative* in the methodology guides, the test cases
  and the example suite only show a format. The
  [methodology index](docs/methodology/README.md#filling-in-the-guides) names
  the issue that replaces each one.
- The VBA in the repository is the test harness and its examples: no
  calculation of a funding plan has been run in Excel.
- The effect of the Scorecard change shows only after its first run on `main`.

[Unreleased]: https://github.com/danielep71/K-FUNDING-PLAN/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/danielep71/K-FUNDING-PLAN/releases/tag/v0.1.0
