---
module: M-013
feature: F-119
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
depends-on: ba/00-lean-spec.md; design/00-design-plan.md; docs/intel/_intake/TRI-1797929801218-4563.json
---
# QA Wave 1 — F-119 Recurrent Failure Self-Healing

**Scope**: test-first; no production source edited. Contract from design plan `#seams-and-contracts`: new pure `app/agents/recurrent_healer.py`; additive repo `list_case_runs` + `insert_repeat_healing_patch` storing `logic`/`data` in existing `healing_patches` columns via `repeat:v1:` envelope on `new_selector` (**OD-2, 0 DDL** — no `patch_kind`/`target` columns assumed); `RunnerHealer` FAIL hook adds `recurrent_healing = {status,label,signature,evidence_refs,target,patch_id}`. Runner harness uses real `qa-runner-mcp` + real child processes (BR-12); prior FAIL runs seeded via repo + `EvidenceStore` with verifiable manifests; run 3 is a real campaign.

**Artifacts**
- Oracle: `services/agent-orchestrator/tests/test/test_f119_recurrent_failure_healing.py` (NEW, 19 tests)
- Map: `docs/modules/M-013-execution-healing/_features/F-119-recurrent-failure-healing/qa/acceptance-map.json`
- Report: this file. No frozen/existing test touched.

**Oracle list per AC**
- **AC-61** (signature = `error_kind | normalised reason`; 3 equal runs → label/signature/latest refs; runner attaches resolvable refs): `test_ac61_failure_signature_normalises_error_kind_and_whitespace`, `test_ac61_detect_recurrent_requires_three_equal_runs_and_returns_latest_refs`, `test_ac61_runner_reports_recurrent_classification_with_resolvable_evidence_refs`
- **AC-62** (<3 FAIL, PASS in window, A-B-A signatures → no key/no row; `list_case_runs` latest-3 oldest→newest with rowid tie-break; positive control 3 FAIL → `no_proposal`): `test_ac62_detect_recurrent_rejects_short_broken_or_mismatched_streaks`, `test_ac62_list_case_runs_orders_latest_three_oldest_to_newest`, `test_ac62_runner_emits_no_classification_below_threshold_or_after_pass`
- **AC-63** (`classify("locator")` delegates; thresholds 0.65/0.85, tiers, `max_attempts=2` unchanged; runner → `delegated`, 0 patch row, provider attempts 2,3 only): `test_ac63_classify_routes_locator_label_to_delegation_and_keeps_thresholds`, `test_ac63_runner_delegates_locator_streak_without_logic_or_data_patch`
- **AC-64** (logic → target `step:2`, diff `steps.json`, masked secret; runner persists 1 `PENDING_APPROVAL` row `PERSIST_DIFF_085` with exact `repeat:v1:` envelope, verdict FAIL, payload bytes unchanged, list/set decode 14 keys): `test_ac64_classify_and_build_logic_patch_targets_single_step_with_masked_diff`, `test_ac64_runner_persists_logic_patch_envelope_pending_and_keeps_payload_unchanged`
- **AC-65** (data classification via value/`{key}`/input_data; target `test_data:promo_code`, diff `test_data.json`, masked; runner row + envelope `kind=data`, `test_data` unchanged): `test_ac65_classify_and_build_data_patch_targets_single_key_and_masks_secret`, `test_ac65_runner_persists_data_patch_envelope_pending_and_keeps_test_data_unchanged`
- **AC-66** (unmappable step / non-list steps / non-dict test_data → `InsufficientEvidence`; 19 invalid candidates → `None`; tampered bundle and unknown step → `insufficient_evidence`, attempts=1, 0 row, verdict FAIL, payload unchanged): `test_ac66_classify_and_build_reject_unmappable_or_invalid_proposals`, `test_ac66_runner_reports_insufficient_evidence_for_tampered_bundle_without_row`, `test_ac66_runner_reports_insufficient_evidence_for_unknown_step_without_row`
- **AC-67** (dedupe one PENDING per case+kind+signature, `deduplicated` flags, re-insert after REJECTED; validation/ownership guards; legacy row exact 10 keys through insert/list/set_status while repeat rows expose 14 keys; run 4 → `patch_deduplicated`, row count 1): `test_ac67_insert_repeat_healing_patch_dedupes_pending_same_kind_and_signature`, `test_ac67_repeat_patch_validation_and_ownership_guards`, `test_ac67_list_and_set_status_decode_repeat_envelope_and_keep_legacy_ten_key_shape`, `test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one`

**Checks executed (from `services/agent-orchestrator`)**
| Check | Exit | Output |
|---|---|---|
| `python -m ruff check app tests` | 0 | `All checks passed!` |
| `pytest tests/test/test_f119_recurrent_failure_healing.py -q` | 1 | `19 failed in 6.74s` (19 collected, 0 collection errors) — **expected pre-dev RED** |

RED breakdown, all missing behaviour (no fixture/oracle errors): 7 ImportError (`app.agents.recurrent_healer`), 1 AttributeError (`list_case_runs`), 3 AttributeError (`insert_repeat_healing_patch`), 8 runner AssertionError/KeyError because `recurrent_healing` hook does not exist yet. `_rh()` imports the engine lazily so RED is a test failure.

**Gaps / risks / assumptions**
- Coverage gap: none — AC-61..AC-67 all mapped to machine-checkable oracles; no human-judged criterion.
- Assumption (derivable from design): `build_repeat_patch(..., analysis, ...)` receives analysis merged with `signature`; diff doc names pinned to `steps` / `test_data` per Acceptance Mapping; envelope canonical JSON exact. If dev diverges, reconcile through designer rather than loosening oracle.
- `list_case_runs` key-set intentionally not fully pinned (design cites a non-existent `list_execution_runs`); essential keys checked.
- PASS-in-window fixture seeds a PASS row through repo only to build the 3-run window; production gated PASS path untouched. Regression suites (F-045/F-046/M-006) not run here — owned by verify wave.

**Verdict — Pass** (oracle + map + report delivered; ruff green; 19/19 RED for the expected pre-dev reason). Next: developer wave implements design; verify re-runs the file plus F-045/F-046/M-006.
