---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
head-revision: 5914968fe1a19f9fb405518215be04bb38595d18
validation-revision: 5914968fe1a19f9fb405518215be04bb38595d18
generated-at: 2026-12-23T12:10:00Z
inputs:
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/feature-brief.md (AC-21..AC-27)
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/design/00-design-plan.md (D1..D6, #seams-and-contracts)
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/qa/07-qa-report-w1.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/qa/acceptance-map.json (21 entries)
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/dev/05-dev-w1-F-124-vision-assisted-scan.md
  - docs/intel/_intake/TRI-1797929801218-4563.json
  - services/agent-orchestrator/app/vision/scan_assist.py
  - services/agent-orchestrator/app/vision/__init__.py
  - services/agent-orchestrator/app/targets/desktop.py
  - services/agent-orchestrator/tests/test/test_vision_scan_assist.py
---

# F-124 — QA Wave 2 (WO-f124-verify) — Verification Battery

Fresh battery executed on validation candidate `5914968fe1a19f9fb405518215be04bb38595d18`
(HEAD at dispatch and throughout the run). Commands run from `services/agent-orchestrator`
unless stated otherwise.

Whole-tree `git status --porcelain`: **empty** before the battery and **empty** after the
battery — no tracked file (including `docs/intel/_run-claim.json`) was modified while this
seat ran. `git diff --stat c18930e6da161e7f70ebe52ced7001c2cab0d6bb..HEAD` over
`services/agent-orchestrator/app/**`, `app/storage/migrations.py`, `app/settings/registry.py`,
`apps/desktop-ui` and the six F-123/F-086/F-087/F-088/F-124 test files is empty: the
code under test is byte-identical to the prior wave-2 candidate.

## Verdict: **Pass**

F-124 oracles 8/8, reused F-086/F-087/F-088 vision suites 21/21, F-123 desktop scan suite 7/7;
ruff clean; `check_layers.py` OK; frozen surfaces hold (`SCHEMA_VERSION = 10`,
`app/settings/registry.py` and `apps/desktop-ui` IPC unchanged, `V2_KINDS` unchanged, no new
deps/setting keys).

## Executed receipts (fresh, this run, revision `5914968fe`)

| # | Command (cwd) | Result | Exit |
|---|---|---|---|
| R1 | `python -m pytest tests/test/test_vision_scan_assist.py -q` (`services/agent-orchestrator`) — typed receipt `run_call_00_KxLsK13urWktr0NnMjIy2126` (4.32s) | **8 passed**, 8 total | 0 |
| R2 | `python -m pytest tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py -q` (`services/agent-orchestrator`) — typed receipt `run_call_00_Rvnb7nNmBefdYEf1wae56945` (5.03s) | **21 passed**, 21 total | 0 |
| R3 | `python -m pytest tests/test/test_target_desktop_scan.py -q` (`services/agent-orchestrator`) — typed receipt `run_call_01_G9YcXi4Ch5MSJcTKyT0c8366` (4.14s) | **7 passed**, 7 total | 0 |
| R4 | `python -m ruff check app tests` (`services/agent-orchestrator`) | `All checks passed!` | 0 |
| R5 | `python scripts/check_layers.py` (repo root) | `check_layers: OK — 235 file(s) scanned, imports clean` | 0 |

Frozen surfaces: `SCHEMA_VERSION = 10` (`app/storage/migrations.py:39`; asserted by the
AC-21 oracle inside `tests/test/test_vision_scan_assist.py`); no diff under
`app/storage/migrations.py`, `app/settings/registry.py` or `apps/desktop-ui` vs the prior
wave-2 candidate `c18930e6d`; `V2_KINDS` unchanged (covered by `test_f087_ac11` /
`test_f088_ac20`). No runtime dependency or setting key added (AC-21 oracle §frozen surfaces).

## AC-21..AC-27 verification table

All 21 `qa/acceptance-map.json` entries (unchanged this round — no mapping change needed)
execute in R1–R3.

| AC | F-124 oracle (R1) | Reused coverage (R2/R3) | Verdict |
|---|---|---|---|
| AC-21 | `test_ac21_disabled_no_capture_no_row_same_model` | `test_f086_ac1_settings_keys_defaults_validation_and_shipped_composition`, `test_f086_ac2_default_off_kill_switch_zero_capture_outbound_and_rows`, `test_f086_ac6_trace_contract_closed_outcomes_cascade_and_frozen_schema`, `test_f087_ac11_no_dom_no_image_persistence_and_frozen_artifacts`, `test_f088_ac20_end_to_end_trace_contract_and_frozen_surfaces`, `test_ac19_frozen_contracts_result_shape_no_new_deps_offline_and_secret_masking` | **PASS** |
| AC-22 | `test_ac22_trigger_once_row_identity_and_redacted_payload` | `test_f086_ac3_budget_step_run_and_live_ceiling_change`, `test_f087_ac9_redaction_pixels_text_mask_leak_scan_and_fail_closed` | **PASS** |
| AC-23 | `test_ac23_accept_region_adds_element_after_a11y_and_in_suite` | — | **PASS** |
| AC-24 | `test_ac24_rejections_leave_page_unchanged` | — | **PASS** |
| AC-25 | `test_ac25_model_reply_is_data` | `test_f088_ac17_no_healing_patches_no_diff_no_source_change`, `test_f088_ac19_model_output_is_data_not_authority_and_raw_html_rejected` | **PASS** |
| AC-26 | `test_ac26_failure_outcomes_one_row_no_raise` | `test_f086_ac5_ladder_kill_switch_and_fail_closed_settings`, `test_f086_ac7_missing_binding_and_internal_errors_fail_closed_without_raising` | **PASS** |
| AC-27 | `test_ac27_zero_leak_scan_assist`, `test_ac27_envelope_only_redaction_raw_capture_seam` | `test_f087_ac13_pre_call_order_mask_compress_budget_gate_then_adapter` | **PASS** |

## Cross-lane notes (F-123, not edited here)

- F-123's former `tests/test/test_target_desktop_scan.py:783` assertion
  (`assert "app.vision" not in source`) was relaxed in the F-123 lane; the suite is
  7/7 green on this revision (R3).
- AC-16/AC-18 relocation oracles remain F-123-owned. No F-123 file was edited by this seat.

## Residual risks / gaps

- **Deferred (not run by this seat):** `powershell -NoProfile -File scripts/test-all.ps1`
  — whole-repo gate across all lanes; owned by the orchestrator's project gate.
- **Non-blocking reviewer suggestions (left as-is):** `scan_assist.py:367-377` locator
  `unique` for assisted role+name counts a11y elements only; `scan_assist.py:632-802`
  `_insert` return unchecked on refusal/capture/adapter failure branches. Owner:
  backend-developer.
- **Design R2/R3:** page assist summary is in-memory only (persisted evidence = `elements`
  + `vision_traces` rows); `source`/`bbox_px` not persisted; mobile hook parity proven
  only via android-shaped envelopes (F-122 hook still open).
- **Scope:** only `qa/07-qa-report-w2.md` written; `qa/acceptance-map.json` unchanged;
  no `app/**`, tests, F-123 files, `feature-brief.md` or `_state.md` edited; no git
  commit run. Whole-tree `git status --porcelain` was empty before and after the battery.
