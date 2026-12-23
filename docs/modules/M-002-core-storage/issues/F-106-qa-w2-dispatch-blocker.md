# BLOCKER — M-002/F-106 validators refused: shared worktree never clean (validation candidate gate)

**Status: open** — recorded 2026-12-23 by software-project-manager (claim tab-c4754c8b81f91e52, attempt 3).

Stage blocked: `engineering-qa-engineer-wave-2` (current-stage), plus ready `utility-security-auditor-review` and `engineering-code-reviewer`.

## Verbatim admission refusal (validator dispatch)

QA wave-2 (attempts 5, 6, 7, 8) and code-reviewer (attempt 5) children failed immediately on dispatch with:

> The claim worktree holds no clean committed validation candidate, so no validator is dispatched. The engine commits the lane's declared delivery when its producing stage records Pass; that record's validation_candidate names the changed paths outside the delivery and the seat that owns them. software-project-manager routes them to that seat, which declares them as this lane's source or reverts them, then records that stage Pass again.

The security-auditor dispatch (batch item `sec-review`) was refused before a child existed:

> LLM.ToolFailure: [WRITE_SCOPE_DENIED] write_scope lists `docs/modules/M-002-core-storage/_features/F-106-suite-storage-v9/security/`, which @security-auditor's role grant does not cover, so this dispatch cannot hand it to that seat. Seats that can write them: general, backend-developer, frontend-developer. Exit: remove that entry from write_scope and send the rest, or dispatch the work on it to a seat named above. No child was created.

## What was tried

- Re-took the claim (attempt 3, tab-c4754c8b81f91e52).
- Write-lease conflicts on the 44-file TRI-1797929801218-4563 scope (M-032 / M-022-F-123 / M-010-F-105 contracts) cleared later; dispatch then reached the validation-candidate gate.
- Re-recorded `engineering-backend-developer-wave-1` Pass with `sdlc_stage_done` at 05:53:02Z while app/tests was clean → response `validation_candidate: {revision: 6d6eb078b0b640c8103d1e93aff3bb08f391a426, lane: M-002/F-106}`, next_dispatch ready level = `[qa-engineer-wave-2, security-auditor-review, code-reviewer]` (task-batch, join any). State committed in `26aeea6b3`.
- Dispatched the 3-stage batch: qa-engineer (#319, attempt 8) and code-reviewer (#320, attempt 5) were claimed and immediately failed with the admission refusal above; security-auditor item refused with WRITE_SCOPE_DENIED.
- Tried to clear the shared worktree with a `chore(P9)` commit; the commit-capture gate refused staging 4 paths actively written by parallel sessions (`services/agent-orchestrator/app/export/__init__.py`, `.../export/document.py`, `.../export/markdown.py` — agent-2143 backend-developer, 35–77s old; `docs/modules/M-034-model-router/design/00-design-plan.md` — agent-2063 solution-designer, 2m old).
- Asked M-011/F-107 PM (`ses_ddd037...`, msg_2a166437f001l1e0rHDIvQYBEz) about `app/generator/scenario.py`: reply `msg_2a166b500001cnjGxQSF6zlXGa` — F-107 in-flight edit, "Do not commit it". F-107 later committed scenario.py and coverage.py.

Root cause: the validation-candidate admission gate requires the whole shared worktree to be clean at validator claim time; with ~10 concurrent P9 lanes in one shared worktree it is continuously dirty (same blocker noted for F-105/F-117/F-127 in `docs/JOURNAL.md:221`).

## Exact holders at record time (git status --porcelain)

- `services/agent-orchestrator/app/export/__init__.py`, `.../export/document.py`, `.../export/markdown.py` — agent-2143 backend-developer (in-flight).
- `docs/modules/M-034-model-router/design/00-design-plan.md` — agent-2063 solution-designer (in-flight).
- `docs/intel/_meta.json`, `docs/intel/_run-claim.json`, `docs/intel/_intake/outcomes/OUT-*.json` (7 untracked), and `_state.md` files of M-016-F-120, M-021-F-122, M-028-F-125, M-029-F-126, M-033, M-034.

## Contract / state snapshot

- `tct_595094ee` (PM) running; `tct_f8142570` (qa-wave-2) `[failed] r8`; `tct_4ce26169` (security-review) `[draft] r4` (revised, ready to re-dispatch without a write_scope entry); `tct_35b5d1fb` (code-reviewer) `[failed] r4`.
- F-106 declared source/test paths are clean vs HEAD; candidate `6d6eb078b` is the recorded validation candidate.
- Still missing: `qa/07-qa-report-w2.md`, canonical `security/06-security-review.md` (only pre-rework archive copy at `.archive/2026-12-23T01-57-28Z/security/06-security-review.md`, rev 913082837), `evidence-audit/09-evidence-audit-report.md`. Release not reached; JOURNAL not appended.

## Next action

1. Catch a clean shared-worktree window (`git status --porcelain` empty): re-record `engineering-backend-developer-wave-1` Pass via `sdlc_stage_done` (refreshes the validation candidate), then dispatch the ready level in one batch (join any): qa-engineer (qa/07-qa-report-w2.md), code-reviewer (reviewer/08-review-report.md), security-auditor (output_artifact `security/06-security-review.md`, NO `write_scope` entry — its role grant rejects that path; if it still cannot write there, use backend-developer/general per the refusal exit).
2. QA wave-2 owns: green gate on HEAD, CRLF normalisation of `_git_blob_sha1` (`tests/test/test_suite_migration_v10.py:372-375`), oracle tests for corrupt-row `ValueError` rollback and explicit `suite_id` trim (module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` append is outside the QA dispatch scope — needs a separate dispatch or the owning seat).
3. Record each Pass via `sdlc_stage_done` (then `utility-evidence-auditor`), release → `current-stage=released`, append `docs/JOURNAL.md`.
