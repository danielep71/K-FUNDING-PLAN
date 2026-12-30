# 📚 Sources

Every rule in the [calculation contracts](CALCULATION_CONTRACTS.md) cites an
entry of this register by its identifier and a locator, such as an article,
paragraph, table or template cell. A rule without a verified source is a
documented assumption, and its contract says so.

## Register

| ID | Title | Issuer | Version or date | Locator | Local copy | SHA-256 of the copy | Status | Verified by | Verified on |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| *Illustrative:* `SRC-01` | Example regulation | Example authority | 2026-01-01 | Official publication reference or URL | — | — | `unverified` | — | — |
| `SRC-02` | Delegated Regulation (EU) 2015/61, liquidity coverage requirement | European Commission | Consolidated text of 2022-07-08, with the changes of Delegated Regulations (EU) 2018/1620 and (EU) 2022/786 | [EUR-Lex, CELEX 02015R0061-20220708](https://eur-lex.europa.eu/eli/reg_del/2015/61/2022-07-08) | — | — | `verified` | Me | 2026-12-23 |
| `SRC-03` | EBA/GL/2019/05, guidelines on harmonised definitions and templates for funding plans | EBA | 2019-12-09, applies from 2020-12-31; English file of 2020-05-12 | [Guidelines, PDF](https://www.eba.europa.eu/sites/default/files/document_library/Regulation%20and%20Policy/Supervisory%20Reporting/Updated%20Guidelines%20on%20harmonised%20definitions%20and%20templates%20for%20funding%20plans%20of%20credit%20institutions/Guidelines%20Translations/883631/GL%20Funding%20Plans_COR_EN_v2.pdf) | — | — | `verified` | Me | 2026-12-23 |
| `SRC-04` | EBA/GL/2019/05, Annex I, instructions | EBA | Version 2, amended on 2020-03-23 | [Annex I, PDF](https://www.eba.europa.eu/sites/default/files/document_library/Regulation%20and%20Policy/Supervisory%20Reporting/Updated%20Guidelines%20on%20harmonised%20definitions%20and%20templates%20for%20funding%20plans%20of%20credit%20institutions/GL%20Funding%20Plans%20_%20Annex%201_%20Draft%20Instruction.pdf) | — | — | `verified` | Me | 2026-12-23 |
| `SRC-05` | EBA/GL/2019/05, Annex II, templates | EBA | Published on 2019-12-09; the version without tracked changes, last modified on 2020-03-06 | [Annex II, XLSX](https://www.eba.europa.eu/sites/default/files/document_library//880680/GL%20Funding%20Plans%20_Annex%202_%20Draft%20templates%20cv.xlsx) | — | — | `verified` | Me | 2026-12-24 |
| `SRC-06` | EBA/GL/2018/04, guidelines on institutions' stress testing | EBA | 2018-07-19, applies from 2019-01-01 | [Final report, PDF](https://www.eba.europa.eu/documents/10180/2282644/2b604bc8-fd08-4b17-ac4a-cdd5e662b802/Guidelines%20on%20institutions%20stress%20testing%20%28EBA-GL-2018-04%29.pdf) | — | — | `verified` | Me | 2026-12-23 |
| `SRC-07` | EBA/GL/2022/03, guidelines on the supervisory review and evaluation process (SREP) | EBA | 2022-03-18, applies from 2023-01-01 and is repealed from 2027-01-01 | [Final report, PDF](https://www.eba.europa.eu/sites/default/files/document_library/Publications/Guidelines/2022/EBA-GL-2022-03%20Revised%20SREP%20Guidelines/1028500/Final%20Report%20on%20Guidelines%20on%20common%20procedures%20and%20methodologies%20for%20SREP%20and%20supervisory%20stress%20testing.pdf) | — | — | `verified` | Me | 2026-12-23 |
| `SRC-08` | EBA/GL/2026/06, revised guidelines on the SREP | EBA | 2026-06-26, applies from 2027-01-01 | [Final report, PDF](https://www.eba.europa.eu/sites/default/files/2026-06/fd5fbfa1-2efb-4122-8e91-4831469d8150/Final%20Report%20on%20revised%20SREP%20and%20supervisory%20stress%20testing%20Guidelines.pdf) | — | — | `verified` | Me | 2026-12-23 |
| `SRC-09` | Regulation (EU) No 575/2013 on prudential requirements for credit institutions (CRR), stable funding and eligible liabilities | European Parliament and Council | Consolidated text of 2026-01-01 | [EUR-Lex, CELEX 02013R0575-20260101](https://eur-lex.europa.eu/eli/reg/2013/575/2026-01-01) | — | — | `unverified` | — | — |

- **ID:** `SRC-` followed by a number, never reused. An independent
  implementation used to compute reference values, such as another author's
  tool, is registered too, with an `IMPL-` ID
  ([test cases](TEST_CASES.md#reference-classes)).
- **Version or date:** the consolidated version, publication or application
  date that the workbook implements.
- **Locator:** where the issuer publishes it, precise enough to find the same
  version again.
- **Status:** `unverified`, `verified`, or `superseded by SRC-NN`.

## Text check of the entries

On 2026-12-23 each paragraph below was compared with the file its issuer
publishes, as step 4 of [verifying an entry](#verifying-an-entry) asks, and I
confirmed the entries. On 2026-12-24 every template, column code, row code and
label of `SRC-05` was compared with the [EBA map](EBA_MAP.md) by
`python tools/check_eba_map.py --annex FILE`. I confirmed that entry on the
same day, with the SHA-256 of both annexes and the added paragraphs of
`SRC-04`. Confirming a source does not approve how a rule reads it.

| Source | Paragraphs compared | Applicability | SHA-256 of the file read |
| --- | --- | --- | --- |
| `SRC-02` | Articles 4, 22, 25, 28 and 31a; on 2026-12-24 also Article 27(1)–(2); on 2026-12-29 also Articles 24(1) and 31(1)–(8); on 2026-12-30 also Articles 7(2)–(3), 9, 10(1)(a)–(b), 17, 21, 30, 32 and 33 and Annexes I and II, still to be confirmed | Credit institutions. The latest consolidated text on that date | — (web page) |
| `SRC-03` | §§5–20 | Credit institutions that report a funding plan. Yearly, by 15 March, at 31 December of the year before | `86ea13607edaa56d424c3a72b0bbbf647472fe1d631b4616b247bf235fa06323` |
| `SRC-04` | §§1–14 and 45–49; on 2026-12-24 also §§22–44, for the EBA map | As `SRC-03` | `5f09d7c387b05f2b89fc234afdfdfed85215cf866aa34b1de3436706682660b3` |
| `SRC-05` | All templates, with their row and column codes and labels | As `SRC-03` | `315e213694a2742c647453bf4df2b9254b6b4319503939877e66e4e2f01cebf9` |
| `SRC-06` | §§87–95 and 149–169 | Institutions, for their own stress testing | `1fd3906b7efa55da6359e999eda52cb1aa2321e5f812393e7a61c60944cfc209` |
| `SRC-07` | §§14–15, 477 and 497–503 | Competent authorities, for assessments until 2026-12-31 | `b81c2b58595d0339332e93eb97122e2096ab8ea8112a01cf9c22bc0b3142c960` |
| `SRC-08` | §§10–11, 392 and 415–421 | Competent authorities, for assessments from 2027-01-01. §10 sets later dates for some provisions, none of them cited here | `5d6a789dcf32f3ec7db69e5af27a17180cd0b48bf23bdafe2cd8cd65f1f21804` |
| `SRC-09` | Articles 72c(1)–(3), 428b, 428i to 428q, 428ad and 428ah; compared on 2026-12-30 and still to be confirmed | Institutions subject to the NSFR. Whether a later consolidated text exists is still to be checked, because EUR-Lex did not answer on that day | — (web page) |

- The SREP guidelines address the authorities, not the bank: they say what a
  supervisor looks at in a funding plan, not how to calculate one.
- The EBA plans to revise the funding plan guidelines and to cut part of their
  data points. No date was found on 2026-12-23. A new version gets its own
  entry.
- The paragraphs marked *still to be confirmed* were compared with the text, and
  their confirmation is still missing.
- Another rule that claims a regulatory basis, for example on own funds or the
  target of the MREL, needs its own entry in the change that writes it.

## Regulatory rules and management choices

| Item | Basis | Source |
| --- | --- | --- |
| Outflow rate of a repo that matures within 30 calendar days: 0% to 100% by the quality of its collateral, and 100% when the collateral is not a liquid asset | Rule | `SRC-02`, Article 28(3), first subparagraph |
| 0% when the counterparty is the domestic central bank; at most 25% when it is an eligible counterparty | Rule | `SRC-02`, Article 28(3), second and third subparagraphs, and 28(8)–(9) |
| 100% for the liabilities due within 30 calendar days that no other article covers, such as an unsecured interbank or institutional loan | Rule; which article covers a contract is to be checked for each contract | `SRC-02`, Article 31a(1) |
| 25% for an operational deposit, and 5% for its part covered by a deposit guarantee scheme | Rule; that a deposit is operational is to be shown for each relationship | `SRC-02`, Article 27(1)(a) and (2) |
| 5% for the guaranteed part of a retail deposit in an established relationship or a transactional account, and 10% for the rest, with higher rates for some deposits | Rule; the relationship or the account is to be shown | `SRC-02`, Articles 24(1) and 25 |
| 40% for a deposit of a non-financial customer or a public body, and 20% when the guarantee covers it | Rule, for a deposit that is not operational | `SRC-02`, Article 28(1) |
| Outflow of an undrawn committed credit line: a percentage of the amount that can be drawn within 30 calendar days, by type of line and customer, such as 5% for a retail credit line and 10% for one of a company | Rule; the type of each line is to be checked | `SRC-02`, Article 31(2)–(8) |
| Buybacks and cancellations count with the maturities of a debt security, a retained issuance is a memo item, and an instrument that changes category leaves one row and enters another | Instructions of the EBA templates, for the annual tables | `SRC-04`, §§46–49 |
| LCR of at least 100% | Rule for the regulatory ratio. The warning levels of the workbook are management choices | `SRC-02`, Article 4(2) |
| Assets of the liquidity buffer at market value after a haircut, with at least 60% of level 1, 30% of level 1 without covered bonds, and at most 15% of level 2B | Rule. The unwind of the secured transactions due within 30 days is left out, and the contract says so | `SRC-02`, Articles 9 and 17 and Annex I |
| Inflows counted up to 75% of the outflows | Rule. The cap is an input, because some banks have an exemption | `SRC-02`, Article 33 |
| NSFR as available over required stable funding, with a factor for each item | Rule for the ratio. One average factor for each item is a management choice | `SRC-09`, Articles 428b, 428i and 428p |
| Funding and collateral of an action by residual maturity: under 6 months, from 6 to 12, and 12 or more | Rule | `SRC-09`, Articles 428k to 428o, 428p(4), 428ad and 428ah |
| Debt counted as eligible while its residual maturity is one year or more | Rule for the eligible liabilities. The target of the MREL is an input | `SRC-09`, Article 72c(1) |
| Within 30 days read as the next month of the plan | Management choice: the regulation counts 30 calendar days | [Decision](CALCULATION_CONTRACTS.md#decisions) |
| An idiosyncratic scenario, a market-wide one and a combination of the two | Guideline. The severity and the length of each scenario are management choices | `SRC-06`, §154 |
| Horizons from overnight to at least 12 months, with a separate intraday test | Guideline. The 36 months of the engine are a management choice; the EBA templates ask for three years, and one year for the LCR and the pricing | `SRC-06`, §155; `SRC-04`, §8 |
| Net cash flows with their lowest cumulative point, and the survival horizon before and after the actions | Guideline | `SRC-06`, §§159 and 160(c) |
| Reverse test on the target reserve | Management choice, narrower than the guideline, which starts from an unviable business model | `SRC-06`, §§87–90 and 95 |
| Limits, warnings, weights, run-off and renewal rates, shocks, haircuts, concentration measures, and the form of the opinion | Management choice | — |

A management choice is never presented as a regulatory coefficient.

## SREP paragraphs and sheets

The sheets are those of the prototype;
[#15](https://github.com/danielep71/K-FUNDING-PLAN/issues/15) fixes their final
names. A sheet gives evidence for a paragraph; it does not show that the
criterion is met.

| 2022, `SRC-07` | 2026, `SRC-08` | Criterion | Sheets | Outside the workbook |
| --- | --- | --- | --- | --- |
| §477 | §392 | Expected change in funding risk and feasibility of the plan. The 2026 text names back-testing and alternative scenarios | Rischi, Scenari, Backtest | — |
| §497 | §415 | Feasibility of the emergency actions, their amount and time | Azioni, Ladder | Operational tests, such as pledging collateral |
| §498 | §416 | Governance of the contingency plan | Azioni | Escalation, communication and continuity procedures |
| §499(a) | §417(a) | Robustness under adverse scenarios. The 2026 text asks for alternative scenarios | Scenari, Flussi, Reverse, Cruscotto | — |
| §499(b)–(c) | §417(b)–(c) | Change in the funding profile | Capacita, Rischi, Margine | — |
| §499(d) | §417(d) | Market activity planned by all institutions | Mercato, Capacita | The aggregated view is the supervisor's |
| §499(e) | §417(e) | Consistency with strategy, business model and risk appetite | Piano, Cruscotto, Valutazione | The strategic plan |
| §500(a) | §418(a) | Awareness of weaknesses | Parere | — |
| §500(b) | §418(b) | Significant markets and funding dimensions | Capacita, Mercato | The policy |
| §500(c)–(d) | §418(c)–(d) | Speed of the change of profile, and alternative strategies | Azioni, Parere | Management procedures |
| §501 | §419 | Documentation and use in daily decisions | Parere, START.HERE | Minutes and approvals |
| §502 | §420 | Reconciliation with the funding plan template | Raccordo, Controlli and the EBA sheets of [#46](https://github.com/danielep71/K-FUNDING-PLAN/issues/46) | The data sent to the authority |
| §503(a) | §421(a) | Updates to management | Cruscotto, Valutazione | Actual reports |
| §503(b) | §421(b) | Fall-back measures | Azioni, Parere | — |
| §503(c) | §421(c) | Review when actual funding differs. Only the 2026 text names back-testing | Backtest | Actual issuances |

## Local copies

A copy of a source, such as a regulation, a reporting template or the
issuer's own validation rules, is stored byte for byte under
`docs/methodology/sources/`. Git neither normalizes those files nor reports
a white-space error in them, and editors leave them unchanged. A `README.md`
in that directory, by convention, is ordinary documentation that Git and
editors treat as text; the register stays here.

- Name each copy `<ID>_<short-title>.<extension>`, for example
  `SRC-01_example-regulation.pdf`.
- Record its SHA-256 in the register (`sha256sum`, or `certutil -hashfile
  FILE SHA256` on Windows).
- Store a copy only if its terms allow redistribution: the copy goes with
  every clone of the repository.

### Reuse terms

Read on 2026-12-23. No copy is stored: the links lead to the issuer, and the
hashes above identify the files that were read.

| Issuer | Terms |
| --- | --- |
| EBA | Its [legal notice](https://www.eba.europa.eu/legal-notice) authorises the reproduction of its material when the source is acknowledged, save where otherwise stated. The logo and third-party material are excluded |
| EUR-Lex | Its [legal notice](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html) puts the consolidated texts under CC BY 4.0: acknowledge the source and indicate the changes |

A copy or an extract keeps its issuer's terms, not the licence of this
repository, and names its source.

## Verifying an entry

1. Open the source from the issuer's own publication, not from a copy.
2. Confirm the version or date, and that it applies on the reporting dates
   the workbook supports.
3. If there is a local copy, recompute its SHA-256 and compare it with the
   register.
4. Check each locator that a calculation contract cites against the text.
5. Set the status to `verified`, with your name and the date.

When a source is replaced, keep its row, set it to `superseded by` the new
entry, and update every contract that cites it in the same change.

## Decisions

| Date | Decision | Reason | Issue |
| --- | --- | --- | --- |
| 2026-12-23 | The SREP table shows both the 2022 and the 2026 guidelines. From 2027-01-01 the 2026 text is the reference | The plan starts in 2027, when the 2022 text is repealed | [#11](https://github.com/danielep71/K-FUNDING-PLAN/issues/11) |
| 2026-12-23 | No local copy is stored | The links and hashes are enough to find the same version again, and large files stay out of every clone | [#11](https://github.com/danielep71/K-FUNDING-PLAN/issues/11) |
