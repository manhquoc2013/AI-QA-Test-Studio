---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
inputs:
  - docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/feature-brief.md
  - docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/ba/00-lean-spec.md
  - docs/intel/_intake/TRI-1797929801218-4563.json
---

# QA Wave 1 Report — F-123 Desktop Accessibility Scan & Suite

## Scope and write boundary

- Authored: `services/agent-orchestrator/tests/test/test_target_desktop_scan.py` (new oracle),
  `docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/qa/acceptance-map.json`
  (10 entries, AC-13..AC-19), and this report.
- `feature-brief.md` `## Testing Strategy` could NOT be edited: the seat's write grant excludes
  `feature-brief.md` (only `qa/**` and this report were permitted). Test strategy lives here
  and in `acceptance-map.json`; the brief owner can copy it or widen the grant.
- No product source modified by this wave: `app/targets/desktop.py` still lacks
  `scan_desktop_app` (developer wave owns it). `app/agents/test_architect.py`,
  `app/generator/api_test.py`, `app/schemas/test_artifact.py` were not touched (BR-7).
  `migrations.py` (v10), `targets/core.py`, mobile/ios/web adapters, `crates/**`, `apps/**`
  untouched; no dependency added.

## Pinned acceptance seam (wave 1 oracle contract)

`app.targets.desktop.scan_desktop_app(conn, project_id=..., profile_id=..., settings=...,
max_states=15, max_depth=2, max_errors=3)` → `DesktopScanResult` with fields
`site_hash, page_count, element_count, flow_count, edge_count, case_count, suite_id,
truncated_reason`.

- Test fixture replaces only the `agent-desktop` boundary (`desktop._run_allowlisted` +
  `shutil.which`); the real `DesktopTargetAdapter`, `TargetCore` opt-in gate, `SiteModelStore`,
  `generate_all` / `persist_case_set`, v10 `test_suites` + `suite_cases` repository and
  `SettingsStore`/`TARGET_SETTING_KEYS` run.
- Artifact root derives from the project `workspace_path` as `TestArchitect.generate_artifacts`
  does (`canonical.artifact_root`); suite name is `desktop-scan:<profile_id>`.
- `settings` may be `None` (disabled) or a real `SettingsStore`; enabled via project-scope
  `targets.enabled=true`.

## AC → oracle map

| AC | Oracles | Technique |
|---|---|---|
| AC-13 | `test_ac13_opt_in_gate_profile_errors_and_tool_unavailable_zero_side_effects` | refusal paths: absent settings, default false, unknown profile 404, android profile 422, missing tool 503; zero spawn, zero rows, no artifacts; `TARGET_SETTING_KEYS` default false |
| AC-14 | `test_ac14_three_screen_scan_builds_site_model_flows_suite_and_cases` | 3-screen fixture: page/element/edge/flow/case counts, SiteModel v2 + hash, suite name + ordered membership, `cases/case_set.json` second oracle, artifacts exist |
| AC-15 | `test_ac15_bfs_edges_trigger_and_tap_role_filtering` | BFS depths, disabled/non-interactive excluded, textbox/combobox inventoried but never tapped, every observed transition is an edge with trigger, revisit no duplicate page |
| AC-16 | `test_ac16_budget_boundaries_truncated_reason_and_overrides` | boundary values `max_states` 15 vs 16, `max_depth` default 2 boundary and override, `max_errors` abort + under-limit continue |
| AC-17 | `test_ac17_zero_flow_scan_creates_no_empty_suite` | 0-flow model: no suite row, `case_count=0`, `suite_id` empty, SiteModel still saved |
| AC-18 | `test_ac18_rescan_is_idempotent_and_failed_rescan_keeps_previous_model` | rescan: stable hash, one SiteModel/suite, same ordered cases; mid-scan failure leaves previous SiteModel/suite intact |
| AC-19 | `test_ac19_frozen_contracts_result_shape_no_new_deps_offline_and_secret_masking` + 3 reused F-078 tests | result fields, F-078 envelope keys, closed error/status table, setting default, dependency snapshot, no vision/LLM source, socket-blocked scan, SecretMasker `PASSWORD` placeholder present and zero raw secret in model/artifacts |

Reused existing coverage (unchanged):
`tests/test/test_target_desktop.py::test_ac3_fixture_envelope_snapshot_id_flags_refs_and_150_cap`,
`::test_ac1_opt_in_default_false_target_disabled_403_zero_spawn`,
`::test_ac7_adapter_for_desktop_persistence_and_safe_logging`.

## Executed evidence (this wave, post-edit)

1. Lint gate — `cd services/agent-orchestrator && python -m ruff check app tests`
   → exit 0, `All checks passed!`.
2. New oracle file — `pytest tests/test/test_target_desktop_scan.py`
   (run receipt `run_call_00_64wku9OJMtXCeujwZzYs5500`)
   → **7 failed, 7 total**, every failure `AssertionError: seam
   app.targets.desktop.scan_desktop_app is not implemented yet (expected-red before dev)`.
   No harness/import errors after fixing fake tool directory creation.
3. Reused F-078 contract — `pytest tests/test/test_target_desktop.py`
   (run receipt `run_call_00_Zx5rVbFZ0on1cF6hejPL1281`) → **13 passed, 13 total**, exit 0.

Expected state at wave 1: acceptance oracle is red only on the missing developer seam; reused
F-078 coverage is green; lint is clean. Developer wave must make all 7 new tests pass.

## Assumptions and notes

- `assumption`: engineering-solution-designer runs in parallel and had not written
  `design/00-design-plan.md` when this wave ran; the oracle pins the natural seam above
  (keyword args, result attribute names, defaults from OD-2/OD-3/OD-4 and BR-4). If the design
  chooses different parameter names or a dict result, designer/developer/QA reconcile in the
  wave-2 delta rather than silently editing the oracle. Owner: engineering-solution-designer.
- `assumption`: scan writes generated artifacts under the project `workspace_path` via
  `canonical.artifact_root` (same as `TestArchitect.generate_artifacts`), not via an extra
  required argument. Owner can overturn by adding an optional `artifact_root` kwarg; tests
  still pass because the project workspace is seeded.
- `assumption`: `element_count` counts enabled interactive elements across all discovered
  pages; flow edges are stored per flow in SiteModel so AC-15 asserts distinct
  `(from_url, to_url, trigger.name)` triples rather than raw row count.
- `note`: `feature-brief.md` `## Testing Strategy` remains `(populated by qa stage)` because
  this seat may not edit `feature-brief.md`; the strategy is fully recorded in this report and
  `acceptance-map.json`.
- `note`: `ba/00-lean-spec.md` still says `SCHEMA_VERSION = 7` in the module lean spec while
  migrations are at v10; not edited by this stage.
- `note`: no code coverage gap for AC-13..AC-19; the only open item is the developer
  implementation of `scan_desktop_app` in `app/targets/desktop.py`.
