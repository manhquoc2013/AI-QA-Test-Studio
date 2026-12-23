---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
generated-at: 2026-12-23
rework: 6
inputs: [feature-brief.md, ba/00-lean-spec.md, design/00-design-plan.md, _state.md]
---

# QA Wave 1 Report — F-123 Desktop Accessibility Scan & Suite

## Scope and write boundary
- Owned: `services/agent-orchestrator/tests/test/test_target_desktop_scan.py`, `qa/acceptance-map.json` (10 entries, unchanged — no test name changed), this report. Product sources (`app/targets/desktop.py`, `test_architect.py`, `api_test.py`, `test_artifact.py`), migrations, adapters and design plan untouched; no new dependency.
- `feature-brief.md` `## Testing Strategy` not edited (BA-owned); strategy lives here and in `acceptance-map.json`.

## Rework 6 — AC-19 vision-off oracle (F-123/F-124 settlement)
BA settled `SPEC_CONTRADICTION` F-123/F-124 keeping AC ids: `feature-brief.md:37` (AC-18(c)) and `:38` (AC-19) condition the zero screenshot/vision/LLM/network invariant on vision off/default and permit the additive, keyword-only, default-off F-124 hook `vision_assist=None` on `scan_desktop_app` (owned M-025/F-124, commit `d5a1c7406`).
- Removed source-text assertion `assert "app.vision" not in source` (old lines 782-783) that contradicted the settled hook.
- Added behavioural vision-off assertions in `test_ac19_*` against the real F-124 gate: signature `vision_assist` is `KEYWORD_ONLY` with default `None`; spied `VisionPolicy.evaluate` for a scan containing an unnamed clickable button (`clickable=True`, `bounds_px=[10,10,80,30]`, so `has_unnamed_interactive_node` reaches the hook) → every decision `allowed is False` / `refusal == "VISION_DISABLED"` (`app/vision/policy.py:246-253`); `VisionCapturePipeline.capture_redacted` raises if called; `socket.socket.connect` blocked; scan still completes (`page_count == 2`, `error_count == 0`), 0 `vision_traces` rows, any `vision_assist` summary `calls == 0`.
- Kept no-LLM-runtime source assertions on `desktop.py` (`AgentRuntime`, `autogen`, `openai`). No other AC-13..AC-18 oracle semantics changed; no product source or design plan edited.

## Pinned acceptance seam
`app.targets.desktop.scan_desktop_app(conn, project_id=..., profile_id=..., settings=..., max_states=15, max_depth=2, max_errors=3, vision_assist=None)` → `DesktopScanResult` (10 required fields: `site_hash, page_count, element_count, flow_count, edge_count, case_count, suite_id, truncated_reason, error_count, error_code`; optional additive `vision_assist`).
Fixture replaces only the `agent-desktop` boundary (`desktop._run_allowlisted` + `shutil.which`); real `DesktopTargetAdapter`, `TargetCore` opt-in gate, `SiteModelStore`, `generate_all`/`persist_case_set`, v10 `test_suites`/`suite_cases` repository and `SettingsStore`/`TARGET_SETTING_KEYS` run. Suite name `desktop-scan:<profile_id>`; `settings=None` ⇒ disabled.

## AC → oracle map
| AC | Oracle (`test_target_desktop_scan.py`) | Technique |
|---|---|---|
| AC-13 | `test_ac13_opt_in_gate_profile_errors_and_tool_unavailable_zero_side_effects` | absent/false settings, unknown profile 404, android 422, missing tool 503; zero spawn/rows/artifacts; default false |
| AC-14 | `test_ac14_three_screen_scan_builds_site_model_flows_suite_and_cases` | counts, SiteModel hash, suite name + ordered membership, `cases/case_set.json` second oracle |
| AC-15 | `test_ac15_bfs_edges_trigger_and_tap_role_filtering` | BFS depths, disabled/non-interactive excluded, textbox/combobox never tapped, edge trigger, revisit no dup |
| AC-16 | `test_ac16_budget_boundaries_truncated_reason_and_overrides` | `max_states` 15/16, `max_depth` override, `max_errors` vs under-limit; mid-scan snapshot/`TOOL_UNAVAILABLE`/relocation partial ⇒ no DB write |
| AC-17 | `test_ac17_zero_flow_scan_creates_no_empty_suite` | 0 flow: no suite, `case_count=0`, `suite_id=None`, SiteModel saved |
| AC-18 | `test_ac18_rescan_is_idempotent_and_failed_rescan_keeps_previous_model` | rescan stable hash, 1 SiteModel/suite, same ordered cases; failed rescan (main-loop + relocation + relocation tool loss) typed partial keeps prior state |
| AC-19 | `test_ac19_frozen_contracts_result_shape_no_new_deps_offline_and_secret_masking` + 3 reused F-078 tests | 10 result fields, envelope keys, closed error/status table, deps, no LLM runtime, behavioural vision-off, `PASSWORD` placeholder, zero raw secret in rows/artifacts |

Reused unchanged: `test_target_desktop.py::test_ac3_fixture_envelope_snapshot_id_flags_refs_and_150_cap`, `::test_ac1_opt_in_default_false_target_disabled_403_zero_spawn`, `::test_ac7_adapter_for_desktop_persistence_and_safe_logging`.

## Executed evidence (HEAD cdb627e1a, rework 6)
1. Baseline `pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` (cwd `services/agent-orchestrator`, receipt `run_call_00_smbgXYMJ7tfGSVfx8pwy3335`) → exit 1, 24 passed, 1 failed at `test_target_desktop_scan.py:783` `assert "app.vision" not in source`.
2. Post-change same command (receipt `run_call_00_h1Rj0NH6FpcG20jOBV6X5287`) → exit 0, **25 passed, 25 total**.
3. `cd services/agent-orchestrator && python -m ruff check app tests` (lint tool) → exit 0, `All checks passed!`
4. `python scripts/check_layers.py` (workspace root) → exit 0, `check_layers: OK - 225 file(s) scanned, imports clean`.
5. `qa/acceptance-map.json` re-read: 10 entries, 7 new names intact + 3 reused F-078 — no update required.

## Assumptions and notes
- `assumption`: `element_count` counts enabled interactive elements across discovered pages; edges asserted as distinct `(from_url, to_url, trigger.name)` triples.
- `note`: vision-off oracle depends on F-124 policy refusal code `VISION_DISABLED` and `VisionCapturePipeline.capture_redacted` (`app/vision/policy.py:246-253`, `app/vision/scan_assist.py:616-621`); an F-124 rename needs oracle sync.
- `note`: `_TRUNCATION`/fatal `truncated_reason` enum mismatch owned by solution-designer/business-analyst; oracle pins `error_code` for fatal partials.
- `note`: module-level `docs/modules/M-022-desktop-target/ba/00-lean-spec.md` still mentions v7 schema — outside this dispatch (owner business-analyst).
- Journal line (write scope excludes `docs/JOURNAL.md`): `F-123 QA wave-1: AC-19 oracle relaxed to behavioural vision-off per F-123/F-124 settlement (default-off kw-only vision_assist hook, VISION_DISABLED gate, zero capture/traces, sockets blocked); three-file pytest 25 passed; ruff + check_layers clean.`
