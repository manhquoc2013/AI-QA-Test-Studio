# Dev Wave 1 — M-021 Mobile & Target Core (WO-F074..WO-F077)

Work orders delivered: WO-F074 `implemented` · WO-F075 `implemented` · WO-F076 `implemented` · WO-F077 `implemented`.

Code-review rework (08-review-report BLOCK-1/2/3):
- BLOCK-1 `STREAMING_TIMEOUT_DEADLOCK`: `_run_allowlisted` in `app/targets/android.py` and `app/targets/ios.py` now starts one daemon reader thread per pipe (stdout + stderr drained concurrently) under one `time.monotonic()` deadline from `_CMD_TIMEOUT_SECONDS`; on deadline expiry or cap overflow (`MAX_TOOL_OUTPUT_BYTES`) it terminates/kills the child and raises typed `TARGET_ERROR`. Also added `enabled` node field from uiautomator `enabled` / axe `enabled` (S-1).
- BLOCK-2 `PASS_GATE_RUN_ID_INFERENCE`: reverted the `run_id`-from-`evidence_dir` inference in `app/campaigns/service.py::_gate_pass`; an absent `run_id` is UNKNOWN again (SEC-M13-02). QA updated `tests/test/test_target_mobile_evidence.py::_record` to pass explicit `run_id=RUN_ID` (per reviewer instruction). Also narrowed `_evidence_profile`'s `target_bindings` catch to `OperationalError` (S-6) and validate `run_id`/`case_id` path segments in `app/targets/core.py` (S-3, typed `INVALID_ARGS`).
- BLOCK-3 `ERROR_BODY_MISSING_DETAILS`: `app/api/targets_router.py::_error` now returns `{"detail":{"code","message","details"}}`; QA added `details` assertions to AC-7 in `tests/test/test_target_adapter_core.py`.

Files changed: new `app/targets/{__init__,errors,envelope,core,web,store,cli,android,ios,mobile_evidence}.py`, `app/api/targets_router.py`; edited `app/storage/migrations.py` (v7, SCHEMA_VERSION=7), `app/api/server.py` (`/targets` mount + `TARGET_SETTING_KEYS`), `app/settings/registry.py` (`targets.enabled`), `app/evidence/store.py` (`MOBILE_TARGET_KINDS`, `record_masked_text`, tolerant manifest readers), `app/campaigns/service.py`, `tests/test/test_migration_ladder_projects.py`, `tests/test/test_mcp_policy.py`, `tests/test/test_settings_registry.py` (v6 predecessor pin).

Tests owed (test seat): 4 target oracle files (26): fresh receipt run_call_00_dWopwcbPDsRmfjW8Fw6h1458 → **26 passed** in 3.32s (exit 0), incl. hung-child `_CMD_TIMEOUT_SECONDS=0.15` kill, stderr-flood cap, error `details`, explicit `run_id`. Full 22-file sweep: receipt run_call_00_QzG4jpcyboY45JUrZC9x5419 → **207 passed** in 136.27s (exit 0). Legacy v6 node: `test_settings_registry.py` 11 passed.

Build, lint, typecheck: `python -m ruff check app tests` exit 0 (All checks passed); `python scripts/check_layers.py` exit 0 (153 files, imports clean); IPC schema unchanged. No Python typecheck gate declared; UI tsc untouched.

Data and contract changes: v6→v7 single expand step (`_v7_targets_and_p7_tables`, 9 P7 objects incl. FTS5, IF NOT EXISTS, project_id ON DELETE CASCADE; rollback drops 9 objects + `PRAGMA user_version = 6`). `V2_KINDS` unchanged; `MOBILE_TARGET_KINDS = (screenshot, log, ui_tree)`; `record_masked_text` masks pre-write. Error body contract now includes `details`.

Method: design plan D-1..D-5; rejected global Pydantic body models and buffered `subprocess.run`; streaming uses two reader threads (Windows-portable, no selectors dependency) with one monotonic deadline.

Open risks / reviewer S-items not blocking: S-2 (Android 48dp width-only) and S-4 (manifest shape shim) are pinned by existing oracles/accepted AC-23 wording and left as-is; S-5 narrow non-streaming fallback remains for legacy test doubles whose `stdout` exposes no `read()` (real Popen always streams).
Journal: "M-021 code-review rework: app/targets/android.py + ios.py now drain stdout/stderr concurrently under one monotonic deadline with kill on timeout/overflow; reverted run_id inference in campaigns `_gate_pass` (QA `_record` passes run_id); /targets errors include `details`; 26 target + 207 sweep tests passed, ruff/check_layers green."
