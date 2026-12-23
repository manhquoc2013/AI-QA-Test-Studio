---
module: M-013
feature: F-119
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
validation_revision: 3ff9069b7bbb08af6cec2f3c257a80342561ba76
head-at-verify: 3ff9069b7bbb08af6cec2f3c257a80342561ba76
verdict: Pass
depends-on: feature-brief.md; ba/00-lean-spec.md; design/00-design-plan.md; dev/05-dev-w1-f-119-recurrent-failure-healing.md; qa/07-qa-report-w1.md; qa/acceptance-map.json
---
# QA Wave 2 — F-119 Recurrent Failure Self-Healing
**Scope**: `WO-f119-verify` verification only; no file edited except this report. Validation revision `3ff9069b7bbb08af6cec2f3c257a80342561ba76` (= `HEAD`). Drift check `git diff --stat c18930e6d HEAD --` over `recurrent_healer.py`, `runner_healer.py`, `repository.py`, `test_f119_recurrent_failure_healing.py` is empty — F-119 source and oracle are byte-identical to the reviewed base.

## Receipts
| Check | Workdir | Receipt | Result |
|---|---|---|---|
| `python -m pytest tests/test/test_f119_recurrent_failure_healing.py -v` (oracle, AC-61..AC-67) | `services/agent-orchestrator` | `run_call_00_fua6OMYjalMMDMQnSPsg9588` | exit 0 — 19 passed / 19 total (4.92 s) |
| Declared 7-file white-box suite (`test_f045_runner_healer`, `test_f046_analyzer`, `test_f047_optimizer`, `test_f047_evidence_v2`, `test_f052_campaign_lifecycle`, `test_f053_verdict_rules`, `test_f053_frozen_oracle`) | `services/agent-orchestrator` | `run_call_01_qSER1yR9e1NQEQL6AGFS1368` | exit 0 — 83 passed / 83 total (13.74 s) |
| `python -m ruff check app tests` | `services/agent-orchestrator` | lint call on this revision | exit 0 — `All checks passed!` |
| `python scripts/check_layers.py` | repo root | bash call on this revision | exit 0 — `check_layers: OK — 235 file(s) scanned, imports clean` |

`test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` passed within `run_call_01_qSER1yR9e1NQEQL6AGFS1368` on the first run; no single-test re-run needed.

## AC-61..AC-67 measured results (all PASS on `3ff9069b7`)
- **AC-61** PASS — `test_ac61_failure_signature_normalises_error_kind_and_whitespace`, `test_ac61_detect_recurrent_requires_three_equal_runs_and_returns_latest_refs`, `test_ac61_runner_reports_recurrent_classification_with_resolvable_evidence_refs`: 3-FAIL streak with one normalised signature yields one classification with label ∈ {`locator`, `logic`, `data`}, latest `run_id`, resolvable `evidence_refs`.
- **AC-62** PASS — `test_ac62_detect_recurrent_rejects_short_broken_or_mismatched_streaks`, `test_ac62_list_case_runs_orders_latest_three_oldest_to_newest`, `test_ac62_runner_emits_no_classification_below_threshold_or_after_pass`: <3 FAIL runs, a PASS inside the 3-run window, or mismatched adjacent signatures produce no classification and no `healing_patches` row.
- **AC-63** PASS — `test_ac63_classify_routes_locator_label_to_delegation_and_keeps_thresholds`, `test_ac63_runner_delegates_locator_streak_without_logic_or_data_patch`: `locator` delegates to the F-045/F-046 path with 0.65/0.85 thresholds, `max_attempts` and `PENDING_APPROVAL` unchanged, no `logic`/`data` row.
- **AC-64** PASS — `test_ac64_classify_and_build_logic_patch_targets_single_step_with_masked_diff`, `test_ac64_runner_persists_logic_patch_envelope_pending_and_keeps_payload_unchanged`: exactly one `logic` row targeting `step:<n>` in `PENDING_APPROVAL` state, listable via `list_healing_patches`, status-changeable via `set_healing_patch_status`, verdict stays `FAIL`, payload unchanged.
- **AC-65** PASS — `test_ac65_classify_and_build_data_patch_targets_single_key_and_masks_secret`, `test_ac65_runner_persists_data_patch_envelope_pending_and_keeps_test_data_unchanged`: exactly one `data` row targeting a `test_data` key in `PENDING_APPROVAL` state with masked diff, verdict stays `FAIL`, stored `test_data` unchanged.
- **AC-66** PASS — `test_ac66_classify_and_build_reject_unmappable_or_invalid_proposals`, `test_ac66_runner_reports_insufficient_evidence_for_tampered_bundle_without_row`, `test_ac66_runner_reports_insufficient_evidence_for_unknown_step_without_row`: missing/tampered bundle or unknown step fails closed with no classification and no row.
- **AC-67** PASS — `test_ac67_insert_repeat_healing_patch_dedupes_pending_same_kind_and_signature`, `test_ac67_repeat_patch_validation_and_ownership_guards`, `test_ac67_list_and_set_status_decode_repeat_envelope_and_keep_legacy_ten_key_shape`, `test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one`: at most one `PENDING_APPROVAL` row per (case, kind, signature), repeat trigger leaves row count at 1, legacy `locator` rows keep the 10-key shape.

All 19 oracle functions in `tests/test/test_f119_recurrent_failure_healing.py` map to AC-61..AC-67 in `qa/acceptance-map.json`; 19/19 passed, no mapped test missing. Regression 83/83 includes F-045/F-046/F-047/F-052/F-053 consumers (`test_f053_frozen_oracle.py` included). Lint and layer invariants clean.

## Gaps / notes
- Coverage gap: none — AC-61..AC-67 are machine-checked by the oracle suite.
- note: plan path `tests/test/test_healing_patch_persistence.py` is actually `tests/test_healing_patch_persistence.py`; the declared 7-file white-box suite above is the authoritative regression battery for this wave.

**Verdict — Pass** (oracle 19/19, regression 83/83, ruff exit 0, check_layers exit 0 on validation revision `3ff9069b7`).
