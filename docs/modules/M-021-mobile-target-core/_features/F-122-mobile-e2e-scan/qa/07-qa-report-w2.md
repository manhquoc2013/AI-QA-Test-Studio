---
stage: engineering-qa-engineer-wave-2
feature: F-122-mobile-e2e-scan
module: M-021-mobile-target-core
status: complete
verdict: Pass
validation_revision: c9b5b866c2b31559d723af1437a27a068193d66d
---

# F-122 Mobile E2E Scan — QA Wave-2 Verification Report

## Scope and revision

- Main worktree: `D:\Works\Tools\AI-QA-Test-Studio` (shared with other lanes).
- Validation revision named by the dispatch: `c9b5b866c2b31559d723af1437a27a068193d66d` — equals `git rev-parse HEAD` when the battery ran. No F-122 code or test bytes were modified by this seat or in the working tree (`git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` is empty), so the receipts below are pinned to the handed-over revision.
- F-122 implementation paths (`app/targets/scan.py`, `app/targets/mobile_suite.py`, `app/api/targets_router.py`) last changed in `6cde78490` (validation candidate); the additive wave-2 probe file `tests/test/test_target_mobile_w2_edges.py` is tracked (last touched in `c1ddd4215`).
- This is a fresh run after the rollback archived the earlier report. This seat edited no `app/**` file and no wave-1 oracle file; no `git commit` was run. The only write is this report.
- Unrelated modified/untracked files present from other lanes were not read, edited or committed.

## Commands and receipts (fresh on c9b5b866)

All pytest runs used the `test_runner` receipt facility with the exact files listed (never directories).

| # | Command | Working dir | Exit | Result | Receipt |
|---|---|---|---|---|---|
| 1 | `pytest services/agent-orchestrator/tests/test/test_target_mobile_scan.py services/agent-orchestrator/tests/test/test_target_mobile_suite.py services/agent-orchestrator/tests/test/test_target_mobile_route.py services/agent-orchestrator/tests/test/test_target_mobile_compat.py services/agent-orchestrator/tests/test/test_target_mobile_w2_edges.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py -q` | repo root | 0 | **32 passed / 32** in 11.46s | `run_call_00_YKG2zXVAanfpmIZ7sJbe5463` |
| 2 | `pytest tests/test/test_target_android.py -q` | `services/agent-orchestrator` | 0 | 6 passed / 6 in 0.59s | `run_call_00_UhWNwLPkwpFJjZcIdLcF6078` |
| 3 | `pytest tests/test/test_target_adapter_core.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 in 3.76s | `run_call_01_YpfdV8aAbsM0Fa2e1wZa0404` |
| 4 | `pytest tests/test/test_target_ios.py -q` | `services/agent-orchestrator` | 0 | 5 passed / 5 in 0.52s | `run_call_02_gztyeQDYd26gKFmD4yOm7538` |
| 5 | `pytest tests/test/test_target_desktop.py -q` | `services/agent-orchestrator` | 0 | 13 passed / 13 in 0.58s | `run_call_03_Vtavrsh72j6a77m9QfsJ0849` |
| 6 | `pytest tests/test/test_target_desktop_scan.py -q` | `services/agent-orchestrator` | 0 | 7 passed / 7 in 3.29s | `run_call_04_szoDuaTK9LskSv9Fp1TS0993` |
| 7 | `pytest tests/test/test_target_desktop_evidence.py -q` | `services/agent-orchestrator` | 0 | 5 passed / 5 in 0.98s | `run_call_05_kTGOI4G5GlLFatEyn5BS9079` |
| 8 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | executed this session |
| 9 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK - 235 file(s) scanned, imports clean` | executed this session |

- Row 1 decomposition: wave-1 oracle 4 files = **20** tests (`test_target_mobile_scan.py` 10, `test_target_mobile_suite.py` 5, `test_target_mobile_route.py` 3, `test_target_mobile_compat.py` 2); wave-2 edge probes `test_target_mobile_w2_edges.py` = **6** tests; pre-existing `test_target_mobile_evidence.py` (M-021/F-077, AC-20..AC-25, not an F-122 oracle) = **6** tests. 20 + 6 + 6 = 32.
- Neighbouring target tests: every `test_target_*.py` neighbour runs green, 45/45 across rows 2–7. `services/agent-orchestrator/tests/test/test_targets*.py` matches **no files** (glob checked).
- No separate Python typecheck gate is declared for `services/agent-orchestrator` (`typecheck: NONE`); ruff + `check_layers.py` are the static gates.

