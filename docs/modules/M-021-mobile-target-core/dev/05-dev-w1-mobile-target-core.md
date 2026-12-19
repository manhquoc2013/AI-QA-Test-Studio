# Dev Wave 1 — M-021 Mobile & Target Core (WO-F074..WO-F077)

Work orders delivered: WO-F074 `implemented` · WO-F075 `implemented` · WO-F076 `implemented` · WO-F077 `implemented`.

Files changed:
- New: `services/agent-orchestrator/app/targets/{__init__,errors,envelope,core,web,store,cli,android,ios,mobile_evidence}.py`, `services/agent-orchestrator/app/api/targets_router.py`.
- Edited: `app/storage/migrations.py` (v7 single step, SCHEMA_VERSION=7), `app/api/server.py` (`/targets` mount behind token, `TARGET_SETTING_KEYS`), `app/settings/registry.py` (`targets.enabled` bool default false), `app/evidence/store.py` (`MOBILE_TARGET_KINDS`, `record_masked_text`, manifest readers accept list or `{"entries": [...]}`), `app/campaigns/service.py` (mobile evidence profile, machine-check FAIL override with `check_results_json`, run_id derived from `evidence_dir`), `tests/test/test_migration_ladder_projects.py`, `tests/test/test_mcp_policy.py` (v6→v7 pins).

Tests owed (test seat): `pytest tests/test/test_target_adapter_core.py tests/test/test_target_android.py tests/test/test_target_ios.py tests/test/test_target_mobile_evidence.py tests/test/test_migration_ladder_projects.py tests/test/test_mcp_policy.py` → 53 passed. Slice receipt run_call_00_ET_QHSL2PalcHojgKLpdDU23460 (exit 0, 53 passed in 27.71s). Covers AC-1..AC-25: envelope/refs/typed errors, web wrap, v7 ladder + rollback, `/targets/*` token+413+TM-5/TM-8 shared registry, Android fixture/diacritics/48dp/allowlist/streaming cap, iOS axe/UDID/platform/44pt/allowlist/streaming cap, mobile evidence profile/checks/masking.

Build, lint, typecheck: `python -m ruff check app tests` exit 0 (All checks passed); `python scripts/check_layers.py` exit 0 (153 files, imports clean). No Python typecheck gate is declared; UI `tsc` untouched.

Data and contract changes: expand step v6→v7 (`_v7_targets_and_p7_tables`: 9 P7 objects incl. FTS5, all IF NOT EXISTS, project_id ON DELETE CASCADE; mid-step raise rolls DDL+version back to 6, re-run no-op); rollback = drop the 9 objects + `PRAGMA user_version = 6`. `V2_KINDS` unchanged; new `MOBILE_TARGET_KINDS = (screenshot, log, ui_tree)`. `record_masked_text` masks before write.

Hardening landed from the security re-check: TM-1 bounded bodies read via `request.stream` (413 before parse, token 401 before stream); TM-2 streaming Popen stdout/stderr with 1 MiB cap + kill before parse, 15 s timeout, masked errors; TM-3 masked config at rest; TM-4/allowlist argv only (`shell=False`); TM-5 project-scoped profiles and snapshots; TM-8 shared per-app snapshot registry (cap 128, oldest evicted, project check on act).

Method: design plan D-1..D-5; rejected global Pydantic body models and buffered `subprocess.run` for device output.

Open risks: (a) `_run_allowlisted` keeps a non-streaming fallback only for test doubles whose `stdout` exposes no `read()` (real Popen always streams); (b) manifest shape shim (`record` list vs `record_masked_text` wrapped object) should be unified in a later cleanup.
Journal: "M-021 wave-1: added app/targets/** (web/android/ios adapters, typed errors, envelope target-snapshot/1, CLI), /targets router behind token with 413 cap + shared snapshot registry, v6→v7 migration creating the 9 P7 objects, MOBILE_TARGET_KINDS + masked evidence + machine checks; 53/53 slice tests, ruff and check_layers green."
