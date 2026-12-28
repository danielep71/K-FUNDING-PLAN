# 🧭 Decisions

This log collects the decisions of lasting effect that shape this repository,
so that a later reader finds them in one place instead of searching closed
issues. It is an index, not a second copy: each row points to the guide, issue
or pull request that holds the reasoning, and that source stays the full
record. A choice that only touches one change stays in that change's issue or
pull request, as [ISSUE_LABELS.md](ISSUE_LABELS.md#-closing-issues) says.

## ➕ Add a decision

Add one row at the end of the table when a decision will still matter after
its pull request has merged: a policy, a rule that tools enforce, a design
choice that a contributor could undo by mistake, or a limit that someone will
ask about. Give it the next ID (`D004`, `D005`, and so on; never reuse one),
the date in ISO form, one sentence for the decision and one for what follows
from it, and the link to its source. To change a decision, add a new row that
names the one it replaces and write `Superseded by D0nn` in the consequence of
the old row; do not delete rows.

## 📜 Decisions

| ID | Date | Decision | Consequence | Source |
| --- | --- | --- | --- | --- |
| D001 | 2026-12-18 | The **Keep milestones issue-only** workflow runs on `pull_request`, never on `pull_request_target`, and keeps no exception to GitHub's default Actions policy. | A pull request from a fork or one that Dependabot opened has a read-only token, so its milestone is left to the daily scan. | [Why `pull_request`](MILESTONE_WORKFLOW.md#-why-pull_request) |
| D002 | 2026-12-18 | The check of the scheduled scan fails when the newest scheduled run is older than 72 hours or unsuccessful. | Three days tolerate a scheduled run that GitHub starts hours late and one dropped run, and still show a schedule that has stopped. | [Watching the schedule](MILESTONE_WORKFLOW.md#%EF%B8%8F-watching-the-schedule) |
| D003 | 2026-11-13 | The scheduled settings-drift check uses the job's read-only token and no administrator token. | It compares only what that token can read; the rest is checked with an administrator's token at each release closeout. | [Scheduled drift check](SETTINGS.md#scheduled-drift-check) |
| D004 | 2026-12-21 | The **Keep milestones issue-only** workflow accepts an HTTP 403 only on a run that the event predicts as read-only (a fork, or a sender or actor `dependabot[bot]`), matches no phrase of GitHub's answer, and still sends the change on such a run. | A new wording of the refusal does not fail the job and a Dependabot run whose token can write removes the milestone at once; another 403 on such a run is deferred, and the daily scan, which accepts no refusal, reports it. | [Choosing the refusal rule](MILESTONE_WORKFLOW.md#-choosing-the-refusal-rule) |
| D005 | 2026-12-23 | The optional traffic collection stays and is enabled; the README shows no traffic badge while the repository is private. | GitHub keeps traffic for 14 days, so a history started before the repository becomes public is already there on that day; the badges, which cannot read a private repository, are added then. | [#2](https://github.com/danielep71/K-FUNDING-PLAN/issues/2) |
| D006 | 2026-12-23 | The CodeQL analysis, the OpenSSF Scorecard analysis and the release attestations stay in the workflows and run because the repository is public; `CODE_SCANNING` and `RELEASE_ATTESTATIONS` stay unset. | No setting is needed. If the repository becomes private again, the workflows skip all three without failing, and a green run is then no evidence of an analysis or an attestation. | [#5](https://github.com/danielep71/K-FUNDING-PLAN/issues/5) |
| D007 | 2026-12-23 | The supported host is Microsoft 365 Excel desktop on Windows, 64-bit, and no macro starts a program, creates a shell object or calls a Windows API. | The register of native declarations stays empty, and evidence from another host does not count as a supported run. | [#8](https://github.com/danielep71/K-FUNDING-PLAN/issues/8) |
| D008 | 2026-12-23 | The original content of this repository stays under the Mozilla Public License 2.0. | `LICENSE` does not change, contributions come in under the same license, and the files of the third-party notice keep the license it states. | [#7](https://github.com/danielep71/K-FUNDING-PLAN/issues/7) |
| D009 | 2026-12-24 | The repository stays public, as it is since 2026-12-23, and holds only the method, synthetic data and its tooling. | Its whole history, issues and workflow logs are readable by anyone, and going back to private would not withdraw what was copied; the distribution review is repeated before each release. | [#31](https://github.com/danielep71/K-FUNDING-PLAN/issues/31) |
| D010 | 2026-12-25 | `.github`, `tests` and `tools` stay out of the Git archives and of the release source bundle, and OpenSSF Scorecard reads a clone (`file_mode: git`). | The bundle holds what a reader uses, not the repository's plumbing; the Scorecard checks on workflows, dependency updates and code scanning read the real files. A full checkout needs a clone. | [#55](https://github.com/danielep71/K-FUNDING-PLAN/issues/55) |
