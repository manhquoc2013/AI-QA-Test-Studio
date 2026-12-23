---
module: M-013
feature: F-119
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
validation_revision: c18930e6da161e7f70ebe52ced7001c2cab0d6bb
head-at-verify: cea1c85ccc3c5333011879be51d13ac65004f19c
verdict: Pass
depends-on: feature-brief.md; ba/00-lean-spec.md; design/00-design-plan.md; qa/acceptance-map.json; qa/07-qa-report-w1.md; dev/05-dev-w1-f-119-recurrent-failure-healing.md
---
# F-119 Recurrent Failure Self-Healing — QA wave 2 (`WO-f119-verify`)

Verification only: no source, test, design, dev, ba, `_state.md`, `_run-claim.json` or `acceptance-map.json` edits. Validation revision `c18930e6da161e7f70ebe52ced7001c2cab0d6bb` (= code-reviewer Pass candidate); `git rev-parse HEAD` at verify = `cea1c85ccc3c5333011879be51d13ac65004f19c`. Drift check: `git diff --stat c18930e6da161e7f70ebe52ced7001c2cab0d6bb HEAD --` over `services/agent-orchestrator/app/agents/recurrent_healer.py`, `services/agent-orchestrator/app/agents/runner_healer.py`, `services/agent-orchestrator/app/repository/repository.py`, `services/agent-orchestrator/tests/test/test_f119_recurrent_failure_healing.py`, `services/agent-orchestrator/tests/test/test_f045_runner_healer.py`, `services/agent-orchestrator/tests/test/test_f046_analyzer.py`, `services/agent-orchestrator/tests/test_healing_patch_persistence.py`, `services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py` is empty (byte-identical to the candidate). Environment: Windows, Python 3.12.3, pytest 9.2.0.

## Receipts (fresh on HEAD `cea1c85ccc3c`)

| Gate | Command (cwd) | Receipt / output | Exit |
|---|---|---|---|
| Acceptance oracle | `pytest tests/test/test_f119_recurrent_failure_healing.py -v` (`services/agent-orchestrator`) | `run_call_00_SJPG1q51vf9OYONcWqYM7663` — 19 passed, 19 total (4.74 s) | 0 |
| Declared white-box suite (7 files) | `pytest tests/test/test_f045_runner_healer.py tests/test/test_f046_analyzer.py tests/test/test_f047_optimizer.py tests/test/test_f047_evidence_v2.py tests/test/test_f052_campaign_lifecycle.py tests/test/test_f053_verdict_rules.py tests/test/test_f053_frozen_oracle.py -q` (`services/agent-orchestrator`) | `run_call_00_PP4dp14rsMYPuedgi3DB3516` — 83 passed, 83 total (13.94 s) | 0 |
| Regression battery (WO file list, 5 files) | `pytest tests/test/test_f119_recurrent_failure_healing.py tests/test/test_f045_runner_healer.py tests/test/test_f046_analyzer.py tests/test_healing_patch_persistence.py tests/test/test_f052_campaign_lifecycle.py -q` (`services/agent-orchestrator`) | `run_call_00_0WrlKbd88YwuekP3afyq3758` — 74 passed, 74 total (11.90 s) | 0 |
| Lint | `python -m ruff check app tests` (`services/agent-orchestrator`) | `All checks passed!` | 0 |
| Layer invariants | `python scripts/check_layers.py` (repo root) | `check_layers: OK — 235 file(s) scanned, imports clean` | 0 |

Path note: the work order's `tests/test/test_healing_patch_persistence.py` does not exist; the committed file is `services/agent-orchestrator/tests/test_healing_patch_persistence.py` (the file executed in the regression battery above). No move made.

Declared-suite note: the declared 7-file white-box suite is fully green on this revision (83 passed, 83 total) with no retry needed; `test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` passed in the single run.

## Acceptance verdict (AC-61..AC-67) — all measured PASS

