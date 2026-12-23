---
feature-id: F-106
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
# Gates cited
- Scoped lint (this seat, cwd `services/agent-orchestrator`, rev 913082837): `python -m ruff check app/storage/migrations.py app/repository/repository.py app/schemas/sop_models.py app/models/sop.py tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py tests/test/test_storage_indexes.py tests/test/test_memory_migration_v9.py tests/test/test_usage_migration_v8.py tests/test/test_target_adapter_core.py tests/test/test_migration_ladder_projects.py` → exit 0, `All checks passed!`.
- QA wave-1 (pre-dev, before 3855b480b): `run_call_00_mxzog6UnR97wOTLihPwt0296` → 16 failed/16 (expected reds); QA wave-2 green run on 913082837 pending — due at release (this seat holds no test_runner grant; pytest call refused by permission boundary).
- Author receipts at delivered content: `run_call_00_9ubfBp6OEMy41cyx7fcw1833` 42 passed; `run_call_01_6eTW0FMrDCi6seoNLkUP1153` 16 passed; `run_call_01_syBnguYKQDxzKBXTx3oj3960` 69 passed; `python scripts/check_layers.py` exit 0.
# Scope inspected
- F-106 hunks of `app/storage/migrations.py:39,659-700`, `app/repository/repository.py:111-265,1525-1801`, `app/schemas/sop_models.py:77-93`, `app/models/sop.py`, both oracles (`test_suite_migration_v10.py`, `test_suite_storage.py`), all 14 pin diffs. No sampling — every authorization, data-write, migration and removed-code hunk read; F-119/F-127 hunks in shared files are out of scope.
# Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| suggestion | medium × possible | tests/test/test_suite_migration_v10.py:372-388; tests/test/test_storage_indexes.py:19,24-26 | On an LF checkout `_git_blob_sha1` hashes LF bytes (HEAD blob `e92bc368…`) ≠ pin `c889adef…` → "stale pin" failure; green only on CRLF worktree | `git ls-files --eol` → `i/lf w/crlf`; `git rev-parse HEAD:…/migrations.py` = e92bc368…; pin built from `read_bytes()` | normalise CRLF→LF before hashing (or hash the git object) when next touched; pre-existing F-103 convention | test seat follow-up |
| nit | low × rare | app/repository/repository.py:254-265 | Corrupted stored `criteria_json` silently reads as `{}` | `except (TypeError, ValueError): decoded = {}` | raise on non-canonical stored JSON (optional) | backend follow-up |
| nit | low × possible | app/repository/repository.py:1540-1541 | `suite_id` with surrounding blanks is stored untrimmed despite "trimmed non-empty" message | validator only checks `identifier.strip()` | strip or reword message | backend follow-up |
| nit | low × rare | app/models/sop.py:4 | docstring points to non-existent `dev/05-dev-w1-core-storage.md` | actual report `dev/05-dev-w1-f-106-suite-storage-v9.md` | fix pointer | backend follow-up |
# Verdict
Pass — AC-20..AC-26 met: additive `_LADDER[10]` inside `BEGIN IMMEDIATE` with plain CREATE rollback (`migrations.py:659-700`), TestSuite CRUD/membership/reorder on `SingleWriterQueue` with typed `KeyError`/`ValueError`/`IntegrityError` and in-tx project ownership (`repository.py:1525-1801`), models re-exported from `app.models.sop`, head-10 pins with no stale `SCHEMA_VERSION == 9`; frozen files untouched (no `/suites` route, no UI/Rust/`test_artifact.py`/generator changes). Findings are suggestions/nits only.
# Untested edges
- QA wave-2 green run of the 16 oracles on 913082837 (due at release).
- `update_suite` rename colliding with `UNIQUE(project_id, name)` relies on DB `IntegrityError` rollback; no explicit oracle.
- `docs/modules/M-002-core-storage/qa/acceptance-map.json` still lacks F-106 rows (QA wave-1 write-guard block; wave 2 owns the append).
- LF-checkout behaviour of the blob pin (finding 1).
