---
feature-id: M-002
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-07
---
# Review Report — M-002 Core Storage, wave 1 (validation revision f72e5835f)
## Gates cited
- Test seat QA w2, executed at final layout commit ef5f0b613 (fresh runs; re-read from the QA seat's delivered result, not its report alone): unit `run_call_00_EFfnVSNcKfZn2pjADVvG9570` = **13 passed** exit 0; acceptance `run_call_01_6UDUISN2lA95GSsybjum0897` = **19 passed** exit 0 (19/19 ACs green; byte-identical relocation confirmed 5104/6489/7771/7282 B).
- Verification I executed this session: `python scripts/check_layers.py` → exit 0, "32 file(s) scanned, imports clean".
- pytest is not executable by this seat (test_runner not granted; bash pytest policy-blocked) → suite receipts cited from the test seat's executed run_calls per lane procedure. AC-12 is code-verified below, not test-run.
- Security duty (no separate security stage): every caller-supplied value reaches SQL as a bound parameter; the only interpolations are fixed vocabularies (db.py:11-16 PRAGMA tuples, fts.py:11-19 whitelist, repository column-name tuples). Single local user, no auth surface. Clean.
## Scope inspected
Delivered tree at f72e5835f: services/agent-orchestrator/app/{__init__.py, storage/{__init__,db}.py, repository/{__init__,queue,fts,repo,repository}.py, schemas/{__init__,sop_models}.py, models/{__init__,sop}.py} + tests/test/{test_storage,test_sop_models}.py; acceptance oracles (f005/f006/f007, spec_data) read at HEAD ef5f0b613 (byte-identical QA relocation, R100 verified via git name-status for the unit pair). Baseline b209f57d5→validation diff = repository.py stub→full implementation + byte-identical test moves; tree reviewed: committed baseline + candidate commits, not the mid-move worktree.
## AC-12 due_stage = engineering-code-reviewer — VERIFIED (PASS)
Schema code vs design-plan:33 and the AC-12 oracle: db.py:48 `binding_status TEXT NOT NULL DEFAULT 'UNBOUND'`; db.py:49 `review_flag TEXT NOT NULL DEFAULT 'VERIFIED'`; db.py:51 `last_run_status TEXT DEFAULT 'PENDING'` (the brief's "execution_status"); db.py:22 `target_framework TEXT DEFAULT 'playwright-python'`; db.py:32 `token_estimate INTEGER DEFAULT 0`. Oracle `test_ac12_...` green in the w2 battery. Confirmed.
## Findings
| Label | Impact × Likelihood | Path:line | Failure scenario | Evidence | Required correction | Owner |
|---|---|---|---|---|---|---|
| Seam deviation record (submit blocks → result, not Future; `save_artifact` not `save_sop_artifact`; `load_tree` returns dict not SopArtifact) | medium × certain (contract text) | queue.py:30-44; repository.py:99,189 | Design-plan:23-25 text no longer describes the delivered API; a future M-001 caller built from the design doc would break | Frozen QA-w1 oracles pin the delivered shapes (AC-1 oracle collects `[f.result() for f in futures]` off pool futures wrapping submit — verified; AC-13/AC-18 pin save_artifact + dict tree); all 19 ACs green; deviation documented in code docstrings + dev report and pre-authorized by the brief. Judgment: accepted — semantics preserved (FIFO, one-op-at-a-time, per-op result/exception, no retry, queue survives op failure, QueueClosed) | Reconcile design-plan:23-25 + Seams § to the delivered shapes | engineering-solution-designer |
| submit/close sentinel race | medium × rare | queue.py:40-44,46-52 | submit passes `_closed` check, close() sets event + puts stop sentinel, then submit's op lands after the sentinel → worker exits, op never runs, caller blocks forever on `future.result()` | Code read; no AC exercises close-during-submit (tests join pools first); no current caller closes while submitting | Guard check+put under one lock, or drain ops after sentinel in close() | engineering-backend-developer |
| Dead unknown-field guard (AP-CODE-DEFENSIVE) | low × certain | repository.py:423-425 | None reachable — `given` is built from the five fixed kwargs | Code read | Delete the guard or accept the unreachable branch | engineering-backend-developer |
## Production reach
Both unit files and all 19 oracles import production modules (app.storage / app.repository.queue,repo,fts / app.models.sop / app.schemas.sop_models) and exercise real SQLite/FTS5/threads — no mock theater, no inline re-implementation. New surfaces are re-export seams (repo.py, models/sop.py, db.py aliases) reachable from the pinned QA imports. AC-14/AC-10 confirm nothing-written on validation/FK failure; AC-3 one-transaction batches; AC-5 maintenance failure never kills the queue.
## Verdict — Pass
No blocking findings. QA w2 receipts green at the validation revision; check_layers clean (my own run); AC-12 verified in schema code + green oracle; seam deviation pre-authorized, judged acceptable, design-plan reconciliation owed (F1).
## Untested edges
M-006 additive methods in repository.py:235-541 reviewed for SQL safety + transaction discipline only (M-006 lane owns their ACs); queue close-during-submit race (F2) not covered by any test.
