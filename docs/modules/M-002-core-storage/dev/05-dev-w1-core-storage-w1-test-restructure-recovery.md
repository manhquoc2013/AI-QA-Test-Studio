---
module: M-002
stage: engineering-backend-developer
wave: 1
features: F-005, F-006, F-007
---
# Implementation Summary — core storage (dev wave 1)
## Work orders delivered
- WO-f006-db → implemented: app/storage/db.py — 4 PRAGMAs per connect; 9 tables + 4 indexes; FTS5 unicode61 remove_diacritics 2; evidence_root_dir (Q-07)
- WO-f005-queue → implemented: app/repository/queue.py — single-writer actor, FIFO, per-op result/exception, QueueClosed
- WO-f007-repo → implemented: app/repository/repository.py + app/schemas/sop_models.py — Pydantic v2; queued one-transaction saves; WAL reads never queued; FTS maintenance only via app/repository/fts.py
- Files changed (under services/agent-orchestrator/): app/{__init__.py, storage/{__init__,db}.py, repository/{__init__,queue,fts,repository,repo}.py, schemas/{__init__,sop_models}.py, models/{__init__,sop}.py} + tests/test_storage.py, tests/test_sop_models.py
## Seam decisions (QA-pinned vs design-plan paths)
- QA pins app.models.sop, app.repository.{queue,repo,fts}, app.storage — canonical code lives at the brief's paths (app/schemas/sop_models.py, app/repository/repository.py) with re-export shims (app/models/sop.py, app/repository/repo.py); db.py exposes initialize_schema/open_connection (QA) plus init_schema/open aliases (design-plan)
- SingleWriterQueue.submit blocks and returns the op RESULT (not a Future): AC-1's frozen oracle reads values off pool futures wrapping submit — a Future return surfaces Future objects. Worker thread still owns every write; only the return shape deviates from design-plan:23 (owner: engineering-solution-designer)
## Tests run
`python -m pytest services/agent-orchestrator/tests/acceptance/test_f005_single_writer_queue.py services/agent-orchestrator/tests/acceptance/test_f006_sqlite_schema.py services/agent-orchestrator/tests/acceptance/test_f007_repository_sop.py -q` (repo root; also run from services/agent-orchestrator per the dispatch verify)
→ `19 passed, 1 warning in 0.44s` (exit 0) — all 19 ACs green
Unit tests (dev-wave anchor gate): `python -m pytest services/agent-orchestrator/tests/test_storage.py services/agent-orchestrator/tests/test_sop_models.py -q` → `13 passed in 0.69s` (exit 0) — new files services/agent-orchestrator/tests/test_storage.py + test_sop_models.py
## Data and contract changes
- projects.evidence_root_dir TEXT NULL (Q-07 additive-only; rollback = redeploy previous code) · test_cases.binding_status persisted 'UNBOUND' regardless of payload (§11 GĐ1, AC-13); payload_json mirrors the column
## Method
Design-plan queue-backed single-writer actor; one transaction per batch op (rollback on error); FTS rebuild/optimize only via app/repository/fts.py on the caller's dedicated connection; Pydantic v2 validates before any write. No NOVEL mechanism.
## Open risks
- AC-9 resolved (QA fixed the oracle r[1]→r[2]; gate green) · design-plan:23 submit→Future deviated for the frozen AC-1 oracle — owner: engineering-solution-designer · PytestCollectionWarning on TestCase class name — owner: engineering-qa-engineer (note-only)
## Recovery dispatch — mechanical test restructure (NOT delivered by this seat)
- BLOCKED: this seat (`backend-developer`) holds no `edit` grant and no shell mutation grant, so the six `git mv` renames could not be performed. Required owner: a seat holding `edit` (engineering-qa-engineer, or the dispatching engineer) — pure moves, bytes unchanged, no test-logic or app/ change.
- Moves (old → new, all under services/agent-orchestrator/): tests/test_storage.py → tests/test/test_storage.py · tests/test_sop_models.py → tests/test/test_sop_models.py · tests/acceptance/spec_data.py → tests/test/acceptance/spec_data.py · tests/acceptance/{test_f005_single_writer_queue,test_f006_sqlite_schema,test_f007_repository_sop}.py → tests/test/acceptance/ (same three basenames). `tests/test/` and `tests/test/acceptance/` already exist (empty, untracked).
- Path-reference edits owed: docs/modules/M-002-core-storage/qa/acceptance-map.json lines 2–20 — every "file" field `services/agent-orchestrator/tests/acceptance/*` → `services/agent-orchestrator/tests/test/acceptance/*` (AC-1..5 → test_f005…, AC-6..12 → test_f006…, AC-13..19 → test_f007…; test_name values unchanged) · this file lines 12, 17, 19 (`tests/test_storage.py` → `tests/test/test_storage.py`, `tests/test_sop_models.py` → `tests/test/test_sop_models.py`, the three acceptance commands → `tests/test/acceptance/…`).
- Why it is safe (verified read-only): no `__init__.py` under tests/ and no `[tool.pytest.ini_options]` in pyproject.toml → pytest importmode=prepend puts each test file's own basedir on sys.path, so `from spec_data import …` in tests/test/acceptance/ still resolves; the only `__file__`-relative path in the moved set is tests/conftest.py `parents[1]`, which stays at tests/ and still yields services/agent-orchestrator/ for the new subdirectories.
- Baseline receipts at the OLD paths (this seat, `pytest` via test_runner, cwd = repo root, exit 0 each): unit `13 passed` (run_call_ceec0a00967d441797f52f3a) · acceptance `19 passed, 1 warning` (run_call_8f84410e35a8455f9674dc6a). Post-move the same two exact-file commands must reproduce 13 + 19 at the new paths; any failure there is a move problem, not a code problem.