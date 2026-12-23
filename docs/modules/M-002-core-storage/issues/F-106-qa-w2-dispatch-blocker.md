# BLOCKER — M-002/F-106 QA wave-2 dispatch refused (dirty worktree / validation candidate)

**Status: open** — recorded 2026-12-23 by software-project-manager (claim tab-c4754c8b81f91e52, attempt 3).

Stage blocked: `engineering-qa-engineer-wave-2` (current-stage; contract `tct_f8142570-1e3d-41d2-9186-3323fccfdcc4`, now `[draft] r6` after a PM budget revise).

## History (this session)

1. Earlier in the session the ready QA wave-2 contract was refused 3 times by the dispatch write-lease gate with 240s waits (the F-106 stage contract inherits TRI-1797929801218-4563's 44-file `candidate_files` write scope, held then by live sibling P9 contracts: `tct_42a58b33` M-032 backend-dev on `app/generator/api_test.py`; `tct_52b6328d` M-022/F-123 qa-w1 and `tct_7c61b0d1` M-010/F-105 qa-w1 on `app/agents/test_architect.py`).
2. The lease conflict later cleared and the dispatch was accepted (`ready>claimed`, child `ses_88d71687f0c9575de1eb33c2e82f0c6b9de5e85b09b84072429416cdf0866fa0`, contract `tct_f8142570` r5). The child failed immediately (attempt 5, #283) with, verbatim:

> The claim worktree holds no clean committed validation candidate, so no validator is dispatched. The engine commits the lane's declared delivery when its producing stage records Pass; that record's validation_candidate names the changed paths outside the delivery and the seat that owns them. software-project-manager routes them to that seat, which declares them as this lane's source or reverts them, then records that stage Pass again.

## Exact holders of the dirty app/tests paths (at record time)

- `services/agent-orchestrator/app/generator/scenario.py` — F-107's in-flight backend-dev wave-1 edit (M-011/F-107; worker agent-2037, leader `ses_ddd037749a2b3e5d43c48af32d9bbff62515c4d46d057d67c74b782084d64f6a`). Leader reply `msg_2a166b500001cnjGxQSF6zlXGa`: "not yet coherent/committable. Do not commit it... I will commit F-107 paths by pathspec once the dev wave settles."
- `services/agent-orchestrator/app/generator/coverage.py` — same F-107 in-flight backend-dev wave-1 edit.
- Also dirty outside app/tests at snapshot time: `docs/intel/_run-claim.json`, several module `_state.md` files, `docs/intel/_intake/outcomes/OUT-*.json`.

The commit-capture gate refuses staging these paths (another live session's recent writes), so this lane cannot clear the worktree itself.

## State at record time

- `current-stage: engineering-qa-engineer-wave-2`; queue: `qa-engineer-wave-2`, `security-auditor-review`, `code-reviewer`, `evidence-auditor`.
- Contract `tct_f8142570-1e3d-41d2-9186-3323fccfdcc4` is `[draft] r6` (revised budget by PM after the failed attempt); it needs to be finalized to `ready` and dispatched once `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` is empty.
- F-106 declared source/test paths are clean vs HEAD (`0d3ca18b1` + `67391f2aa` round-2 rework in tree).
- Missing artifacts: `qa/07-qa-report-w2.md`; `security/06-security-review.md` (only pre-rework archive copy at `.archive/2026-12-23T01-57-28Z/security/06-security-review.md`, rev 913082837); `evidence-audit/09-evidence-audit-report.md`.
- Pending QA wave-2 work: green gate on HEAD, CRLF normalisation of `_git_blob_sha1` (`tests/test/test_suite_migration_v10.py:372-375`), append AC-20..AC-26 rows to `docs/modules/M-002-core-storage/qa/acceptance-map.json`, oracle tests for corrupt-row `ValueError` rollback and explicit `suite_id` trim.
- Code-reviewer artifact `reviewer/08-review-report.md` has Pass re-confirmed at `de724efc3`; its r3 contract `tct_35b5d1fb` is `[failed]` and HEAD advanced.

## Next action

1. Wait until `M-011/F-107` commits `generator/scenario.py` and `generator/coverage.py` (or the operator clears the worktree) so `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` is empty.
2. Finalize `tct_f8142570` to `ready` and dispatch `qa-engineer` immediately (the write-lease conflict can reappear when sibling contracts are running).
3. Record QA wave-2 Pass, then dispatch `security-auditor` review (rewrite canonical `security/06-security-review.md`), re-confirm/record `code-reviewer`, dispatch `utility-evidence-auditor`, then release and append `docs/JOURNAL.md`.
