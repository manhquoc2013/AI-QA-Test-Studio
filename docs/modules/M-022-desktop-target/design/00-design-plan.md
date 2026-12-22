---
verdict: Pass
stage: engineering-solution-designer
module: M-022 Desktop App Target
artifact: design/00-design-plan.md
covers: F-078 (AC-1..AC-7), F-079 (AC-8..AC-12)
inputs: docs/intel/_intake/TRI-1797910185029-78ae.json · ba/00-lean-spec.md · module-brief.md · feature briefs · ADR-018-target-adapter.md · ADR-003 · ADR-006
---

# Design Plan — M-022 Desktop App Target

## Context

M-022 wires the `desktop` target kind into the existing M-021 `TargetCore` contract
(`target-snapshot/1`, snapshot-qualified refs, closed `ERROR_CODES`, opt-in
`targets.enabled=false`, project-scoped snapshots) through the external `agent-desktop`
CLI, and adds the desktop evidence profile plus machine-check verdict override (F-079)
on the existing M-013/M-021 evidence seams. No Rust, no UI Automation, no vision, no
new runtime dependency, no schema migration.

## Decision record

### D-1 — DesktopTargetAdapter in `app/targets/desktop.py`
- New module `services/agent-orchestrator/app/targets/desktop.py` exposes
  `DesktopTargetAdapter` with `target_kind = "desktop"`.
- `parse_desktop_snapshot` flattens the `agent-desktop` tree (or the offline fixture
  envelope) into `target-snapshot/1` via the shared `build_envelope` helper
  (`app/targets/envelope.py`): exact seven keys, `target_kind="desktop"`, markup
  stripped and secrets masked by `clean_scalar`/`mask_value`.
- Node cap is `DEFAULT_MAX_NODES` (150): over-cap trees yield `truncated=true`,
  `complete=false`; a fixture envelope keeps its declared `snapshot_id`,
  `truncated`/`complete` flags.
- Every node ref has the form `@<sid>:eN` derived from the envelope's
  `snapshot_id` via `make_ref`; the adapter registry stores snapshots keyed by
  `snapshot_id` with their `project_id` and opt-in state.

### D-2 — Tool resolution and `agent-desktop` invocation
- Tool lookup goes through `_usable_executable`: caller-provided `tool_probe` first,
  otherwise `shutil.which("agent-desktop")`, and the resolved path must be a runnable
  file. Missing or non-runnable binary maps to `TOOL_UNAVAILABLE` HTTP 503 on both
  `snapshot` and `act`; no fallback driver, no vision.
- Each operation makes exactly one `_run_allowlisted(argv)` call (argv allowlist,
  bounded timeout, streamed output); no retry. A `Popen`/`OSError` spawn failure is
  mapped to `TOOL_UNAVAILABLE` 503.
- Typed error codes returned by `agent-desktop` (`STALE_REF`, `AMBIGUOUS_TARGET`,
  otherwise closed-code validation) pass through unchanged at HTTP 409; the message
  is masked and carries no raw tree/secret.
- Three candidate windows/apps resolve to `AMBIGUOUS_TARGET` 409 with
  `details.candidates` = three stable candidate ids; the adapter never auto-picks a
  window.

### D-3 — Opt-in gate
- `targets.enabled` stays a `TARGET_SETTING_KEYS` bool with default `false` (no new
  setting key).
- `TargetCore.snapshot` and `TargetCore.act` refuse `desktop` — and, as a tightening
  applied uniformly, `android`/`ios` — with `TARGET_DISABLED` HTTP 403 **before** any
  spawn when the project opt-in is absent/false. Boundary checks (`STALE_REF` for
  unknown/other-project snapshot or ref, `INVALID_ARGS` for malformed ref/action)
  run before the opt-in gate so existing contract ordering is preserved.
- An adapter entry whose opt-in was revoked refuses `act` with `TARGET_DISABLED`
  (403) before any spawn.
- Existing `web` snapshot behavior (no opt-in required) is unchanged.

### D-4 — `_evidence_profile` in `app/campaigns/service.py`
- `_evidence_profile(conn, case_id)` reads `target_bindings.target_kind` first
  (missing table / pre-migration DB `OperationalError` → treated as no row):
  - `desktop` → `DESKTOP_TARGET_KINDS` (`("screenshot", "log", "ui_tree")`);
  - `android` / `ios` → `MOBILE_TARGET_KINDS`;
  - otherwise `command` in case payload → `PROCESS_EVIDENCE_KINDS`;
  - else → `V2_KINDS`.
