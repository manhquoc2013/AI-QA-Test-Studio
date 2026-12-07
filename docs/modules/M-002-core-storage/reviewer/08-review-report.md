---
feature-id: M-002
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-07
---
# Review Report — M-002 Core Storage, wave 1 (binding revision a4380e916, final re-verification)
## Gates cited
- Test seat QA w2, executed receipts at the final paths: report-bound run_call_00_5LsEHmSk0CVwaz0HdX1i7359 = **13 passed** exit 0 + run_call_01_Fu7LO91pFZlvPLolGr1e3806 = **19 passed** exit 0 (19/19 ACs), with freshest live corroboration from the QA stage result — unit run_call_00_7Hxo8QBth1chEGBdwAgo0129 = 13 passed exit 0; acceptance run_call_01_WKC5fHUpKlJYUCn0rdWP6652 = 19 passed exit 0.
- Verification I executed this session at a4380e916: `python scripts/check_layers.py` → exit 0, "32 file(s) scanned, imports clean".
- pytest is not executable by this seat (test_runner not granted; bash pytest policy-blocked) → suite receipts cited from the test seat's executed run_calls. AC-12 verified by direct schema-code read.
## Code state at a4380e916
git name-status f72e5835f..a4380e916: M-002's own files (app/storage/db.py, app/repository/{queue,fts,repo}.py, app/schemas/sop_models.py, app/models/sop.py, app/__init__.py) are UNCHANGED since the first reviewed revision; app/repository/repository.py carries only the M-006 rework (864cc5432); acceptance files are R100 byte-identical moves; worktree clean.
## AC-12 due_stage = engineering-code-reviewer — VERIFIED at a4380e916
db.py:22 `target_framework TEXT DEFAULT 'playwright-python'`; db.py:32 `token_estimate INTEGER DEFAULT 0`; db.py:48 `binding_status TEXT NOT NULL DEFAULT 'UNBOUND'`; db.py:49 `review_flag TEXT NOT NULL DEFAULT 'VERIFIED'`; db.py:51 `last_run_status TEXT DEFAULT 'PENDING'`. All five match design-plan:33 and the AC-12 oracle (green in the w2 battery).
## Findings re-assessed against HEAD
| Label | Impact × Likelihood | Path:line | Status | Required correction | Owner |
|---|---|---|---|---|---|
| submit/close sentinel race | medium × rare | queue.py:40-44,46-52 | **Open** — queue.py unchanged; a submit passing the `_closed` check can enqueue after the stop sentinel → caller blocks forever on `future.result()`; no AC exercises close-during-submit | Guard check+put under one lock, or drain after sentinel in close() | engineering-backend-developer |
| Dead guard (AP-CODE-DEFENSIVE) | low × certain | repository.py | **Resolved** by 864cc5432 — `_RUN_COLUMNS` + unreachable raise removed; keys provably closed (repository.py:405-412) | none | — |
| Seam deviation record + stale Seams § text (submit→result, `save_artifact`, dict `load_tree` vs design-plan:23-25) | medium × certain (contract text) | design-plan:23-25 vs queue.py:30-44, repository.py:99,189 | **Open** — design plan rewritten 2026-12-07 reconciles only the Files cells (line 43); Seams § lines 23-25 still state Future/`save_sop_artifact`/`SopArtifact`. Frozen QA-w1 oracles pin the delivered shapes and are green; semantics preserved | Update design-plan:23-25 to the delivered API shapes | engineering-solution-designer |
## Security duty (no separate security stage)
All caller values bound as parameters; interpolations are fixed vocabularies (db.py:11-16 PRAGMA tuples, fts.py:11-19 whitelist, repository column tuples; post-rework `_update_execution_run_tx` interpolates only keys closed at repository.py:405-412). Single local user, no auth surface. Clean.
## Production reach
Unit + acceptance files import production modules and exercise real SQLite/FTS5/threads; no mock theater; re-export seams reachable from pinned QA imports.
## Verdict — Pass
No blocking findings. QA receipts green at the final layout with fresh corroboration; check_layers exit 0 executed by this seat at a4380e916; AC-12 verified in current schema code; F3 closed, F2 and F1 non-blocking and routed.
## Untested edges
Queue close-during-submit race (F2) uncovered by tests; M-006 additive repository methods reviewed for SQL safety/tx discipline only (M-006 lane owns their ACs).