## AC-26..AC-32 coverage map

Wave-1 oracle files are unchanged (the QA wave-1 oracle is the authority); the wave-2 probe file is additive black-box coverage closing HTTP-surface gaps.

| AC | Wave-1 oracle test(s) (all passing) | Wave-2 independent probes (all passing) | Status |
|---|---|---|---|
| AC-26 Read-only Android scan → 6 SiteModel tables, complete=false at caps | `test_ac26_scan_replays_android_graph_into_six_site_model_tables`, `test_ac26_default_factory_uses_f075_android_adapter`, `test_ac27_truncated_snapshot_sets_complete_false_with_node_cap` | `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` (route scan feeds a real persisted model end-to-end) | Pass |
| AC-27 Deterministic ordering, idempotency by uuid5, bounds/caps, partial-error persistence | `test_ac27_bounds_defaults_ceilings_and_invalid_bounds`, `test_ac27_screen_and_step_caps_return_partial_model_with_halts`, `test_ac27_truncated_snapshot_sets_complete_false_with_node_cap`, `test_ac27_mid_scan_error_persists_partial_model_and_reraises_typed_error`, `test_ac27_error_before_first_page_writes_no_site_model`, `test_ac27_two_scans_dedupe_by_uuid5_and_ordering_is_deterministic` | `test_w2_scan_route_rejects_out_of_range_bounds_with_typed_invalid_args` (7 bad bounds → HTTP 422 `INVALID_ARGS`, zero adapter construction/calls, zero rows) | Pass |
| AC-28 Suite generation, 0 new rows on regeneration, NO_FLOWS, no web assertions | `test_ac28_suite_generation_writes_suite_cases_and_bindings_in_one_transaction`, `test_ac28_rerun_is_idempotent_and_converges_after_partial_failure`, `test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`, `test_ac28_zero_flow_model_is_rejected_without_writing` | `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` (6-table row delta = 0 on second POST; same `suite_id`, `created == 0`), `test_w2_suites_route_zero_flow_model_is_422_no_flows_without_rows` (HTTP 422, `details.reason == "NO_FLOWS"`, zero rows) | Pass |
| AC-29 Opt-in refusal, tool/typed errors, STALE_REF/AMBIGUOUS_TARGET, iOS UNSUPPORTED_PLATFORM, NOT_FOUND, no 500 | `test_ac29_scan_prechecks_refuse_before_any_adapter_call`, `test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`, `test_ac31_scan_route_returns_scan_and_typed_errors` | `test_w2_suites_route_is_refused_403_when_targets_disabled` (403 `TARGET_DISABLED`, zero rows in all 6 suite tables) | Pass |
| AC-30 Secret masking end-to-end | `test_ac30_scan_masks_secrets_in_envelope_result_and_site_model`, `test_ac30_case_payloads_and_bindings_only_carry_masked_text` | none added (already end-to-end; no gap found) | Pass |
| AC-31 Token gate 401, 16 KiB body / 413, routes, typed errors | `test_ac31_routes_registered_behind_token_and_existing_routes_survive`, `test_ac31_scan_route_returns_scan_and_typed_errors`, `test_ac31_suites_route_returns_suite_and_is_idempotent` | `test_w2_token_gate_refuses_well_formed_bodies_on_both_new_routes` (401 on anonymous + wrong-token well-formed bodies for both routes, zero rows), `test_w2_mobile_body_cap_is_exact_16_kib_boundary` (16384 B parses → 404 `NOT_FOUND`; 16385 B → 413) | Pass |
| AC-32 Compat: schema v10, no forbidden imports, existing surface untouched | `test_ac32_schema_stays_v10_and_new_modules_import_no_forbidden_subsystem`, `test_ac32_existing_m021_surface_and_machine_check_kinds_unchanged` | `check_layers.py` exit 0 (235 files clean), ruff exit 0, 45/45 neighbouring target tests | Pass |

