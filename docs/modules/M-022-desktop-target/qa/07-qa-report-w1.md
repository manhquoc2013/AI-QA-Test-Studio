---
verdict: Pass
stage: engineering-qa-engineer-wave-1
status: complete
wave: 1
module: M-022
inputs: [docs/intel/_intake/TRI-1797910185029-78ae.json]
---

# M-022 Desktop App Target — QA Wave 1 Report

## Oracles authored

Wave 1 acceptance oracles were derived from `ba/00-lean-spec.md`, the F-078/F-079
feature briefs, ADR-018/ADR-003/ADR-006 and `design/00-design-plan.md` (D-1..D-5).

- **F-078 — Desktop Target Adapter (AC-1..AC-7):**
  `services/agent-orchestrator/tests/test/test_target_desktop.py` — pure-Python
  fixture envelopes plus stubbed `_run_allowlisted`/subprocess and injected
  `tool_probe`; no real desktop app, no `agent-desktop` binary, no network.
- **F-079 — Desktop Evidence & Checks (AC-8..AC-12):**
  `services/agent-orchestrator/tests/test/test_target_desktop_evidence.py` —
  exercises real `EvidenceStore`, `CampaignService` and `evaluate_machine_checks`
  against a migrated SQLite connection and real evidence directories.

## AC oracle table

| AC | Feature | File | Test function | Contract pinned |
|---|---|---|---|---|
| AC-1 | F-078 | `test_target_desktop.py` | `test_ac1_opt_in_default_false_target_disabled_403_zero_spawn`, `test_ac1_core_act_refuses_when_targets_enabled_revoked_zero_spawn` | `targets.enabled` default false; `TARGET_DISABLED` 403 before spawn on snapshot and act; 0 subprocess |
| AC-2 | F-078 | `test_target_desktop.py` | `test_ac2_missing_binary_tool_unavailable_503_zero_spawn`, `test_ac2_probed_missing_or_non_executable_path_tool_unavailable_503`, `test_ac2_act_missing_binary_tool_unavailable_503_zero_spawn`, `test_ac2_spawn_oserror_maps_to_tool_unavailable_503` | Missing/non-runnable binary or spawn `OSError` → `TOOL_UNAVAILABLE` 503 in `ERROR_CODES`, 0 spawn, no fallback |
| AC-3 | F-078 | `test_target_desktop.py` | `test_ac3_fixture_envelope_snapshot_id_flags_refs_and_150_cap`, `test_ac3_live_snapshot_runs_agent_desktop_once` | `target-snapshot/1` shape, fixture `snapshot_id`/`truncated`/`complete` kept, refs `@<sid>:eN`, 150-node cap, one tool call |
| AC-4 | F-078 | `test_target_desktop.py` | `test_ac4_typed_error_passthrough_single_call_no_retry_no_leak`, `test_ac4_nonzero_stderr_typed_code_passthrough_single_spawn` | `STALE_REF`/`AMBIGUOUS_TARGET` pass through (409), exactly one call, no retry, masked message without raw tree |
| AC-5 | F-078 | `test_target_desktop.py` | `test_ac5_three_windows_ambiguous_target_candidates_409` | 3 windows → `AMBIGUOUS_TARGET` 409 with `details.candidates` = 3 stable ids; no auto-pick |
| AC-6 | F-078 | `test_target_desktop.py` | `test_ac6_ref_snapshot_project_boundaries_and_bad_args_zero_spawn` | Wrong/unknown sid or other project → `STALE_REF` 409 without spawn; malformed ref/action/args → `INVALID_ARGS` 422 without spawn |
| AC-7 | F-078 | `test_target_desktop.py` | `test_ac7_adapter_for_desktop_persistence_and_safe_logging` | `TargetCore` loads `DesktopTargetAdapter`; snapshot persisted + `ui_tree.json`; metadata-only log; masking; ipc schema/Rust unchanged; no new deps/vision |
| AC-8 | F-079 | `test_target_desktop_evidence.py` | `test_ac8_desktop_target_kinds_constant_and_legacy_profiles_unchanged` | `DESKTOP_TARGET_KINDS == ("screenshot","log","ui_tree")`; legacy constants unchanged; no ladder step added (repo schema v9) |
| AC-9 | F-079 | `test_target_desktop_evidence.py` | `test_ac9_evidence_profile_target_kind_mapping_and_pre_migration_db` | `_evidence_profile`: desktop → `DESKTOP_TARGET_KINDS`, android/ios → `MOBILE_TARGET_KINDS`, command → `PROCESS_EVIDENCE_KINDS`, else `V2_KINDS`; missing table → `V2_KINDS` |
| AC-10 | F-079 | `test_target_desktop_evidence.py` | `test_ac10_desktop_machine_checks_pass_fail_and_negative_control` | `role_state` (+ existing checks) fail → `FAIL` despite exit 0; `check_results_json` persisted; no specs → `None` |
| AC-11 | F-079 | `test_target_desktop_evidence.py` | `test_ac11_desktop_log_and_evidence_stay_clean_and_inside_root` | No raw snapshot/tree in app log (metadata only); secrets masked; evidence written under root via `EvidenceStore` |
| AC-12 | F-079 | `test_target_desktop_evidence.py` | `test_ac12_desktop_bundle_verify_sha256_and_incomplete_never_pass` | Bundle verify with `required=DESKTOP_TARGET_KINDS`: complete on match; missing/tampered → incomplete, never PASS |

## Run

- New oracle suite: `python -m pytest tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
  (cwd `services/agent-orchestrator`) → **18 passed**.
- `acceptance-map.json` records 12/12 criteria `pass` at revision
  `1da95b660b65388a506c4fac1d0d3411bb3af38f`.
