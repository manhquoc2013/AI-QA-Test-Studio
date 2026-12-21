# Dev wave 1 — M-023 / F-081 Project Memory

## Work orders delivered
- WO-f081-migration-v9 → implemented: `SCHEMA_VERSION=9`, `_v9_project_memory` in `_LADDER[9]` (7 `ADD COLUMN` in AC-10 order with CHECKs, `superseded_by REFERENCES project_memories(id) ON DELETE SET NULL`, FTS5 rebuild `unicode61 remove_diacritics 2` + backfill, `ux_pm_active`, `ix_pm_scope`; re-entrant; ladder-only DB creates the 16-col table). 12 pin files 8→9; `PINNED_MIGRATIONS_BLOB=d6a7119f3935986e93ff897aa829a2e587a93a2d`; `test_usage_migration_v8` accepts 2 `BEGIN IMMEDIATE` (v8,v9); guards `k>=10`.
- WO-f081-memory-core → implemented: `app/memory/{errors,settings,store,recall,__init__}.py` — 3 SettingKeys (`memory.enabled` bool default False; `memory.recall_top_k` int 5; `memory.recall_max_tokens` int 800, minimum 1), fail-closed project›global reader, mask→trim→sha256 fingerprint, provenance compact masked JSON, dedupe/200, supersede in one tx (404/409), TTL sweep, feedback clamp, quoted-token FTS5 recall (bm25→confidence↓→updated_at↓), `ceil(len/4)` greedy budget, no DB read when disabled.
- WO-f081-api-wiring → implemented: `app/api/memory_router.py` 4 routes behind `_require_settings_token` (guard 401→403→404→413→422, bounded body 256 KiB), `MEMORY_SETTING_KEYS` appended to `SHIPPED_SETTING_KEYS`; `create_app()` unchanged.

## Files changed
`app/storage/migrations.py`; `app/memory/{__init__,errors,settings,store,recall}.py` (NEW); `app/api/memory_router.py` (NEW); `app/api/server.py`; 12 pin tests (`test_active_scan_adapter`, `agent_profiles`, `mcp_policy`, `migration_ladder_projects`, `prompt_templates`, `scan_scope_opt_in`, `storage_indexes`, `target_adapter_core`, `target_mobile_evidence`, `usage_migration_v8`, `vision_grounding_guard`, `vision_policy_budget`). No file outside the assigned lists edited; QA edited the 4 out-of-scope test defects.

## Tests owed (and receipts, post-QA-fix re-verify)
- Oracle trio (`test_project_memory.py`, `test_memory_zero_leak.py`, `test_memory_migration_v9.py`, cwd `services/agent-orchestrator`): **37 passed, 37 total**, exit 0.
- 12-file pin regression: **86 passed, 86 total**, exit 0 (run_call_01_ixvcqQwTDEEroPjwudqi0816).
- F-080/settings batch (`test_context_compression.py`, `test_compression_zero_leak.py`, `test_settings_api.py`, `test_settings_registry.py`): **60 passed, 60 total**, exit 0 (run_call_02_9Xx0lzAmfLAT3m5aYZf65177).
- Non-scope ladder batch (`test_account_lease.py`, `test_ext_migration_v4.py`, `test_storage.py`, `acceptance/test_f005_single_writer_queue.py`, `acceptance/test_f027_migration_rollback.py`): **26 passed, 26 total**, exit 0 (run_call_03_r61ZTaU6oys6IcQOTTI91105).
- QA owns the module acceptance gate on the combined handoff.

## Build, lint and typecheck
- `ruff check app tests` (cwd `services/agent-orchestrator`): exit 0, `All checks passed!`.
- `python scripts/check_layers.py` (root): exit 0, `check_layers: OK — 202 file(s) scanned, imports clean`.
- typecheck: NONE declared for the Python service (no mypy/pyright gate).

## Data and contract changes
- Expand step shipped: v8→v9 additive columns/indexes/FTS rebuild in one `BEGIN IMMEDIATE` (failure rolls back to v8, tested); rollback = SQLite transactional rollback; no old shape removed yet.
- Security SR-1..SR-8 applied (mask before fingerprint/DB/FTS and on every response; FTS tokens quoted; TM-1 gate + fail-closed opt-in; project scope on every query; body cap + input bounds; migration tx; content-free errors); should-fix shipped: `superseded_by … ON DELETE SET NULL` + DELETE nulls referencing `superseded_by` in the same tx.

## Method
Design plan D-1 (single additive v8→v9, ALTER ADD COLUMN + stdlib FTS5 rebuild), D-2 (package/router/settings wiring, `repository.write_tx`), D-3 (mask→fingerprint, bm25 + greedy `ceil(len/4)` budget); thresholds from AC-6/AC-8; no new dependency, no vector table.

## Open risks
- QA note carried forward: `qa/acceptance-map.json` F-081 rows still read `red`; owner (qa-engineer) flips them to `pass` with the receipts above at close/wave 2.
- Assumption: `DELETE /memories/{id}` and `POST /memories/{id}/feedback` gate on the global layer of `memory.enabled` (403 before DB read); project-scoped enablement governs the project routes (owner can overturn via designer/BA).
