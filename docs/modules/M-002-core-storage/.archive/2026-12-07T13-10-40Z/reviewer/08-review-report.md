---
feature-id: M-002
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-07
---
# Review Report — M-002 Core Storage (binding revision b9ba79e15, final re-verification)
## Gates cited
- Executed this session at b9ba79e15 via the verifier tool: `python scripts/check_layers.py` → exit 0, "OK ✔ 32 file(s) scanned, imports clean" (634ms, build-tool receipt; corroborated by a shell run, same output).
- QA w2 receipts in the lane evidence store at HEAD (`_evidence.json`, committed by 9fc9203d0): unit `pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py` = 13 passed, exit 0 (2026-12-07T11:19:52Z); acceptance `pytest .../acceptance/test_f005_single_writer_queue.py .../test_f006_sqlite_schema.py .../test_f007_repository_sop.py` = 19 passed, exit 0 (11:20:08Z); both content-bound inputs-git:049068db…. QA owns acceptance execution — its fresh re-verification receipt joins this verdict at release.
- pytest is not executable by this seat → AC-12 verified by direct schema-code read.
## Scope inspected
services/agent-orchestrator/app/storage/db.py, app/repository/{queue,repository}.py, docs/modules/M-002-core-storage/design/00-design-plan.md:20-27 (full); rest of the revision sampled by directory (0 commits on M-002 code paths, see below).
## Code state
Zero commits on M-002 code paths (app/storage, app/repository, app/schemas, app/models, app/__init__.py) in a4380e916..b9ba79e15; HEAD == validation revision b9ba79e1538c8ceb54e11c743d0da24fd1bf884a; both fix commits are HEAD ancestors.
## AC-12 (column defaults) — VERIFIED at b9ba79e15
db.py:22 `target_framework TEXT DEFAULT 'playwright-python'`; db.py:32 `token_estimate INTEGER DEFAULT 0`; db.py:48 `binding_status TEXT NOT NULL DEFAULT 'UNBOUND'`; db.py:49 `review_flag TEXT NOT NULL DEFAULT 'VERIFIED'`; db.py:51 `last_run_status TEXT DEFAULT 'PENDING'` — all five match design-plan:29-33.
## Findings at HEAD
| Label | Impact × Likelihood | Path:line | Status | Failure scenario | Required correction | Owner |
|---|---|---|---|---|---|---|
| submit/close sentinel race | medium × rare | queue.py:40-44,46-52 | **Open** (non-blocking) | submit() passes the `_closed` check, then close() enqueues the stop sentinel; the orphaned op never runs and `future.result()` blocks forever (no timeout); no AC exercises close-during-submit | Make check+put atomic under one lock, or drain ops after the sentinel in close() | engineering-backend-developer |
| Dead guard (AP-CODE-DEFENSIVE) | low × certain | repository.py:417-421 | **Resolved** by 864cc5432 | Unreachable column whitelist re-check removed; `_update_execution_run_tx` keys provably closed (repository.py:404-421) | none | — |
| Design-plan seam text vs delivered API | medium × certain (contract text) | design-plan:23-25 | **Resolved** by 9fc9203d0 | Seams now state the delivered shapes: `submit → Any` blocking result (queue.py:30,44), `save_artifact → SaveSummary` (repository.py:95), `load_tree → dict[str, Any]` (repository.py:185) | none | — |
## Security (no separate security stage)
Caller values bound as parameters throughout; interpolations are fixed vocabularies (db.py:11-16 PRAGMA tuples, repository.py:33-62 closed key tuples); single local user, no auth surface — clean.
## Verdict — Pass
No blocking findings at b9ba79e15. AC-12 verified in current schema code; check_layers exit 0 executed by this seat; the one open finding is medium × rare and routed non-blocking.
## Untested edges
Queue close-during-submit race uncovered by tests; M-006 additive repository methods reviewed for SQL safety/transaction discipline only (M-006 lane owns their ACs).
