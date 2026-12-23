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
- Validation candidate named by the replay/re-dispatch: `49fcbf8ea70b7f28cd0e785bbc6a273b4d6c3114`.
- Validation revision named by the dispatch: `c02b799083a8812939c380cec7f3f0cd3c2df779`.
- Worktree HEAD when the battery ran: merge-only commits from other lanes landed during the session (`72da452d1`, `ca28adc46`, `a0e46b0d9`); `git diff --stat c02b799083..HEAD -- services/agent-orchestrator/app/targets services/agent-orchestrator/app/api services/agent-orchestrator/tests/test` is **empty**, so F-122 code and tests are byte-identical to the validation revision.
- F-122 code history: `app/targets/scan.py`, `app/targets/mobile_suite.py`, `app/targets/__init__.py` last touched at `6cde78490`; `app/api/targets_router.py` unchanged since wave 1. `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests/test` is empty.
- This seat edited no `app/**` file and no wave-1 oracle file; no `git commit` was run. The only write is this report.

## Commands and receipts (fresh on the validation code)

All pytest commands ran from `services/agent-orchestrator` with `pytest <exact files> -q`.

| # | Command | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py tests/test/test_target_mobile_w2_edges.py tests/test/test_target_mobile_evidence.py -q` | 0 | 32 passed / 32 in 14.71s | `run_call_00_oYBLsWB8EVY2NvVoa1Cg6180` |
| 2 | `pytest tests/test/test_target_android.py -q` | 0 | 6 passed / 6 in 0.64s | `run_call_00_rij2iQ4z0Okejf8Ix4Ks9169` |
| 3 | `pytest tests/test/test_target_adapter_core.py -q` | 0 | 9 passed / 9 in 4.44s | `run_call_01_sP6iqMtsrDerR1EOmqFo1078` |
| 4 | `pytest tests/test/test_target_ios.py -q` | 0 | 5 passed / 5 in 0.65s | `run_call_02_VztnTmNfjSwwyJWJIWJX1344` |
| 5 | `pytest tests/test/test_target_desktop.py -q` | 0 | 13 passed / 13 in 1.70s | `run_call_03_A1xHRWg98ewNbiPbpdNf4836` |
| 6 | `pytest tests/test/test_target_desktop_scan.py -q` | 0 | 7 passed / 7 in 4.73s | `run_call_04_2mH3sxftU9Noxh8pynbn8167` |
| 7 | `pytest tests/test/test_target_desktop_evidence.py -q` | 0 | 5 passed / 5 in 0.70s | `run_call_05_CpbBTf022RQgtLeMpt6w3758` |
| 8 | `python -m ruff check app tests` (from `services/agent-orchestrator`) | 0 | `All checks passed!` | recorded by `lint` tool on this HEAD |
| 9 | `python scripts/check_layers.py` (from repo root) | 0 | `check_layers: OK - 235 file(s) scanned, imports clean` | executed this session |

- Row 1 splits as: wave-1 oracle 4 files = 20 tests, wave-2 edge probes = 6 tests, pre-existing `test_target_mobile_evidence.py` (M-021/F-077, AC-20..AC-25) = 6 tests; total 32/32.
- `test_targets*.py`: **no such files** in `services/agent-orchestrator/tests/test/` (checked via glob and `git ls-files`); every existing `test_target_*.py` neighbour is covered in rows 2–7, 45/45 green.
- Row 1 includes `test_target_mobile_evidence.py` as the dispatch instructed; it is not an F-122 oracle file and is listed separately for clarity.

## AC-26..AC-32 coverage map

Wave-1 oracle files are unchanged; the wave-2 probe file remains additive black-box coverage where the wave-1 oracle had gaps.

| AC | Oracle test(s) | Wave-2 independent probes | Status |
|---|---|---|---|
| AC-26 Read-only Android scan → 6 SiteModel tables | `test_ac26_scan_replays_android_graph_into_six_site_model_tables`, `test_ac26_default_factory_uses_f075_android_adapter` | `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` (route scan feeds a real persisted model) | Pass |
| AC-27 Bounds, caps/halts, partial-error persistence, deterministic ordering | `test_ac27_bounds_defaults_ceilings_and_invalid_bounds`, `test_ac27_screen_and_step_caps_return_partial_model_with_halts`, `test_ac27_truncated_snapshot_sets_complete_false_with_node_cap`, `test_ac27_mid_scan_error_persists_partial_model_and_reraises_typed_error`, `test_ac27_error_before_first_page_writes_no_site_model`, `test_ac27_two_scans_dedupe_by_uuid5_and_ordering_is_deterministic` | `test_w2_scan_route_rejects_out_of_range_bounds_with_typed_invalid_args` (HTTP 422 + `INVALID_ARGS` for 51 / -1 / true / "5" / 301 / 0 / false, zero adapter calls and zero rows) | Pass |
| AC-28 Suite generation, idempotency, NO_FLOWS | `test_ac28_suite_generation_writes_suite_cases_and_bindings_in_one_transaction`, `test_ac28_rerun_is_idempotent_and_converges_after_partial_failure`, `test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`, `test_ac28_zero_flow_model_is_rejected_without_writing` | `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` (full 6-table row delta = 0 on second POST), `test_w2_suites_route_zero_flow_model_is_422_no_flows_without_rows` (HTTP mapping of `NO_FLOWS` + zero rows) | Pass |
| AC-29 Prechecks/enablement before adapter or writes | `test_ac29_scan_prechecks_refuse_before_any_adapter_call`, `test_ac31_scan_route_returns_scan_and_typed_errors`, suite lookup/refusal oracle | `test_w2_suites_route_is_refused_403_when_targets_disabled` (403 `TARGET_DISABLED`, zero suite rows) | Pass |
| AC-30 Secret masking end-to-end | `test_ac30_scan_masks_secrets_in_envelope_result_and_site_model`, `test_ac30_case_payloads_and_bindings_only_carry_masked_text` | none added (already end-to-end masked; no gap found) | Pass |
| AC-31 HTTP surface, token gate, 16 KiB body, typed errors | `test_ac31_routes_registered_behind_token_and_existing_routes_survive`, `test_ac31_scan_route_returns_scan_and_typed_errors`, `test_ac31_suites_route_returns_suite_and_is_idempotent` | `test_w2_token_gate_refuses_well_formed_bodies_on_both_new_routes` (401 on normal and wrong-token well-formed bodies, zero rows), `test_w2_mobile_body_cap_is_exact_16_kib_boundary` (16384 B parses → 404, 16385 B → 413) | Pass |
| AC-32 Compatibility, schema v10, no forbidden imports | `test_ac32_schema_stays_v10_and_new_modules_import_no_forbidden_subsystem`, `test_ac32_existing_m021_surface_and_machine_check_kinds_unchanged` | none added (`check_layers.py` 235 files clean, ruff clean, 6 neighbouring target files 45/45) | Pass |

