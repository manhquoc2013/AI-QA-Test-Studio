---
module: M-013
feature: F-119
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
validation_revision: a80a9bc29d98a2deab8e57c2b3ec73fce06f60fc
head-at-verify: a80a9bc29d98a2deab8e57c2b3ec73fce06f60fc
verdict: Pass
depends-on: feature-brief.md; ba/00-lean-spec.md; design/00-design-plan.md; dev/05-dev-w1-f-119-recurrent-failure-healing.md; qa/07-qa-report-w1.md; qa/acceptance-map.json
---
# QA Wave 2 — F-119 Recurrent Failure Self-Healing

**Scope**: `WO-f119-verify` only; no file edited except this report. Validation revision = `git rev-parse HEAD` = `a80a9bc29d98a2deab8e57c2b3ec73fce06f60fc` (recorded in `validation_revision` and `head-at-verify` above). Drift check `git diff --stat c18930e6d HEAD -- services/agent-orchestrator/app/agents/recurrent_healer.py services/agent-orchestrator/app/agents/runner_healer.py services/agent-orchestrator/app/repository/repository.py services/agent-orchestrator/tests/test/test_f119_recurrent_failure_healing.py` is empty — F-119 source and oracle are byte-identical to the reviewed base. `docs/intel/_gates.json` carries `white_box_scopes.F-119` over `test_f119_recurrent_failure_healing.py` plus the 7 regression files.
## Receipts (cwd `services/agent-orchestrator` unless noted)
| Check | Receipt | Result |
|---|---|---|
| `python -m pytest tests/test/test_f119_recurrent_failure_healing.py -v` (oracle, AC-61..AC-67) | `run_call_00_fVT3UovGNhvHQOoZpY5o8885` | exit 0 — 19 passed / 19 total (5.13 s) |
| Declared 7-file regression suite (`test_f045_runner_healer`, `test_f046_analyzer`, `test_f047_optimizer`, `test_f047_evidence_v2`, `test_f052_campaign_lifecycle`, `test_f053_verdict_rules`, `test_f053_frozen_oracle`) | `run_call_00_bvXE0rxgXDgj17ryKIRG8665` | exit 0 — 83 passed / 83 total (13.23 s) |
| `python -m ruff check app tests` | lint call on this revision | exit 0 — `All checks passed!` |
| `python scripts/check_layers.py` (repo root) | bash call on this revision | exit 0 — `check_layers: OK — 235 file(s) scanned, imports clean` |

`test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` passed inside `run_call_00_bvXE0rxgXDgj17ryKIRG8665`; no single-test re-run needed.

## AC-61..AC-67 measured-PASS bullets (oracle `run_call_00_fVT3UovGNhvHQOoZpY5o8885`, 19/19)
- **AC-61** PASS — `test_ac61_failure_signature_normalises_error_kind_and_whitespace`, `test_ac61_detect_recurrent_requires_three_equal_runs_and_returns_latest_refs`, `test_ac61_runner_reports_recurrent_classification_with_resolvable_evidence_refs`: 3-FAIL identical normalised streak yields one classification with label ∈ {`locator`, `logic`, `data`}, latest `run_id`, resolvable `evidence_refs`.
- **AC-62** PASS — `test_ac62_detect_recurrent_rejects_short_broken_or_mismatched_streaks`, `test_ac62_list_case_runs_orders_latest_three_oldest_to_newest`, `test_ac62_runner_emits_no_classification_below_threshold_or_after_pass`: fewer than 3 FAIL runs, a PASS in the window, or mismatched signatures yields no classification and no `healing_patches` row.
- **AC-63** PASS — `test_ac63_classify_routes_locator_label_to_delegation_and_keeps_thresholds`, `test_ac63_runner_delegates_locator_streak_without_logic_or_data_patch`: `locator` delegates to the F-045/F-046 path with 0.65/0.85 thresholds, `max_attempts` and `PENDING_APPROVAL` unchanged, no `logic`/`data` row.
- **AC-64** PASS — `test_ac64_classify_and_build_logic_patch_targets_single_step_with_masked_diff`, `test_ac64_runner_persists_logic_patch_envelope_pending_and_keeps_payload_unchanged`: one `logic` row targeting `step:<n>` in `PENDING_APPROVAL`, listable via `list_healing_patches`, status-changeable via `set_healing_patch_status`, verdict stays `FAIL`, payload unchanged.
- **AC-65** PASS — `test_ac65_classify_and_build_data_patch_targets_single_key_and_masks_secret`, `test_ac65_runner_persists_data_patch_envelope_pending_and_keeps_test_data_unchanged`: one `data` row targeting a `test_data` key in `PENDING_APPROVAL` with masked diff, verdict stays `FAIL`, stored `test_data` unchanged.
- **AC-66** PASS — `test_ac66_classify_and_build_reject_unmappable_or_invalid_proposals`, `test_ac66_runner_reports_insufficient_evidence_for_tampered_bundle_without_row`, `test_ac66_runner_reports_insufficient_evidence_for_unknown_step_without_row`: tampered/missing bundle or unknown step fails closed with no classification and no row.
- **AC-67** PASS — `test_ac67_insert_repeat_healing_patch_dedupes_pending_same_kind_and_signature`, `test_ac67_repeat_patch_validation_and_ownership_guards`, `test_ac67_list_and_set_status_decode_repeat_envelope_and_keep_legacy_ten_key_shape`, `test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one`: at most one `PENDING_APPROVAL` row per (case, kind, signature), repeat trigger keeps row count 1, legacy `locator` rows keep the 10-key shape.

All 19 oracle functions map to AC-61..AC-67 in `qa/acceptance-map.json`; 19/19 green. Regression 83/83 green (includes `test_f053_frozen_oracle.py`). Ruff and check_layers exit 0.

## Gaps / notes
- note: plan path `tests/test/test_healing_patch_persistence.py` is `tests/test_healing_patch_persistence.py`; declared 7-file suite is the authoritative regression battery.
- risk: real-runner oracle tests can hit the known `qa-runner-mcp-flaky-capture` race on this host (owner `crates/qa-runner-mcp`), independent of F-119; this revision's runs were all green.
- Coverage gap: none — AC-61..AC-67 machine-checked by the oracle suite.

**Verdict — Pass** (oracle 19/19, regression 83/83, ruff exit 0, check_layers exit 0 on validation revision `a80a9bc29`).