- `DESKTOP_TARGET_KINDS` lives beside `MOBILE_TARGET_KINDS` in
  `app/evidence/store.py`; `MOBILE_TARGET_KINDS`, `V2_KINDS` and
  `PROCESS_EVIDENCE_KINDS` values remain byte-for-byte unchanged.

### D-5 — Machine checks and verdict override
- `record_case_result` reuses `mobile_evidence.evaluate_machine_checks`
  (`ui_contains`, `ui_not_contains`, `role_state`, `app_running`) against the case
  evidence' `ui_tree.json`.
- Any failing machine check overrides a PASS result (even exit code 0) to `FAIL`;
  the per-check list `[{kind, passed, reason}]` is persisted in
  `execution_runs.check_results_json`; a case with no `machine_checks` keeps
  `check_results=None` and the existing verdict path.
- **No migration:** schema stays at v9 (see AC-8 note below); no new table, column or
  ladder step.

### AC-8 schema-literal note
F-079 AC-8 literally says `SCHEMA_VERSION == 7` and "no `_LADDER` entry >= 8". That
literal predates the repo's current schema v9 (target_bindings landed at v9). The
operative invariant is **"F-079 adds no migration"**: `SCHEMA_VERSION` stays 9 and
`_LADDER` gains no new step; the test asserts the current version and unchanged
ladder. The literal wording is non-blocking spec drift (recommended for a brief
amendment, tracked in QA wave 2 and review).

## Non-goals

- No Rust / UI Automation change; `ipc.schema.json` is byte-identical.
- No schema migration, no new runtime dependency (no OCR/vision library).
- No vision/screenshot as decision source (ADR-003); a11y tree only.
- No copy of `knowledges/` code (D-10).
- No change to web/android/ios envelope, error codes, or `V2_KINDS` /
  `PROCESS_EVIDENCE_KINDS` / `MOBILE_TARGET_KINDS`.

## Traceability — AC-1..AC-12 → test map

All tests live under `services/agent-orchestrator/tests/test/`.

| AC | Feature | Test file | Test function(s) |
|---|---|---|---|
| AC-1 | F-078 | `test_target_desktop.py` | `test_ac1_opt_in_default_false_target_disabled_403_zero_spawn`, `test_ac1_core_act_refuses_when_targets_enabled_revoked_zero_spawn` |
| AC-2 | F-078 | `test_target_desktop.py` | `test_ac2_missing_binary_tool_unavailable_503_zero_spawn`, `test_ac2_probed_missing_or_non_executable_path_tool_unavailable_503`, `test_ac2_act_missing_binary_tool_unavailable_503_zero_spawn`, `test_ac2_spawn_oserror_maps_to_tool_unavailable_503` |
| AC-3 | F-078 | `test_target_desktop.py` | `test_ac3_fixture_envelope_snapshot_id_flags_refs_and_150_cap`, `test_ac3_live_snapshot_runs_agent_desktop_once` |
| AC-4 | F-078 | `test_target_desktop.py` | `test_ac4_typed_error_passthrough_single_call_no_retry_no_leak`, `test_ac4_nonzero_stderr_typed_code_passthrough_single_spawn` |
| AC-5 | F-078 | `test_target_desktop.py` | `test_ac5_three_windows_ambiguous_target_candidates_409` |
| AC-6 | F-078 | `test_target_desktop.py` | `test_ac6_ref_snapshot_project_boundaries_and_bad_args_zero_spawn` |
| AC-7 | F-078 | `test_target_desktop.py` | `test_ac7_adapter_for_desktop_persistence_and_safe_logging` |
| AC-8 | F-079 | `test_target_desktop_evidence.py` | `test_ac8_desktop_target_kinds_constant_and_legacy_profiles_unchanged` |
| AC-9 | F-079 | `test_target_desktop_evidence.py` | `test_ac9_evidence_profile_target_kind_mapping_and_pre_migration_db` |
| AC-10 | F-079 | `test_target_desktop_evidence.py` | `test_ac10_desktop_machine_checks_pass_fail_and_negative_control` |
| AC-11 | F-079 | `test_target_desktop_evidence.py` | `test_ac11_desktop_log_and_evidence_stay_clean_and_inside_root` |
| AC-12 | F-079 | `test_target_desktop_evidence.py` | `test_ac12_desktop_bundle_verify_sha256_and_incomplete_never_pass` |