## Wave-2 probe file (additive, 6 probes, green)

`services/agent-orchestrator/tests/test/test_target_mobile_w2_edges.py`:

1. `test_w2_token_gate_refuses_well_formed_bodies_on_both_new_routes` — anonymous and wrong-bearer valid-size JSON to `POST /targets/scan` and `POST /targets/suites` → 401, zero rows in `site_models`, `test_suites`, `test_cases`, `target_bindings`.
2. `test_w2_suites_route_is_refused_403_when_targets_disabled` — `POST /targets/suites` with targets opt-in off → 403 `TARGET_DISABLED`, zero rows across all 6 suite tables.
3. `test_w2_suites_route_zero_flow_model_is_422_no_flows_without_rows` — 0-flow persisted SiteModel over HTTP → 422 `INVALID_ARGS` with `details.reason == "NO_FLOWS"`, zero rows across all 6 suite tables.
4. `test_w2_scan_route_rejects_out_of_range_bounds_with_typed_invalid_args` — 7 bad bounds at the HTTP layer → 422 with `detail.code == "INVALID_ARGS"`, adapter never constructed or called, `site_models` count 0.
5. `test_w2_mobile_body_cap_is_exact_16_kib_boundary` — exact 16 KiB body is parsed (reaches 404 `NOT_FOUND`), 16 KiB + 1 byte → 413.
6. `test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables` — first `POST /targets/suites` creates 1 suite, 4 `suite_cases`, 1 story, 4 scenarios, 4 cases, 10 bindings; second POST returns the same `suite_id`, `created == 0`, and all 6 table counts unchanged.

## Findings

- **No product defect found.** All 32 tests in the six-file battery pass; all 45 neighbouring target tests pass; ruff exit 0; `check_layers.py` exit 0 on 235 files.
- All AC-26..AC-32 clauses map to executed, green checks on the validation code; wave-2 probes close the HTTP-level gaps (well-formed-body 401, suites 403 opt-in, HTTP `NO_FLOWS`, typed bounds 422, exact body-cap boundary, 6-table idempotent zero-delta).
- Replay reconciliation (D-1/D-3/D-4: machine_checks superset, `store.latest` fallback, fail-open direct-service default) matches delivered bytes per `reviewer/08-review-report.md`; receipts above are fresh on top of that rework, superseding the earlier report pinned to `aa8462ca`.

## Residual risks

- **N-1 concurrent-suite probe still owed** (`dev/05-dev-w1-f-122-mobile-e2e-scan.md:13-14`, `design/00-design-plan.md` R-5): the `sqlite3.IntegrityError` catch-and-reconcile path in `mobile_suite.py` `create_suite`/`add_suite_case` is not yet exercised by a committed deterministic stale-read probe (patch `repository.list_suites` / `list_suite_cases` to miss once, call `generate_mobile_suite`, assert same `suite_id`, `created=0`, no IntegrityError). Owner: QA / developer follow-up; no observed failure.
- **F-5/F-10 deferred to F-075 adapter maintainer** (R-4): `android.py:28,76-80` `_BOUNDS_RE` parses only `[x1,y1,x2,y2]` → `[0,0,0,0]` on uiautomator `[x1,y1][x2,y2]`; `scan.py:106-117` orders candidates by bounds then XML document index until fixed; restore D-2 `(role,name,resource_id,ref)` tie-break with a real-bounds oracle then. Out of F-122 scope, documented.
- **Accepted residuals carried in the plan** (R-5): F-4 fail-open direct-service default, F-6 `machine_checks` superset, F-9 `latest(project_id)` fallback — documented, no code change.
- **R-2 (owner: M-032 designer)**: switch to F-108/F-109 suite service / mobile assertion kinds when they land, HTTP contract unchanged.
- **N-2**: residual private `_APP_REF_RE` copies in `android.py:27`, `ios.py:27`, `desktop.py:31` (out of F-122 scope) — owner adapter maintainers.
- Shared main worktree: HEAD advanced via merge-only commits from other lanes during the session; F-122 paths are unchanged (`git diff` empty against `c02b799083`). Orchestrator should commit this report by pathspec.
- `test_target_mobile_w2_edges.py` is not registered in `qa/acceptance-map.json`; the wave-1 map remains the oracle registry and the probe file is additive verification.
