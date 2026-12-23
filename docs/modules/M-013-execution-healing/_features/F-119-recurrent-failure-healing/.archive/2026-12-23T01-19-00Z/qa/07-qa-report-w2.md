---
module: M-013
feature: F-119
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
verdict: Pass
validation-revision: 913082837250b04ce502a3c107d8431fe918ef88
head-at-verify: 913082837250b04ce502a3c107d8431fe918ef88
reads: feature-brief; ba/00-lean-spec; design/00-design-plan; dev/05-dev-w1; qa/07-qa-report-w1; qa/acceptance-map; app/agents/recurrent_healer.py; app/agents/runner_healer.py; app/repository/repository.py
---
# QA report — M-013 / F-119 wave 2 (WO-f119-verify)

**Pass.** F-119 oracle + regression battery 74 passed; ruff clean; check_layers clean. AC-61..AC-67 each mapped to a passing oracle; no production source, test, ba or design artifact edited by this stage.

## Revision
HEAD = validation revision `913082837`. The F-119 implementation and oracle files (`recurrent_healer.py`, `runner_healer.py`, `repository.py`, `test_f119_recurrent_failure_healing.py`, `test_healing_patch_persistence.py`, `test_f045_runner_healer.py`, `test_f046_analyzer.py`, `test_f052_campaign_lifecycle.py`, `migrations.py`) are byte-identical to the earlier measured `d68d261e9` (`git diff --stat` over them empty); no `services/` file is modified in the working tree. The only `services/` delta between `d68d261e9` and HEAD is unrelated (`app/evaluation/cross_model.py`, `test_context_compression.py`, `test_orchestrator_planning.py`).

## Receipts (fresh, this revision)
| # | Check | Command (cwd) | Outcome |
|---|---|---|---|
| 1 | F-119 + F-045/F-046/F-052/patches | `pytest tests/test/test_f119_recurrent_failure_healing.py tests/test/test_f045_runner_healer.py tests/test/test_f046_analyzer.py tests/test_healing_patch_persistence.py tests/test/test_f052_campaign_lifecycle.py -q` (services/agent-orchestrator) | exit 0, **74 passed in 17.63s**; test_runner receipt `run_call_00_j8co2UXcl2QARBxkxDEn5850` |
| 2 | F-119 oracle `-v` | `pytest tests/test/test_f119_recurrent_failure_healing.py -v` (services/agent-orchestrator) | exit 0, **19 passed in 6.00s**; receipt `run_call_00_vM7ZNUJRiLKTI5Q3dtSy8550`; all 19 map names PASSED |
| 3 | Lint | `python -m ruff check app tests` (services/agent-orchestrator) | exit 0, `All checks passed!` (lint tool: no violations) |
| 4 | Layer invariants | `python scripts/check_layers.py` (repo root) | exit 0, `OK — 207 file(s) scanned, imports clean` (build tool: exit 0) |

## AC verification (code + oracles)
- **AC-61 PASS.** `recurrent_healer.py:29,38-68` STREAK_THRESHOLD=3, signature, detect_recurrent latest refs; `runner_healer.py:525-538,543-620` FAIL-only hook attaches `recurrent_healing`. Oracles: 3 × `test_ac61_*`.
- **AC-62 PASS.** `recurrent_healer.py:55-62` short/broken/drift → None; `runner_healer.py:559-563` non-FAIL guard; `repository.py:580-597` list_case_runs oldest→newest. Oracles: 3 × `test_ac62_*`.
- **AC-63 PASS.** `recurrent_healer.py:81-82` locator short-circuit; `runner_healer.py:583-585` delegated, 0 row, provider not called; F-045 0.65/0.85 and max_attempts untouched (F-045/F-046 suites green). Oracles: 2 × `test_ac63_*`.
- **AC-64 PASS.** `recurrent_healer.py:83-116,214-245` step validated, single changed step `step:<n>`, ≥0.85, masked stable-JSON diff; `repository.py:599-710,154-183,547,578` PENDING row + `repeat:v1:` decode (14 keys); verdict FAIL, payload unchanged. Oracles: 2 × `test_ac64_*`.
- **AC-65 PASS.** `recurrent_healer.py:101-115,220-245` data signal via `{key}`/input_data/reason, single changed key `test_data:<key>`, masked diff; same approval-status row persisted awaiting human approval; test_data unchanged. Oracles (PASSED): `test_ac65_classify_and_build_data_patch_targets_single_key_and_masks_secret`, `test_ac65_runner_persists_data_patch_envelope_pending_and_keeps_test_data_unchanged`.
- **AC-66 PASS.** `recurrent_healer.py:83-103` InsufficientEvidence; `:188-234` invalid candidate → None; `runner_healer.py:612-620` exception → insufficient_evidence, no row, verdict unchanged. Oracles: 3 × `test_ac66_*`.
- **AC-67 PASS.** `repository.py:684-695` in-tx dedupe of approval-status rows by `(kind, signature)`; `runner_healer.py:608-609` patch_deduplicated; `repository.py:160-163` legacy rows keep exact 10 keys; insert_healing_patch untouched. Oracles (PASSED): `test_ac67_insert_repeat_healing_patch_dedupes_pending_same_kind_and_signature`, `test_ac67_repeat_patch_validation_and_ownership_guards`, `test_ac67_list_and_set_status_decode_repeat_envelope_and_keep_legacy_ten_key_shape`, `test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one` + persistence suite green.

## Map coverage: 19 rows → AC-61(3), AC-62(3), AC-63(2), AC-64(2), AC-65(2), AC-66(3), AC-67(4) — all PASS.

## Gaps / notes
- Gap: none — every AC is machine-checkable and has a passing oracle on the validated revision.
- note: WO verify path `tests/test/test_healing_patch_persistence.py` is a typo; actual `tests/test_healing_patch_persistence.py` used.
- note: ticket-scope source paths (`test_architect.py`, `api_test.py`, `test_artifact.py`) untouched — WO-f119-verify is verification-only.
- note: a F-119 `-v` run issued concurrently with receipt #1 in the same workdir failed 2 runner-harness tests (`test_ac61_runner_reports_recurrent_classification_with_resolvable_evidence_refs`, `test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one`); the isolated rerun (receipt #2) passed 19/19 — parallel pytest processes in one service directory interfere with the real runner child process; not a product defect.
- note: journal entry outside ticket paths — append: `2026-12-22  feat(M-013/F-119) **Recurrent failure self-healing**: RunnerHealer 3-FAIL streak + locator/logic/data classification with verified evidence_refs; logic/data PENDING_APPROVAL healing_patches via repeat:v1: envelope (0 DDL, legacy rows unchanged, in-tx dedupe); 19 oracle + 55 regression pass, ruff + check_layers clean.`
