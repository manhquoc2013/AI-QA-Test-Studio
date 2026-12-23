---
stage: engineering-qa-engineer-wave-2
feature: F-122-mobile-e2e-scan
module: M-021-mobile-target-core
status: complete
verdict: Pass
---

# F-122 Mobile E2E Scan — QA Wave-2 Verification Report

## Scope and revision

- Main worktree: `D:\Works\Tools\AI-QA-Test-Studio` (shared with other lanes).
- Dispatch-named validation candidate: `89a2911def3f4260a609f7c2ad646397b7a9cb12`.
- Worktree HEAD when the first battery ran: `f435735614131e63e627a9c501d616a1bb755604`.
- Worktree HEAD when the final battery was re-run: `aa8462cad7e16350964d85f2d17bfc4fa918e9fc` (two docs-only commits landed from F-123/F-127; `git diff --name-only f4357356..HEAD -- services/agent-orchestrator/app/targets services/agent-orchestrator/app/api services/agent-orchestrator/tests/test` is empty, so F-122 code and tests are unchanged).
- F-122 implementation files (`app/targets/scan.py`, `app/targets/mobile_suite.py`, `app/targets/__init__.py`, `app/api/targets_router.py`) are clean against HEAD (`git status --porcelain` and `git diff --stat` empty).
- No `app/**` file was edited by this seat. No wave-1 oracle file was edited. No `git commit` was run.

## Commands and receipts

All pytest commands ran from `services/agent-orchestrator` with `pytest <exact files> -q`.

| # | Command | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py -q` (HEAD `aa8462ca`) | 0 | 20 passed / 20 in 7.60s | `run_call_00_hdckdolAqVCr3j5ELaWz9637` |
| 1a | Same four oracle files (HEAD `f4357356`, import-only baseline) | 0 | 20 passed / 20 in 6.22s | `run_call_00_W8cngWU2hpnZk8xE49746567` |
| 2 | `pytest tests/test/test_target_mobile_evidence.py -q` (pre-existing F-077 file, AC-20..AC-25) | 0 | 6 passed / 6 in 1.23s | `run_call_00_8Plm3rS2r1PQxRgodx6Q4537` |
| 3 | `pytest tests/test/test_target_android.py -q` | 0 | 6 passed / 6 in 0.58s | `run_call_01_Fq2lq9sOpC8i6SX3r7oc0847` |
| 4 | `pytest tests/test/test_target_adapter_core.py -q` | 0 | 9 passed / 9 in 4.37s | `run_call_02_Ah8xMP7l8D4iLxemeXVO2462` |
| 5 | `pytest tests/test/test_target_ios.py -q` | 0 | 5 passed / 5 in 0.41s | `run_call_03_MQZaskfam9lk7B1nHEra6592` |
| 6 | `pytest tests/test/test_target_desktop.py -q` | 0 | 13 passed / 13 in 1.82s | `run_call_00_n8auUSTijRFxeUqnNZll0731` |
| 7 | `pytest tests/test/test_target_desktop_scan.py -q` | 0 | 7 passed / 7 in 5.29s | `run_call_01_rjNaltlMNVFN0lZBLaoH9033` |
| 8 | `pytest tests/test/test_target_desktop_evidence.py -q` | 0 | 5 passed / 5 in 0.77s | `run_call_02_diUCm81bqxu5DdrdsWyl8878` |
| 9 | `pytest tests/test/test_target_mobile_w2_edges.py -q` (new wave-2 probes) | 0 | 6 passed / 6 in 8.78s | `run_call_00_lvWiTjruLgHfDxQLNaiA5212` |
| 10 | `python -m ruff check app tests` (from `services/agent-orchestrator`) | 0 | `All checks passed!` | recorded by `lint` tool on HEAD `aa8462ca` |
| 11 | `python scripts/check_layers.py` (from repo root) | 0 | `check_layers: OK - 229 file(s) scanned, imports clean` | re-run after adding the wave-2 probe file |

- `glob services/agent-orchestrator/tests/test/test_targets*.py` → **no files matched**; there is no `test_targets*` neighbour to run.
- Rows 2–8 ran on `f4357356`; the revision diff above proves no file under `app/targets`, `app/api` or `tests/test` changed before the row-1/final re-runs on `aa8462ca`.
- Note on worktree state: a `git status` sample mid-session briefly showed a large transient modified set from another lane's in-flight operation; the final scoped check shows only the new probe file as untracked under `services/agent-orchestrator/tests/test/`.

### Ordering note on the evidence file

`tests/test/test_target_mobile_evidence.py` is **not** an F-122 oracle file: it is the pre-existing M-021/F-077 mobile evidence suite (AC-20..AC-25). It passed unchanged (6/6) and is reported separately from the 4 oracle files, per the work order.

## AC-26..AC-32 coverage map

Oracle files are unchanged from wave 1; the wave-2 probe file adds black-box coverage only where the wave-1 oracle had a gap.

