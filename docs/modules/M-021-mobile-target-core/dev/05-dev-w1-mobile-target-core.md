# Dev Wave 1 — M-021 Mobile & Target Core (WO-F074..WO-F077)

Work orders delivered: WO-F074 `implemented` · WO-F075 `implemented` · WO-F076 `implemented` · WO-F077 `implemented`.

Rework (QA wave-2 blocker `LEGACY_TEST_V7_REGRESSION`): updated `services/agent-orchestrator/tests/test/test_settings_registry.py::test_schema_v6_is_one_additive_step_with_the_documented_table_shape` only — pinned the v6 step's predecessor (`previous = 5`) instead of `head - 1`, and asserted one `BEGIN IMMEDIATE` per pending step from v5 (`head - previous`) so the v6 CREATE still proves it runs inside the step transaction. Production code unchanged; no M-021 oracle weakened.

Files changed:
- New: `services/agent-orchestrator/app/targets/{__init__,errors,envelope,core,web,store,cli,android,ios,mobile_evidence}.py`, `services/agent-orchestrator/app/api/targets_router.py`.
- Edited: `app/storage/migrations.py` (v7 single step, SCHEMA_VERSION=7), `app/api/server.py` (`/targets` mount behind token, `TARGET_SETTING_KEYS`), `app/settings/registry.py` (`targets.enabled` bool default false), `app/evidence/store.py` (`MOBILE_TARGET_KINDS`, `record_masked_text`, manifest readers accept list or `{"entries": [...]}`), `app/campaigns/service.py` (mobile evidence profile, machine-check FAIL override with `check_results_json`, run_id derived from `evidence_dir`), `tests/test/test_migration_ladder_projects.py`, `tests/test/test_mcp_policy.py` (v6→v7 pins), `tests/test/test_settings_registry.py` (v6 predecessor pin, rework).

Tests owed (test seat): full 22-file sweep from `qa/07-qa-report-w2.md` §1.4 — receipt run_call_00_Q2nQDHhsZaxAMP0Mdt4l7013: **207 passed, 0 failed** in 135.53s (exit 0), including the four target files (26), legacy v7-bumped files (27), `test_settings_registry.py` (11), campaign/evidence/settings/storage/acceptance files. M-021 25-AC node run stayed green (26 passed) on the prior receipt.

Build, lint, typecheck: `python -m ruff check app tests` exit 0 (All checks passed); `python scripts/check_layers.py` exit 0 (153 files, imports clean). No Python typecheck gate declared; UI tsc untouched; `ipc.schema.json` untouched.

Data and contract changes: expand step v6→v7 (`_v7_targets_and_p7_tables`: 9 P7 objects incl. FTS5, all IF NOT EXISTS, project_id ON DELETE CASCADE; mid-step raise rolls DDL+version back to 6, re-run no-op); rollback = drop the 9 objects + `PRAGMA user_version = 6`. `V2_KINDS` unchanged; new `MOBILE_TARGET_KINDS = (screenshot, log, ui_tree)`. `record_masked_text` masks before write.

Hardening landed: TM-1 bounded `request.stream` bodies (413 before parse, 401 before stream); TM-2 streaming Popen stdout/stderr with 1 MiB cap + kill, 15 s timeout, masked errors; TM-3 masked config at rest; allowlist-only argv (`shell=False`); TM-5 project-scoped profiles/snapshots; TM-8 shared per-app snapshot registry (cap 128, oldest evicted, project check on act).

Method: design plan D-1..D-5; rejected global Pydantic body models and buffered `subprocess.run` for device output.

Open risks: (a) `_run_allowlisted` keeps a non-streaming fallback only for test doubles whose `stdout` exposes no `read()` (real Popen always streams); (b) manifest shape shim (`record` list vs `record_masked_text` wrapped object) should be unified in a later cleanup.
Journal: "M-021 wave-1 rework: pinned v6 predecessor in test_settings_registry.py for SCHEMA_VERSION=7; 22-file sweep 207/207 passed, ruff and check_layers green."