- **AC-61 — PASS** (run `run_call_00_SJPG1q51vf9OYONcWqYM7663`): `test_ac61_failure_signature_normalises_error_kind_and_whitespace`, `test_ac61_detect_recurrent_requires_three_equal_runs_and_returns_latest_refs`, `test_ac61_runner_reports_recurrent_classification_with_resolvable_evidence_refs` — 3 consecutive FAIL runs with one normalized signature return exactly one classification with `label ∈ {locator, logic, data}`, the latest `run_id`, and ≥1 resolvable `evidence_ref` from that run's bundle.
- **AC-62 — PASS** (run `run_call_00_SJPG1q51vf9OYONcWqYM7663`): `test_ac62_detect_recurrent_rejects_short_broken_or_mismatched_streaks`, `test_ac62_list_case_runs_orders_latest_three_oldest_to_newest`, `test_ac62_runner_emits_no_classification_below_threshold_or_after_pass` — fewer than 3 FAIL runs, a PASS inside the latest-3 window, or differing adjacent signatures emit no classification and 0 `healing_patches` rows; `list_case_runs(limit=3)` returns latest 3 oldest→newest.
- **AC-63 — PASS** (runs `run_call_00_SJPG1q51vf9OYONcWqYM7663`, `run_call_00_0WrlKbd88YwuekP3afyq3758`): `test_ac63_classify_routes_locator_label_to_delegation_and_keeps_thresholds`, `test_ac63_runner_delegates_locator_streak_without_logic_or_data_patch` plus F-045/F-046 regressions — `locator` delegates to the existing path unchanged: thresholds `RUN_LOOP_065`/`PERSIST_DIFF_085` (0.65/0.85), `max_attempts` unchanged, locator patch stored with `approval_status=PENDING_APPROVAL`, no `logic`/`data` row.
- **AC-64 — PASS** (run `run_call_00_SJPG1q51vf9OYONcWqYM7663`): `test_ac64_classify_and_build_logic_patch_targets_single_step_with_masked_diff`, `test_ac64_runner_persists_logic_patch_envelope_pending_and_keeps_payload_unchanged` — `logic` stores exactly one `healing_patches` row with `approval_status=PENDING_APPROVAL` (persisted), `patch_kind=logic`, `target=step:<n>`, masked unified diff over `steps`; listed via `list_healing_patches`, status-changeable via `set_healing_patch_status`; verdict stays `FAIL`, payload bytes unchanged.
- **AC-65 — PASS** (run `run_call_00_SJPG1q51vf9OYONcWqYM7663`): `test_ac65_classify_and_build_data_patch_targets_single_key_and_masks_secret`, `test_ac65_runner_persists_data_patch_envelope_pending_and_keeps_test_data_unchanged` — `data` stores exactly one `healing_patches` row with `approval_status=PENDING_APPROVAL` (persisted), `patch_kind=data`, `target=test_data:<key>`, masked unified diff over `test_data`; listed via `list_healing_patches`, status-changeable via `set_healing_patch_status`; verdict stays `FAIL`, stored `test_data` unchanged.
- **AC-66 — PASS** (run `run_call_00_SJPG1q51vf9OYONcWqYM7663`): `test_ac66_classify_and_build_reject_unmappable_or_invalid_proposals`, `test_ac66_runner_reports_insufficient_evidence_for_tampered_bundle_without_row`, `test_ac66_runner_reports_insufficient_evidence_for_unknown_step_without_row` — missing/unreadable/hash-mismatched bundle, unknown `step_no`, or unmappable/invalid proposal fails closed: no classification, 0 rows, verdict `FAIL`, payload unchanged.
- **AC-67 — PASS** (runs `run_call_00_SJPG1q51vf9OYONcWqYM7663`, `run_call_00_0WrlKbd88YwuekP3afyq3758`): `test_ac67_insert_repeat_healing_patch_dedupes_pending_same_kind_and_signature`, `test_ac67_repeat_patch_validation_and_ownership_guards`, `test_ac67_list_and_set_status_decode_repeat_envelope_and_keep_legacy_ten_key_shape`, `test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one` plus the persistence legacy suite — same `(case, signature, kind)` with an existing `approval_status=PENDING_APPROVAL` row adds no duplicate (row count 1, runner reports `patch_deduplicated`); re-insert after `REJECTED` allowed; legacy `locator` rows keep the 10-key shape, repeat rows decode 14 keys.

## Gaps, notes, assumptions

- Coverage gap: none — the 19 mapped oracle functions in `qa/acceptance-map.json` match the 19 collected tests (`grep '^def test_ac6'` = 19 matches); AC-61..AC-67 each have passing oracle functions.
- Additive 0-DDL contract (OD-2): repeat rows use existing `healing_patches` columns (`old_selector=target`, `new_selector="repeat:v1:"+JSON {kind,signature,evidence_refs}`, `loop_tier=PERSIST_DIFF_085`); prefix-scoped decode adds 4 keys to repeat rows only.
- `build_repeat_patch` derives `failure_signature(analysis)` when `signature` is absent (pinned by the AC-65 oracle; oracle fix committed in `52327d73d`).
- Applying an `APPLIED` patch to `test_cases` stays out of scope (OD-4) per the feature brief and design plan.
- Assumption: the WO verify command's `tests/test/test_healing_patch_persistence.py` is a path typo for `tests/test_healing_patch_persistence.py`; the real path was executed (overturnable by solution-designer if a file move was intended).

**Verdict — Pass** (oracle 19/19 `run_call_00_SJPG1q51vf9OYONcWqYM7663`; declared 7-file suite 83/83 `run_call_00_PP4dp14rsMYPuedgi3DB3516`; WO battery 74/74 `run_call_00_0WrlKbd88YwuekP3afyq3758`; ruff exit 0; check_layers exit 0; all 8 files byte-identical to validation revision `c18930e6d`).
