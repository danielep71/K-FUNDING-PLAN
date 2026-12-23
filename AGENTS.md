# Repository instructions

## Documentation voice

- Write my decisions and responsibilities in first person: “I”, “me”, and “my”.
- Do not describe me in third person as “the maintainer” or “the owner”.
- Address instructions for contributors and template users directly to the reader.
- These rules also apply to issue and pull request text and comments written on my behalf: do not call me "the owner", "the user" or by name there; use direct, impersonal or first-person wording.

## Repository scope

- Describe this repository's current files, configuration, and behavior.
- Do not insert references to other repositories, copied-from history, unrelated projects, or conversation context into operational documentation.
- Make reusable guidance self-contained, so that it stays accurate in every repository that holds a copy of it.
- Keep necessary platform/dependency documentation links and third-party license notices. Put licensing attribution in dedicated license files, not operational guides.
- Do not invent project history, capabilities, or dependencies.

## Branch names

Use descriptive prefixes such as `docs/`, `fix/`, `feat/`, or `chore/`. Do not use `codex/` or `claude/`.

## Commit authorship

Author every commit as me, not under an assistant's identity. Before committing, set the repository's Git `user.name` and `user.email` to the name and GitHub noreply address (`<id>+<login>@users.noreply.github.com`) that my own commits in this repository use. Do not add a `Co-Authored-By` trailer that credits an assistant. Never rewrite existing history to change authors.

## Audience separation

Keep editorial rules, assistant instructions, branch-naming preferences, and collaboration conventions in this file. Reader-facing documentation must explain the repository and its usage, not our writing process. Apply the requested voice naturally; do not explain that prose is written “in my voice”.

## Review findings

When a review of this repository finds something to fix, record each finding, or each group of findings that one change will fix, as an issue before or instead of fixing it silently. Every such issue must meet the [triage rules](docs/repo_governance/ISSUE_LABELS.md#triage-rules) of **Issue triage**. Give it the type labels that fit and the open milestone with the earliest due date, except that, once the candidate of a release is frozen, a finding that is not the fix of a failed release gate goes to the next milestone, as the [release records](RELEASING.md#release-records) do. Write its dates as the `- Start date:` and `- Target end date:` lines of that guide.

Describe the finding with its file and line, the evidence, why it matters, and the proposed fix, so the issue can be resolved without the review that found it.

## Proactive suggestions

Offer these without waiting for me to ask:

- **Integration into the default branch.** Say when it is a good moment, with a one-line reason: every issue of the release's milestone is closed, the checks are green on the final head, the [final-head review](docs/repo_governance/PULL_REQUESTS.md#-final-head-review) covers that head, and the changelog section is dated. When something is missing, say what. An early integration, for a file that GitHub reads only from the default branch, needs only the checks and the review. Never merge without my explicit go-ahead.
- **Context compaction.** Say when it is a good moment: after a merge, at the end of an issue, before a change of topic, or when the context is nearly full. Propose the full command, ready to paste, with what to keep (repository state, open issues and pull requests, version, decisions, conventions, next step) and what to drop (drafts, resolved conflicts, command output, closed explorations). Base it on the current session.
- **Model for an issue.** Analyse each new issue before implementing it, and suggest the model that suits it, with a one-line reason.
- **Model for the session.** Choose the model of delegated agents without asking. When another model would suit the main session better, ask me one short question with the model and the reason; I make the change.

## Closing issues

Close an issue only as [Closing issues](docs/repo_governance/ISSUE_LABELS.md#-closing-issues) says. Apply the same steps when you find an issue closed without its Resolution.

## Domain defaults

This repository holds the starting point for an Excel VBA workbook that builds a 36-month bank funding plan under stress: the liquidity reserve, the LCR, the NSFR and the emergency funding actions. The [README](README.md) says what exists so far. Excel workbooks, exported VBA source, regulatory source copies under `docs/methodology/sources/`, the P1 definition for confirmed calculation bugs, the `traffic-history` branch, and related reserved paths are intended defaults. Do not report them as leftovers from another project.

The repository is licensed under MPL-2.0 through the root `LICENSE` unless that file says otherwise. Keep `docs/licenses/` for the files listed in its third-party notice.

## Reusable defaults

Preserve useful policies and assumptions for file types, tooling, and reserved paths even when this repository does not use them yet. Adapt project-specific names and historical references without stripping reusable capabilities. Describe reserved paths as conventions, not as files or directories that already exist.
