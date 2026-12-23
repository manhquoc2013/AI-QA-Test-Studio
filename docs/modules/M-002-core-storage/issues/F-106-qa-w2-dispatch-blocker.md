# BLOCKER — M-002/F-106 QA wave-2 dispatch refused (shared write-scope lease conflict)

**Status: open** — recorded 2026-12-23 by software-project-manager (claim tab-c4754c8b81f91e52, attempt 3).

Stage blocked: `engineering-qa-engineer-wave-2` (current-stage; ready contract `tct_f8142570-1e3d-41d2-9186-3323fccfdcc4` r5).

## Refusal (verbatim, 3 dispatches)

Attempt 1 — `services/agent-orchestrator/app/generator/api_test.py` held by live contract `tct_42a58b33-508f-4eb9-97e3-3f9a2f19f698` (M-032 backend-developer wave-1):

> Write-scope conflict: `services/agent-orchestrator/app/generator/api_test.py` is held by live contract tct_42a58b33-508f-4eb9-97e3-3f9a2f19f698 (session ses_6c7f529e1922b62aa677f4379ce3d616f369674d0570895553c2486c967b51fd), still held after this dispatch waited 240s for it (budget.taskWriteLeaseWaitSeconds). Two writers must never share a live path scope: wait for that session to settle (task-join, or task wait on it when it is yours), cancel it, or re-scope this task (write_scope or output_artifact).

Attempts 2 and 3 — `services/agent-orchestrator/app/agents/test_architect.py` held by `tct_52b6328d-4eb6-420b-8d7c-df43f4e350a9` (M-022/F-123 QA wave-1) and then `tct_7c61b0d1-5d6f-4431-a879-20d52d902fdc` (M-010/F-105 QA wave-1), same refusal text (240s wait each).

## Cause

Every P9 stage contract minted from `docs/intel/_intake/TRI-1797929801218-4563.json` carries the triage record's 44-file `candidate_files` write scope (a narrow task `write_scope` does not narrow it). The conflicting paths are outside this lane's task write scope, so re-scoping the task cannot clear it; the ready QA wave-2 contract can only dispatch in a gap between the sibling P9 lanes' live contracts.

## State at record time

- `current-stage: engineering-qa-engineer-wave-2`; queue: `qa-engineer-wave-2`, `security-auditor-review`, `code-reviewer`, `evidence-auditor`.
- F-106 declared source/test paths clean vs HEAD (`0d3ca18b1` + `67391f2aa` rework in tree; `821160d80` adds unrelated `latest_case_runs`).
- Missing artifacts: `qa/07-qa-report-w2.md`; `security/06-security-review.md` (only pre-rework archive copy at `.archive/2026-12-23T01-57-28Z/security/06-security-review.md`, rev 913082837); `evidence-audit/09-evidence-audit-report.md`.
- Pending QA wave-2 work: green gate on HEAD, CRLF normalisation of `_git_blob_sha1` (`tests/test/test_suite_migration_v10.py:372-375`), append AC-20..AC-26 rows to `docs/modules/M-002-core-storage/qa/acceptance-map.json`, oracle tests for corrupt-row `ValueError` rollback and explicit `suite_id` trim.
- Code-reviewer artifact `reviewer/08-review-report.md` has Pass re-confirmed at `de724efc3`; its r3 contract `tct_35b5d1fb` is `[failed]` and HEAD advanced.

## Next action

1. Obtain a lease gap (let sibling P9 contracts settle, or narrow the triage-derived contract write scope), then dispatch `qa-engineer` on `tct_f8142570-1e3d-41d2-9186-3323fccfdcc4`.
2. Record QA wave-2 Pass, then dispatch `security-auditor` review (rewrite canonical `security/06-security-review.md`), re-confirm/record `code-reviewer`, dispatch `utility-evidence-auditor`, then release.