| AC | Oracle test(s) | Wave-2 independent probes | Status |
|---|---|---|---|
| AC-26 Read-only Android scan → 6 SiteModel tables | `test_ac26_scan_replays_android_graph_into_six_site_model_tables`, `test_ac26_default_factory_uses_f075_android_adapter` | `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` (route scan feeds a real persisted model) | Pass |
| AC-27 Bounds, caps/halts, partial-error persistence, deterministic ordering | `test_ac27_bounds_defaults_ceilings_and_invalid_bounds`, `test_ac27_screen_and_step_caps_return_partial_model_with_halts`, `test_ac27_truncated_snapshot_sets_complete_false_with_node_cap`, `test_ac27_mid_scan_error_persists_partial_model_and_reraises_typed_error`, `test_ac27_error_before_first_page_writes_no_site_model`, `test_ac27_two_scans_dedupe_by_uuid5_and_ordering_is_deterministic` | `test_w2_scan_route_rejects_out_of_range_bounds_with_typed_invalid_args` (HTTP 422 + `INVALID_ARGS` for 51 / -1 / true / "5" / 301 / 0 / false, zero adapter calls and zero rows) | Pass |
| AC-28 Suite generation, idempotency, NO_FLOWS | `test_ac28_suite_generation_writes_suite_cases_and_bindings_in_one_transaction`, `test_ac28_rerun_is_idempotent_and_converges_after_partial_failure`, `test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`, `test_ac28_zero_flow_model_is_rejected_without_writing` | `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` (full 6-table row delta = 0 on second POST), `test_w2_suites_route_zero_flow_model_is_422_no_flows_without_rows` (HTTP mapping of `NO_FLOWS` + zero rows) | Pass |
| AC-29 Prechecks/enablement before adapter or writes | `test_ac29_scan_prechecks_refuse_before_any_adapter_call`, `test_ac31_scan_route_returns_scan_and_typed_errors`, suite lookup/refusal oracle | `test_w2_suites_route_is_refused_403_when_targets_disabled` (403 `TARGET_DISABLED`, zero suite rows) | Pass |
| AC-30 Secret masking end-to-end | `test_ac30_scan_masks_secrets_in_envelope_result_and_site_model`, `test_ac30_case_payloads_and_bindings_only_carry_masked_text` | none added (already end-to-end masked; no gap found) | Pass |
| AC-31 HTTP surface, token gate, 16 KiB body, typed errors | `test_ac31_routes_registered_behind_token_and_existing_routes_survive`, `test_ac31_scan_route_returns_scan_and_typed_errors`, `test_ac31_suites_route_returns_suite_and_is_idempotent` | `test_w2_token_gate_refuses_well_formed_bodies_on_both_new_routes` (401 on normal and wrong-token well-formed bodies, zero rows), `test_w2_mobile_body_cap_is_exact_16_kib_boundary` (16384 B parses → 404, 16385 B → 413) | Pass |
| AC-32 Compatibility, schema v10, no forbidden imports | `test_ac32_schema_stays_v10_and_new_modules_import_no_forbidden_subsystem`, `test_ac32_existing_m021_surface_and_machine_check_kinds_unchanged` | none added (`check_layers.py` and ruff re-run clean) | Pass |

## Wave-2 probe file (new, additive)

`services/agent-orchestrator/tests/test/test_target_mobile_w2_edges.py` — 6 probes, all green:

1. `test_w2_token_gate_refuses_well_formed_bodies_on_both_new_routes` — anonymous and wrong-bearer **valid-size** JSON to `POST /targets/scan` and `POST /targets/suites` → 401 with zero rows in `site_models`, `test_suites`, `test_cases`, `target_bindings` (wave 1 only proved 401 via an oversized body, which short-circuits before body read).
2. `test_w2_suites_route_is_refused_403_when_targets_disabled` — `POST /targets/suites` with targets opt-in off → 403 `TARGET_DISABLED`, zero rows across all 6 suite tables (wave 1 tested the disabled path only on `/targets/scan`).
3. `test_w2_suites_route_zero_flow_model_is_422_no_flows_without_rows` — 0-flow persisted SiteModel over HTTP → 422 `INVALID_ARGS` with `details.reason == "NO_FLOWS"`, zero rows across all 6 suite tables (wave 1 asserted NO_FLOWS only at service level and only checked `test_suites`).
4. `test_w2_scan_route_rejects_out_of_range_bounds_with_typed_invalid_args` — 7 bad bounds at the HTTP layer → 422 with typed `detail.code == "INVALID_ARGS"`, adapter never constructed or called, `site_models` count 0.
5. `test_w2_mobile_body_cap_is_exact_16_kib_boundary` — exact 16 KiB body is parsed (reaches 404 `NOT_FOUND` for unknown `site_hash`), 16 KiB + 1 byte → 413 (pins the off-by-one boundary of the body cap on the new routes).
6. `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` — first `POST /targets/suites` yields `android:e2e:<app_ref>`, `created == 4`, and the exact row signature (1 suite, 4 suite_cases, 1 story, 4 scenarios, 4 cases, 10 bindings); second POST returns the same `suite_id`, `created == 0`, and every one of the 6 table counts unchanged.

## Findings

- **No product defect found.** Every F-122 oracle (20/20), every wave-2 edge probe (6/6), the pre-existing mobile evidence suite (6/6), all neighbouring target suites (45/45 across 6 files), ruff, and `check_layers.py` pass on the current code.
- All AC-26..AC-32 clauses map to executed, green checks; wave-2 probes close the HTTP-level gaps (well-formed-body 401, suites 403 opt-in, HTTP `NO_FLOWS`, typed bounds 422, exact body-cap boundary, 6-table idempotent zero-delta).

## Residual risks

- `android._parse_bounds` does not parse `[x1,y1][x2,y2]` fixture bounds (returns zeros); scan ordering falls back to XML document order. Owner: F-075 adapter maintainer (carried from wave-1 dev summary; out of F-122 scope).
- Shared main worktree: HEAD advanced twice during the session from other lanes (docs-only commits) and transient dirty state from concurrent lanes was observed. Final receipts are pinned to `aa8462ca`; the orchestrator should commit the new probe file and this report by pathspec.
- `test_target_mobile_w2_edges.py` is not yet registered in `qa/acceptance-map.json`; the wave-1 map remains the oracle registry and the probe file is additive verification, so no map edit was made here.
