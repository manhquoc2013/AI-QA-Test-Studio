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
- Files changed (under services/agent-orchestrator/): app/{__init__.py, storage/{__init__,db}.py, repository/{__init__,queue,fts,repository,repo}.py, schemas/{__init__,sop_models}.py, models/{__init__,sop}.py} + tests/test/test_storage.py, tests/test/test_sop_models.py
## Seam decisions (QA-pinned vs design-plan paths)
- QA pins app.models.sop, app.repository.{queue,repo,fts}, app.storage — canonical code lives at the brief's paths (app/schemas/sop_models.py, app/repository/repository.py) with re-export shims (app/models/sop.py, app/repository/repo.py); db.py exposes initialize_schema/open_connection (QA) plus init_schema/open aliases (design-plan)
- SingleWriterQueue.submit blocks and returns the op RESULT (not a Future): AC-1's frozen oracle reads values off pool futures wrapping submit — a Future return surfaces Future objects. Worker thread still owns every write; only the return shape deviates from design-plan:23 (owner: engineering-solution-designer)
## Tests run
`python -m pytest services/agent-orchestrator/tests/acceptance/test_f005_single_writer_queue.py services/agent-orchestrator/tests/acceptance/test_f006_sqlite_schema.py services/agent-orchestrator/tests/acceptance/test_f007_repository_sop.py -q` (repo root; also run from services/agent-orchestrator per the dispatch verify)
→ `19 passed, 1 warning in 0.83s` (exit 0) — all 19 ACs green; re-verified post-relocation run_call_dd430ea2426a48faa91779b9 (acceptance files untouched by the relocation)
Unit tests (dev-wave anchor gate): `python -m pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py -q` → `13 passed in 0.53s` (exit 0) — run_call_7d70a1b830b24040b5fa83e0; the two unit files relocated byte-identical (git diff --no-index exit 0 both) from tests/ to tests/test/ so dev_wave_anchor_floor classifies them as tests; old paths deleted
## Data and contract changes
- projects.evidence_root_dir TEXT NULL (Q-07 additive-only; rollback = redeploy previous code) · test_cases.binding_status persisted 'UNBOUND' regardless of payload (§11 GĐ1, AC-13); payload_json mirrors the column
## Method
Design-plan queue-backed single-writer actor; one transaction per batch op (rollback on error); FTS rebuild/optimize only via app/repository/fts.py on the caller's dedicated connection; Pydantic v2 validates before any write. No NOVEL mechanism.
## Open risks
- AC-9 resolved (QA fixed the oracle r[1]→r[2]; gate green) · design-plan:23 submit→Future deviated for the frozen AC-1 oracle — owner: engineering-solution-designer · PytestCollectionWarning on TestCase class name — owner: engineering-qa-engineer (note-only) · relocation left uncommitted in the worktree (no git-mv grant at this seat) — owner: software-project-manager