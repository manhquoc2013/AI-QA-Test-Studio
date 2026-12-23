---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
generated-at: 2026-12-23T03:00:00Z
rework: 2
inputs: [feature-brief.md, ba/00-lean-spec.md, design/00-design-plan.md, TRI-1797929801218-4563.json]
---

# QA Wave 1 Report — F-123 Desktop Accessibility Scan & Suite

## Scope and write boundary
- Owned: `tests/test/test_target_desktop_scan.py` (7 oracles, AC-13..AC-19), `qa/acceptance-map.json` (10 entries: 7 new + 3 reused F-078), this report. Product sources untouched (BR-7: `app/targets/desktop.py` delivered by dev at `51c09df91`; `test_architect.py`, `api_test.py`, `test_artifact.py`, `migrations.py`, `core.py`, mobile/ios/web adapters, `apps/**`, `crates/**` unchanged; no new dependency).
- `feature-brief.md` `## Testing Strategy` not edited (seat grant excludes it); strategy lives here and in `acceptance-map.json`.

## Pinned acceptance seam
`app.targets.desktop.scan_desktop_app(conn, project_id=..., profile_id=..., settings=..., max_states=15, max_depth=2, max_errors=3)` → `DesktopScanResult(site_hash, page_count, element_count, flow_count, edge_count, case_count, suite_id, truncated_reason, error_count, error_code)`.
Fixture replaces only the `agent-desktop` boundary (`desktop._run_allowlisted` + `shutil.which`); real `DesktopTargetAdapter`, `TargetCore` opt-in gate, `SiteModelStore`, `generate_all`/`persist_case_set`, v10 `test_suites`/`suite_cases` repository and `SettingsStore`/`TARGET_SETTING_KEYS` run. Artifact root via `canonical.artifact_root`; suite name `desktop-scan:<profile_id>`; `settings=None` ⇒ disabled.

## Rework fix (attempt 2)
- Defect: `test_target_desktop_scan.py:753` called `json.dumps(list(_suites(conn)), ensure_ascii=False)` on `_NamedRow` rows (`open_connection` row factory, not JSON-serializable) → `TypeError` for any correct implementation.
- Fix: `suite_rows = [list(row) for row in _suites(conn)]`; `assert secret not in json.dumps(suite_rows, ensure_ascii=False)`. AC-13..AC-19 semantics unchanged (same leak oracle). Diff: `1 file changed, 2 insertions(+), 1 deletion(-)`.

## BA rework review (attempt 3)
- BA rework updated `feature-brief.md` + `ba/00-lean-spec.md` only (no source/tests): AC-13..AC-19 ids kept stable and aligned with design S1-S4d + this oracle; `DesktopScanResult` now lists 10 fields incl. `error_code`/`error_count`; enum `truncated_reason`, `TAP_ROLES={button,link,checkbox,radio}` + role aliases, `criteria_json`, mid-scan partial-no-DB, OD-1..OD-5 settled. Earlier assumptions resolved (field names accepted, `SCHEMA_VERSION=10` stated in feature lean spec). Oracle and `acceptance-map.json` need no change; existing 7 oracles cover the AC behaviors and source inspection confirms the added brief details exist in `desktop.py` (`_ROLE_ALIASES`, `_TRUNCATION`, `criteria_json`). Residual fine-grained assertions (alias/ambiguous/flow-name) are a wave-2 recommendation, not a coverage gap for the AC outcomes.

## AC → oracle map
| AC | Oracle | Technique |
|---|---|---|
| AC-13 | `test_ac13_opt_in_gate_profile_errors_and_tool_unavailable_zero_side_effects` | absent/false settings, unknown profile 404, android 422, missing tool 503; zero spawn/rows/artifacts; `TARGET_SETTING_KEYS` default false |
| AC-14 | `test_ac14_three_screen_scan_builds_site_model_flows_suite_and_cases` | 3-screen fixture: counts, SiteModel hash, suite name + ordered membership, `cases/case_set.json` second oracle |
| AC-15 | `test_ac15_bfs_edges_trigger_and_tap_role_filtering` | BFS depths, disabled/non-interactive excluded, textbox/combobox never tapped, edge trigger, revisit no dup page |
| AC-16 | `test_ac16_budget_boundaries_truncated_reason_and_overrides` | `max_states` 15/16, `max_depth` 2 boundary + override, `max_errors` (`truncated_reason == "max_errors"`) vs under-limit, `TOOL_UNAVAILABLE` partial |
| AC-17 | `test_ac17_zero_flow_scan_creates_no_empty_suite` | 0 flow: no suite, `case_count=0`, `suite_id` empty, SiteModel saved |
| AC-18 | `test_ac18_rescan_is_idempotent_and_failed_rescan_keeps_previous_model` | rescan stable hash, 1 SiteModel/suite, same ordered cases; mid-scan failure keeps prior |
| AC-19 | `test_ac19_frozen_contracts_result_shape_no_new_deps_offline_and_secret_masking` + 3 reused F-078 tests | result fields, envelope keys, closed error/status table, deps, no vision/LLM, socket blocked, `PASSWORD` placeholder, zero raw secret in model/suite rows/artifacts |

Reused unchanged in `qa/acceptance-map.json`: `test_target_desktop.py::test_ac3_fixture_envelope_snapshot_id_flags_refs_and_150_cap`, `::test_ac1_opt_in_default_false_target_disabled_403_zero_spawn`, `::test_ac7_adapter_for_desktop_persistence_and_safe_logging`.

## Executed evidence (post-fix, against `51c09df91`)
1. `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` → exit 0, **25 passed** (receipt `run_call_00_pA5PjuBtQchHCwZLIxTh4299`; 7 new + 13 + 5).
2. `cd services/agent-orchestrator && python -m ruff check app tests` → exit 0, `All checks passed!`.

## Assumptions and notes
- `assumption`: `elements` counts enabled interactive elements across discovered pages; edges asserted as distinct `(from_url, to_url, trigger.name)` triples.
- `note`: serialize SQLite rows via `[list(row) for row in rows]` because `open_connection` uses `_NamedRow` (not JSON-serializable).
- `note`: feature lean spec states `SCHEMA_VERSION=10`; module-level `docs/modules/M-022-desktop-target/ba/00-lean-spec.md` still mentions v7 and stays outside this feature dispatch (owner: business-analyst).
