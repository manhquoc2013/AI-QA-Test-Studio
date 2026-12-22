---
module: M-013
feature: F-119
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
depends-on: ba/00-lean-spec.md; design/00-design-plan.md; docs/intel/_intake/TRI-1797929801218-4563.json
---
# QA Wave 1 — F-119 Recurrent Failure Self-Healing

**Scope**: 19-test oracle in `services/agent-orchestrator/tests/test/test_f119_recurrent_failure_healing.py`, mapped to AC-61..AC-67 in `qa/acceptance-map.json`; no production source edited. Contract: pure `app/agents/recurrent_healer.py`; additive repo `list_case_runs` + `insert_repeat_healing_patch` storing `logic`/`data` rows in existing `healing_patches` columns via `repeat:v1:` envelope on `new_selector` (OD-2, 0 DDL), prefix-scoped decode; `RunnerHealer` FAIL hook adds `recurrent_healing = {status,label,signature,evidence_refs,target,patch_id}`. Real `qa-runner-mcp` + child processes; prior FAIL runs seeded via repo + `EvidenceStore`; third run is a real campaign.

**Rework — oracle fix note** (attempt 2, after `ORACLE_DEFECT` rollback)
- Defect: AC-65 oracle called `_analysis(step_index=2, reason=...)` without `signature=` (helper omits None keys), then compared `patch["failure_signature"] == analysis["signature"]` → `KeyError: 'signature'` at line 701.
- Fix (oracle file only): fixture now passes `signature="AssertionError | assertionerror: expected badge 'save10' but got ''"` and asserts `analysis["signature"] == rh.failure_signature(analysis)`; line 701 assertion unchanged. Production (`app/agents/recurrent_healer.py:235-237`) falls back to `failure_signature(analysis)` and does not mutate the caller's mapping; no production edit needed.

**Oracle list per AC**
- **AC-61** (signature normalisation; 3 equal FAIL runs → label/signature/latest refs): `test_ac61_failure_signature_normalises_error_kind_and_whitespace`, `test_ac61_detect_recurrent_requires_three_equal_runs_and_returns_latest_refs`, `test_ac61_runner_reports_recurrent_classification_with_resolvable_evidence_refs`
- **AC-62** (<3 FAIL, PASS in window, mismatched signatures → no key/no row; `list_case_runs` latest-3 order; 3 FAIL → `no_proposal`): `test_ac62_detect_recurrent_rejects_short_broken_or_mismatched_streaks`, `test_ac62_list_case_runs_orders_latest_three_oldest_to_newest`, `test_ac62_runner_emits_no_classification_below_threshold_or_after_pass`
- **AC-63** (`classify("locator")` delegates; 0.65/0.85 thresholds, tiers, `max_attempts=2` unchanged; runner `delegated`, 0 row, provider attempts 2,3): `test_ac63_classify_routes_locator_label_to_delegation_and_keeps_thresholds`, `test_ac63_runner_delegates_locator_streak_without_logic_or_data_patch`
- **AC-64** (logic → target `step:2`, masked diff; runner persists one `PENDING_APPROVAL` `PERSIST_DIFF_085` row with exact `repeat:v1:` envelope, verdict FAIL, payload unchanged, list/set decode 14 keys): `test_ac64_classify_and_build_logic_patch_targets_single_step_with_masked_diff`, `test_ac64_runner_persists_logic_patch_envelope_pending_and_keeps_payload_unchanged`
- **AC-65** (data via value/`{key}`/input_data; target `test_data:promo_code`, masked diff; runner `kind=data`, `test_data` unchanged): `test_ac65_classify_and_build_data_patch_targets_single_key_and_masks_secret`, `test_ac65_runner_persists_data_patch_envelope_pending_and_keeps_test_data_unchanged`
- **AC-66** (bad payload/step → `InsufficientEvidence`; 19 invalid candidates → `None`; tampered bundle, unknown step → `insufficient_evidence`, 0 row, verdict FAIL, payload unchanged): `test_ac66_classify_and_build_reject_unmappable_or_invalid_proposals`, `test_ac66_runner_reports_insufficient_evidence_for_tampered_bundle_without_row`, `test_ac66_runner_reports_insufficient_evidence_for_unknown_step_without_row`
- **AC-67** (dedupe one PENDING per case+kind+signature, re-insert after REJECTED; validation/ownership guards; legacy row 10 keys, repeat 14; run 4 → `patch_deduplicated`, row count 1): `test_ac67_insert_repeat_healing_patch_dedupes_pending_same_kind_and_signature`, `test_ac67_repeat_patch_validation_and_ownership_guards`, `test_ac67_list_and_set_status_decode_repeat_envelope_and_keep_legacy_ten_key_shape`, `test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one`

**Checks executed (cwd `services/agent-orchestrator`)**
- `python -m pytest tests/test/test_f119_recurrent_failure_healing.py -q` pre-fix → exit 1, `1 failed, 18 passed in 4.09s` (`KeyError: 'signature'` line 701); post-fix → exit 0, `19 passed in 4.09s`.
- `python -m ruff check tests/test/test_f119_recurrent_failure_healing.py` → exit 0, `All checks passed!`; `python -m ruff check app tests` → exit 0, `All checks passed!`.

**Gaps / risks / assumptions**
- Coverage gap: none — AC-61..AC-67 all machine-checkable; no human-judged criterion.
- Contract note: `build_repeat_patch` accepts analysis without `signature` and derives `failure_signature(analysis)`; AC-65 pins both paths.
- `list_case_runs` key-set not fully pinned; PASS-in-window seed touches repo only, production gated PASS path untouched.
- Regression suites (F-045/F-046/M-006) owned by verify wave 2 (`WO-f119-verify`); plan path `tests/test/test_healing_patch_persistence.py` is actually `tests/test_healing_patch_persistence.py`.

**Verdict — Pass** (oracle 19/19 green; map covers AC-61..AC-67; ruff exit 0). Next: verify wave re-runs oracle + legacy suites.