## Wave-2 probe file (additive, 6 probes, green in row 1)

`services/agent-orchestrator/tests/test/test_target_mobile_w2_edges.py`:

1. `test_w2_token_gate_refuses_well_formed_bodies_on_both_new_routes` — anonymous and wrong-bearer valid-size JSON to `POST /targets/scan` and `POST /targets/suites` → 401, zero rows in `site_models`, `test_suites`, `test_cases`, `target_bindings`.
2. `test_w2_suites_route_is_refused_403_when_targets_disabled` — `POST /targets/suites` with `targets.enabled` off → 403 `TARGET_DISABLED`, zero rows across all 6 suite tables.
3. `test_w2_suites_route_zero_flow_model_is_422_no_flows_without_rows` — 0-flow persisted SiteModel over HTTP → 422 `INVALID_ARGS` with `details.reason == "NO_FLOWS"`, zero rows across all 6 suite tables.
4. `test_w2_scan_route_rejects_out_of_range_bounds_with_typed_invalid_args` — 7 out-of-range/mistyped bounds (`max_screens` 51/-1/true/"5", `max_steps` 301/0/false) → 422 `INVALID_ARGS`, adapter never constructed or called, `site_models` count 0.
5. `test_w2_mobile_body_cap_is_exact_16_kib_boundary` — exact 16 KiB body is parsed (reaches 404 `NOT_FOUND`), 16 KiB + 1 byte → 413.
6. `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` — first `POST /targets/suites` creates 1 suite, 4 `suite_cases`, 1 story, 4 scenarios, 4 cases, 10 bindings; second POST returns the same `suite_id`, `created == 0`, and every one of the 6 table counts is unchanged.

## Findings

- **No product defect found.** Row 1 is 32/32 green; neighbouring target tests 45/45 green; ruff exit 0; `check_layers.py` exit 0 on 235 files.
- Every AC-26..AC-32 clause maps to executed, green checks on the validation revision `c9b5b866`; the wave-2 probes close the HTTP-level gaps the wave-1 oracle left (well-formed-body 401 on both new routes, suites 403 opt-in refusal, HTTP `NO_FLOWS`, typed bounds 422, exact body-cap boundary, 6-table zero-delta idempotency).
- The white-box gate scope for F-122 in `docs/intel/_gates.json` (`white_box_scopes.F-122`) matches the six-file command in row 1 exactly, and that command is green on HEAD.
- `test_target_mobile_w2_edges.py` is not registered in `qa/acceptance-map.json`; the wave-1 map remains the oracle registry and the probe file is additive verification.

## Residual risks

- **N-1 concurrent-suite probe still owed** (`dev/05-dev-w1-f-122-mobile-e2e-scan.md`, design plan R-5): the `sqlite3.IntegrityError` catch-and-reconcile path in `mobile_suite.py` `create_suite`/`add_suite_case` is not exercised by a committed deterministic stale-read probe (patch `repository.list_suites`/`list_suite_cases` to miss once, call `generate_mobile_suite`, assert same `suite_id`, `created == 0`, no IntegrityError). Owner: QA/developer follow-up; no observed failure, developer proved red→green with a throwaway scratch repro.
- **F-5/F-10 deferred to F-075 adapter maintainer** (design plan R-4): `android.py` bounds regex parses only `[x1,y1,x2,y2]` and collapses uiautomator `[x1,y1][x2,y2]` to `[0,0,0,0]`; `scan.py` orders candidates by bounds then XML document index until fixed. Restore the D-2 `(role,name,resource_id,ref)` tie-break with a real-bounds oracle then. Out of F-122 scope, documented.
- **Accepted residuals carried in the design plan (R-5)**: F-4 fail-open direct-service default, F-6 `machine_checks` superset, F-9 `latest(project_id)` fallback — documented, no code change this wave.
- **R-2 (owner: M-032 designer)**: switch to F-108/F-109 suite service / mobile assertion kinds when they land; HTTP contract unchanged.
- **N-2**: residual private `_APP_REF_RE` copies in `android.py`, `ios.py`, `desktop.py` (out of F-122 scope) — owner adapter maintainers.
- The shared main worktree carries unrelated modified/untracked files from other lanes; the orchestrator should commit this report by pathspec only.
