---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
head-revision: 6cf281fcb7a4b3793a50619cddf3baf8f74f4aff
validation-revision: 6cf281fcb7a4b3793a50619cddf3baf8f74f4aff
generated-at: 2026-12-23T12:30:00Z
inputs:
  - feature-brief.md (AC-21..AC-27)
  - design/00-design-plan.md (D1..D6)
  - qa/07-qa-report-w1.md
  - qa/acceptance-map.json (21 entries)
  - dev/05-dev-w1-F-124-vision-assisted-scan.md
  - reviewer/08-review-report.md
  - services/agent-orchestrator/app/vision/scan_assist.py
  - services/agent-orchestrator/app/vision/__init__.py
  - services/agent-orchestrator/app/targets/desktop.py
  - services/agent-orchestrator/tests/test/test_vision_scan_assist.py
  - docs/intel/_intake/TRI-1797929801218-4563.json
---

# F-124 — QA Wave 2 (re-run) — Verification Battery

Re-run on validation revision `6cf281fcb7a4b3793a50619cddf3baf8f74f4aff` (HEAD).
`git diff --stat 6cf281fcb --` over `app/vision`, `app/targets/desktop.py`, both
F-124/F-123 test files, `app/storage/migrations.py`, `app/settings/registry.py`,
`app/evidence/store.py` and `apps/desktop-ui` is empty, so the executed bytes equal the
validation revision. F-123's committed `87bdfdf56` (`_scan_desktop_app` `truncated_reason`
enum mapping) is unrelated to the F-124 vision hook and `test_target_desktop_scan.py`
stays 7/7 green.

## Verdict: **Pass**

All F-124 oracles (8/8), reused F-086/F-087/F-088 suites (21/21) and the F-123 desktop
suite (7/7) are green; ruff clean; `check_layers.py` OK; frozen surfaces hold (schema v10,
registry keys, `V2_KINDS`, no IPC/migration/Rust diff). Reviewer blocker
`VISION_ENVELOPE_REDACTION_DROPPED` remains closed by `_EnvelopeRedactionSeam` and
`test_ac27_envelope_only_redaction_raw_capture_seam`.

## Executed receipts (fresh, this run)

| # | Command (cwd) | Result | Exit |
|---|---|---|---|
| R1 | `python -m pytest tests/test/test_vision_scan_assist.py -q` (`services/agent-orchestrator`) — `test_runner` receipt `run_call_00_nNxQHUAtE6AcIBspQZpa0872` | **8 passed**, 8 total (3.47s) | 0 |
| R2 | `python -m pytest tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py -q` (`services/agent-orchestrator`) — receipt `run_call_01_vWPyU1UmvyUTS0oIN1Ns9807` | **21 passed**, 21 total (7.05s) | 0 |
| R3 | `python -m pytest tests/test/test_target_desktop_scan.py -q` (`services/agent-orchestrator`) — receipt `run_call_02_NcPy4fyi1OvGYRZlyKby6253` | **7 passed**, 7 total (3.96s) | 0 |
| R4 | `python -m ruff check app tests` (`services/agent-orchestrator`) | `All checks passed!` | 0 |
| R5 | `python scripts/check_layers.py` (repo root) | `check_layers: OK — 235 file(s) scanned, imports clean` | 0 |

Frozen surfaces: `SCHEMA_VERSION = 10` (`app/storage/migrations.py:39`; asserted at
`tests/test/test_vision_scan_assist.py:539`), `targets.enabled` + 6 existing `vision.*`
keys (`test_vision_scan_assist.py:540-542`), `V2_KINDS` unchanged
(`app/evidence/store.py:127`), no diff in `apps/desktop-ui` or migrations.

## AC-21..AC-27 verification table

All 21 `qa/acceptance-map.json` entries (unchanged) execute in R1–R3.

| AC | F-124 oracle (R1) | Reused coverage (R2/R3) | Verdict |
|---|---|---|---|
| AC-21 | `test_ac21_disabled_no_capture_no_row_same_model` | `test_f086_ac1`, `test_f086_ac2`, `test_f086_ac6`, `test_f087_ac11`, `test_f088_ac20`, `test_ac19_frozen_contracts_result_shape_no_new_deps_offline_and_secret_masking` | **PASS** |
| AC-22 | `test_ac22_trigger_once_row_identity_and_redacted_payload` | `test_f086_ac3_budget_step_run_and_live_ceiling_change`, `test_f087_ac9_redaction_pixels_text_mask_leak_scan_and_fail_closed` | **PASS** |
| AC-23 | `test_ac23_accept_region_adds_element_after_a11y_and_in_suite` | — | **PASS** |
| AC-24 | `test_ac24_rejections_leave_page_unchanged` | — | **PASS** |
| AC-25 | `test_ac25_model_reply_is_data` | `test_f088_ac17_no_healing_patches_no_diff_no_source_change`, `test_f088_ac19_model_output_is_data_not_authority_and_raw_html_rejected` | **PASS** |
| AC-26 | `test_ac26_failure_outcomes_one_row_no_raise` | `test_f086_ac5_ladder_kill_switch_and_fail_closed_settings`, `test_f086_ac7_missing_binding_and_internal_errors_fail_closed_without_raising` | **PASS** |
| AC-27 | `test_ac27_zero_leak_scan_assist`, `test_ac27_envelope_only_redaction_raw_capture_seam` | `test_f087_ac13_pre_call_order_mask_compress_budget_gate_then_adapter` | **PASS** |

## Cross-lane notes

- F-123's former `assert "app.vision" not in source` guard (previously at `:783`) was
  relaxed and is no longer present on `6cf281fcb` (the test now imports `app.vision` at
  `test_target_desktop_scan.py:800-801`); the suite is 7/7 green here. AC-16/AC-18
  relocation oracles remain F-123-owned; no F-123 file edited.

## Residual risks / gaps

- **Deferred (not run):** `powershell -NoProfile -File scripts/test-all.ps1` — whole-repo
  gate across all lanes; owned by the orchestrator's project gate, not this seat.
- **Non-blocking reviewer suggestions (left as-is):** `scan_assist.py:367-377` locator
  `unique` for assisted role+name counts a11y elements only; `scan_assist.py:632-802`
  `_insert` return unchecked on refusal/capture/adapter failure branches. Owner:
  backend-developer (S1/S2 in `reviewer/08-review-report.md`).
- **Design R2/R3:** page assist summary is in-memory only (persisted evidence = `elements`
  + `vision_traces` rows); `source`/`bbox_px` not persisted; android hook parity proven only
  via android-shaped envelopes (F-122 hook still open).
- **Scope:** only `qa/07-qa-report-w2.md` written; no `app/**`, tests, F-123 files,
  `feature-brief.md` or `_state.md` edited; no git commit run.
