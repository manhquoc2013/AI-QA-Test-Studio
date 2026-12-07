---
feature-id: M-002
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-07
---
# Review Report — M-002 Core Storage, wave 1 (binding revision 381a0e875, re-verification)
## Gates cited
- Test seat QA w2, executed receipts bound to 2937e8631 (final relocated layout, exact files, direct pytest): unit `run_call_00_5LsEHmSk0CVwaz0HdX1i7359` = **13 passed** exit 0; acceptance `run_call_01_Fu7LO91pFZlvPLolGr1e3806` = **19 passed** exit 0 (19/19 ACs); receipts re-read from the on-disk qa/07-qa-report-w2.md + QA stage result. Between 2937e8631 and this binding revision the only app-code delta is 864cc5432 (M-006 rework of repository.py's execution_runs path; M-006 lane released with its own QA receipts) — no M-002 F-005/F-006/F-007 behavior changed.
- Verification I executed this session at 381a0e875: `python scripts/check_layers.py` → exit 0, "32 file(s) scanned, imports clean".
- pytest is not executable by this seat (test_runner not granted; bash pytest policy-blocked) → suite receipts cited from the test seat's executed run_calls. AC-12 verified by direct schema-code read, not test-run.
## AC-12 due_stage = engineering-code-reviewer — VERIFIED at 381a0e875
db.py:48 `binding_status TEXT NOT NULL DEFAULT 'UNBOUND'`; db.py:49 `review_flag TEXT NOT NULL DEFAULT 'VERIFIED'`; db.py:51 `last_run_status TEXT DEFAULT 'PENDING'`; db.py:22 `target_framework TEXT DEFAULT 'playwright-python'`; db.py:32 `token_estimate INTEGER DEFAULT 0`. All five match design-plan:33 and the AC-12 oracle (green in the w2 battery).
## Findings re-assessed against HEAD
| Label | Impact × Likelihood | Path:line | Status at 381a0e875 | Required correction | Owner |
|---|---|---|---|---|---|
| submit/close sentinel race | medium × rare | queue.py:40-44,46-52 | **Open** — file byte-identical; submit passing the `_closed` check can enqueue after the stop sentinel → caller blocks forever on `future.result()`; no AC exercises close-during-submit | Guard check+put under one lock, or drain after sentinel in close() | engineering-backend-developer |
| Dead guard (AP-CODE-DEFENSIVE) | low × certain | repository.py (was 423-425) | **Resolved** by 864cc5432 — `_RUN_COLUMNS` + unreachable raise removed; keys now provably closed (repository.py:405-412 builds `given` from the five declared kwargs only) | none | — |
| Seam deviation record (submit→result, `save_artifact`, dict `load_tree` vs design-plan:23-25) | medium × certain (contract text) | queue.py:30-44; repository.py:99,189 | **Open (accepted)** — frozen QA-w1 oracles pin delivered shapes and are green; semantics preserved (FIFO, one-op-at-a-time, per-op outcome, no retry, QueueClosed) | Reconcile design-plan:23-25 + Seams § text | engineering-solution-designer |
## Security duty (no separate security stage)
All caller values bound as parameters; interpolations are fixed vocabularies (db.py:11-16 PRAGMA tuples, fts.py:11-19 whitelist, repository column tuples; post-rework `_update_execution_run_tx` interpolates only keys closed at repository.py:405-412). Single local user, no auth surface. Clean.
## Production reach
Unit + acceptance files import production modules and exercise real SQLite/FTS5/threads; no mock theater. Re-export seams (repo.py, models/sop.py, db.py aliases) are reachable from the pinned QA imports.
## Verdict — Pass
No blocking findings. QA receipts green at 2937e8631 with no intervening M-002 behavior change; check_layers exit 0 run by this seat at 381a0e875; AC-12 verified in current schema code; F3 closed, F2/F1 non-blocking and routed.
## Untested edges
Queue close-during-submit race (F2) uncovered by tests; M-006 additive repository methods reviewed for SQL safety/tx discipline only (M-006 lane owns their ACs).
