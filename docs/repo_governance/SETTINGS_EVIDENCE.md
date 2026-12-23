# Repository settings evidence

- Checked: **2026-12-23T09:26:28Z** with `tools/setup_repository.py` (check)
- Destination: `danielep71/K-FUNDING-PLAN`; visibility: private (configured: any); default branch: `main`
- Result: **VERIFIED**
- Plan SHA-256: `26a689684b0767d82776c79577259b2d40b6f2639e547895f2f45e19c6b21f0b`

## General settings

| Setting | Configured | Observed |
| --- | --- | --- |
| `allow_merge_commit` | on | on |
| `allow_squash_merge` | on | on |
| `allow_rebase_merge` | on | on |
| `allow_auto_merge` | on | on |
| `allow_update_branch` | on | on |
| `delete_branch_on_merge` | on | on |
| `web_commit_signoff_required` | off | off |
| `has_issues` | on | on |
| `has_projects` | off | off |
| `has_wiki` | on | on |
| `has_discussions` | off | off |
| `has_downloads` | off | off |

## Security features

| Feature | Configured | Observed |
| --- | --- | --- |
| `private_vulnerability_reporting` | on | not applied (public repositories only) |
| `vulnerability_alerts` | on | on |
| `automated_security_fixes` | on | on |
| `secret_scanning` | on | not applied (public repositories only) |
| `secret_scanning_push_protection` | on | not applied (public repositories only) |

## Actions settings

| Setting | Configured | Observed |
| --- | --- | --- |
| `sha_pinning_required` | on | on |
| `default_workflow_permissions` | read | read |
| `can_approve_pull_request_reviews` | off | off |
| `fork_pr_approval_policy` | all_external_contributors | not applied (public repositories only) |
| `retention_days` | 90 | 90 |

## Managed rulesets

| Ruleset | ID | Status |
| --- | --- | --- |
| Prevent release branch deletion | 30307355 | matches |
| Protect release tags | 30307358 | matches |
| Protect traffic history | 30307360 | matches |
| Protect release branches | 30307362 | matches |
| Protect main | 30307363 | matches |

## Other rules

- Unmanaged repository rulesets: none
- Inherited rulesets: none

Unmanaged settings are outside this record.
