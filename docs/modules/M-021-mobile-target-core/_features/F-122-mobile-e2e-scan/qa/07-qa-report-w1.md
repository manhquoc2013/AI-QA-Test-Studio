---
stage: engineering-qa-engineer-wave-1
status: complete
verdict: Pass
confidence: high
module: M-021
feature: F-122
feature-name: "Mobile E2E Context Scan & Suite"
rework: 1
generated: 2026-12-23
inputs:
  - docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/ba/00-lean-spec.md
  - docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/feature-brief.md
  - docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/design/00-design-plan.md
  - docs/intel/_intake/TRI-1797929801218-4563.json
---

# QA wave-1 — F-122 Mobile E2E Context Scan & Suite (AC-26..AC-32)

## Summary

Wave-1 acceptance oracle pinned to the approved feature brief, `ba/00-lean-spec.md`
and `design/00-design-plan.md` (D-1..D-3). Rework round 1 corrected three
oracle defects found when the backend wave-1 implementation landed
(`app/targets/scan.py`, `app/targets/mobile_suite.py`, `app/targets/__init__.py`,
`app/api/targets_router.py`); no `app/**` implementation file was edited and no
product bug remains.

- **Oracles**: 20 acceptance tests across 4 test files + 1 shared support module.
- **Map**: `qa/acceptance-map.json` — unchanged (22 entries; AC-26 x3, AC-27 x5,
  AC-28 x4, AC-29 x3, AC-30 x2, AC-31 x3, AC-32 x2; test names unchanged).
- **Result on current revision**: **20 passed, 20 total** (exit 0) in
  `services/agent-orchestrator`; ruff clean (exit 0).
- **Verdict**: Pass — the oracle is complete, executable and green against the
  backend wave-1 implementation.

## Rework round 1 — three oracle defects corrected

All three were oracle-side defects (the backend implementation matches the
signed design); none required an implementation change.

| # | File / site | Defect | Correction |
|---|---|---|---|
| 1 | `tests/test/test_target_mobile_scan.py` (AC-26 flow-order assertion) | Compared `model["flows"]` loaded via `SiteModelStore.load` (returns `ORDER BY name`, frozen `app/explorer/store.py` and design D-3) against BFS order `expected_flow_names`. | Changed to `sorted(f["name"] for f in model["flows"]) == sorted(flows)`; BFS ordering of `result["flows"]` remains asserted on the scan-result lines. |
| 2 | `tests/test/test_target_mobile_suite.py` (AC-30 binding payload text) | `row[4]` indexed a one-column `SELECT locator_json FROM target_bindings`, raising `IndexError`. | Changed to `row[0]`. |
| 3 | `tests/test/test_target_mobile_route.py` (`_route_index`, AC-31) | Iterated `app.routes` assuming flat `path`/`methods` entries. Installed FastAPI 0.165.2 keeps `include_router` mounts as `_IncludedRouter` wrappers with no flat `path`, so both new and existing `/targets/*` routes were missing from the index. | `_route_index` now resolves effective routes via `fastapi.routing.iter_route_contexts` (unwrapping included routers), with a recursive `routes` / `original_router` fallback for older FastAPI versions; the additive-route assertions now see new and existing `/targets/*` routes. |

Intermediate rework receipt: `run_call_00_3xuo0RPAE2lEW1e4WHFV1204` gave
19 passed / 1 failed after fixes 1–2, isolating defect 3; an inspection run
(`run_call_00_FRmXor53u8n7HCN0QWrE5496`) identified the `_IncludedRouter`
wrapper type under FastAPI 0.165.2, after which the final run below is green.
No failure was masked or skipped.

## Files owned

| File | Role |
|---|---|
| `services/agent-orchestrator/tests/test/mobile_e2e_oracle_support.py` | Shared offline graph-replay fixture, DB/profile seeding, route adapter patch, tolerance helpers |
| `services/agent-orchestrator/tests/test/test_target_mobile_scan.py` | AC-26, AC-27, AC-29 (scan), AC-30 (scan) — 10 tests |
| `services/agent-orchestrator/tests/test/test_target_mobile_suite.py` | AC-28, AC-29 (suite), AC-30 (suite) — 5 tests |
| `services/agent-orchestrator/tests/test/test_target_mobile_route.py` | AC-31 routes + AC-29 HTTP statuses — 3 tests |
| `services/agent-orchestrator/tests/test/test_target_mobile_compat.py` | AC-32 compatibility / no-touch — 2 tests |
| `docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/qa/acceptance-map.json` | AC → test map (22 entries, unchanged) |
| `docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/qa/07-qa-report-w1.md` | This report |

Frozen files (`app/storage/migrations.py`, `pyproject.toml`, `docs/ipc.schema.json`,
`app/browser/a11y_snapshot.py`, `app/security/secret_masker.py`,
`app/targets/desktop.py`, `app/schemas/test_artifact.py`, Rust crates) were not
touched; the intake edit targets (`app/agents/test_architect.py`,
`app/generator/api_test.py`, `app/schemas/test_artifact.py`) belong to other
modules and were not touched.

## Pinned oracle seams (design plan 00-design-plan.md, D-1..D-3)

| Seam | Pinned contract used by the oracle |
|---|---|
| Scan service | `app.targets.scan.MobileScanService(conn, *, settings=None, enabled_reader=None, adapter_factory=None).scan(project_id, profile_id, *, max_screens=None, max_steps=None)` |
| Bounds | defaults `max_screens=10, max_steps=60, max_nodes=150`; ceilings `50 / 300`; invalid → `INVALID_ARGS` 422 before any adapter call |
| Scan result | `{project_id, profile_id, app_ref, site_model_id, site_hash, pages, flows, complete, bounds, halts}` |
| Adapter seam | `snapshot(profile, enabled=True)` and `act(snapshot_id, ref, action)`; actions restricted to `launch`, `tap`, `back` |
| Screen key | `sha256(canonical_json([[role, name, resource_id, class_name, clickable] ...]))[:16]`; page URL `android://<app_ref>/<screen_key>`; flow name `<app_ref>:<screen_key>` |
| Locator ladder | `resource_id` → `accessibility_id` → `text` (only when `value != name`) → `class_bounds` |
| Flow edges | one tap edge per BFS hop (`trigger = {page_url, role, name}`) + one back edge (`trigger = None`) per newly discovered screen |
| Suite generator | `app.targets.mobile_suite.generate_mobile_suite(repository, conn, *, project_id, profile_id, site_hash=None, site_model_id=None, settings=None, enabled_reader=None)`; suite name `android:e2e:<app_ref>`; `suite_id` prefix `SUITE-`; ids `mstory-`/`mscn-`/`mcase-<16 hex>` |
| Case shape | one case per flow; `binding_status='BOUND'`, `review_flag='VERIFIED'`, `test_type='e2e'`, `priority='High'`, `script_path IS NULL`; `payload_json` carries `machine_checks`, `assertions`, `steps`, `flow_name`, `page_url`, `target_kind='android'`, `app_ref`; no web selector key |
| Bindings | `target_bindings`: step 0 `role='app'`, `name=app_ref`; one row per tap/back step; `locator_json` carries `app_ref`, `action`, `page_url`, `locators` |
| HTTP | `POST /targets/scan`, `POST /targets/suites` on the targets router behind the settings token; 16 KiB body cap → 413 before parse; 401 before body read |
| Precheck order | project/profile `NOT_FOUND` 404 → opt-in `TARGET_DISABLED` 403 → iOS `UNSUPPORTED_PLATFORM` 501 / other non-android `INVALID_ARGS` 422 → bad `app_ref`/bounds 422 → missing adb `TOOL_UNAVAILABLE` 503 |

## Fixture graph (offline, no device / no adb / no network)

Four screens in `mobile_e2e_oracle_support.SCREENS`:

- `home` (entry): Orders, Search, Profile clickable + Disabled (`enabled=false`, excluded).
- `orders`: `First order` (no resource-id, self-loop).
- `search`: `Filter` x2 (distinct resource-ids, duplicate role+name → `ambiguous=true`),
  `More` x2 (no resource-id, duplicate role+name → `stable=false`, `review_flag=true`).
- `profile`: `Save` + `api_key=sk-…` button (masked name in the element model),
  plus non-clickable `password=…` text node.

Derived expectations asserted by the oracle: 4 pages, 10 elements, 4 flows,
13 flow edges (10 tap hops + 3 back edges), 10 `target_bindings` rows, 4 cases,
4 scenarios, 1 story, 1 suite.

## Coverage map (AC-26..AC-32, one-to-one)

| AC | Oracle(s) | Technique / falsifiable observation |
|---|---|---|
| AC-26 | `test_target_mobile_scan.py::test_ac26_scan_replays_android_graph_into_six_site_model_tables`, `::test_ac26_default_factory_uses_f075_android_adapter`, `::test_ac27_two_scans_dedupe_by_uuid5_and_ordering_is_deterministic` | Two oracles: scan result envelope + persisted 6-table row counts and `SiteModelStore.load` round trip (flows compared name-sorted per D-3); default factory constructs the F-075 `AndroidTargetAdapter`; second scan is a uuid5 no-op |
| AC-27 | `test_target_mobile_scan.py::test_ac27_bounds_defaults_ceilings_and_invalid_bounds`, `::test_ac27_screen_and_step_caps_return_partial_model_with_halts`, `::test_ac27_truncated_snapshot_sets_complete_false_with_node_cap`, `::test_ac27_mid_scan_error_persists_partial_model_and_reraises_typed_error`, `::test_ac27_error_before_first_page_writes_no_site_model` | Boundary values for bounds (`0`, `-1`, ceiling+1, bool, non-int); state transitions for cap/truncation/mid-scan error; asserts partial model persisted, `complete=false`, halt code, typed error details, masked message, and zero write before first page |
| AC-28 | `test_target_mobile_suite.py::test_ac28_suite_generation_writes_suite_cases_and_bindings_in_one_transaction`, `::test_ac28_rerun_is_idempotent_and_converges_after_partial_failure`, `::test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`, `::test_ac28_zero_flow_model_is_rejected_without_writing` | Response + persisted rows (`test_suites`, `suite_cases`, `test_stories`, `test_scenarios`, `test_cases`, `target_bindings`); F-077 `evaluate_machine_checks` re-evaluates generated checks against page envelopes; rerun idempotence and convergence after simulated write failure; NO_FLOWS rejected with 0 writes |
| AC-29 | `test_target_mobile_scan.py::test_ac29_scan_prechecks_refuse_before_any_adapter_call`; `test_target_mobile_suite.py::test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`; `test_target_mobile_route.py::test_ac31_scan_route_returns_scan_and_typed_errors` | Decision table over 404 / 403 / 501 / 422 / 503; asserts zero adapter calls and zero persisted rows for every refusal; unknown site hash/model → 404; app_ref mismatch → 422 |
| AC-30 | `test_target_mobile_scan.py::test_ac30_scan_masks_secrets_in_envelope_result_and_site_model`; `test_target_mobile_suite.py::test_ac30_case_payloads_and_bindings_only_carry_masked_text` | Raw secret strings absent from scan result, loaded SiteModel, case payloads and bindings; masked element name `api_key=[REDACTED_*]` present; navigation-only action set asserted on the adapter call log |
| AC-31 | `test_target_mobile_route.py::test_ac31_routes_registered_behind_token_and_existing_routes_survive`, `::test_ac31_scan_route_returns_scan_and_typed_errors`, `::test_ac31_suites_route_returns_suite_and_is_idempotent` | HTTP: routes registered additively (effective route index resolves included routers); 401 before oversized body; 413 on >16 KiB body; 422 malformed JSON/bounds; 200 bodies; 403/404/501/422 typed codes; second suite POST idempotent |
| AC-32 | `test_target_mobile_compat.py::test_ac32_schema_stays_v10_and_new_modules_import_no_forbidden_subsystem`, `::test_ac32_existing_m021_surface_and_machine_check_kinds_unchanged` | Static invariants: `SCHEMA_VERSION == 10`, `_LADDER` keys 1..10; AST import scan of `app/targets/scan.py` and `app/targets/mobile_suite.py` (no generator, no `schemas.test_artifact`, no vision/Appium/HTTP); existing `/targets/*` routes, adapter methods, `MACHINE_CHECK_KINDS`, `SITE_MODEL_SCHEMA_VERSION == 2` unchanged |

## Reused existing coverage (not duplicated, left untouched)

- `services/agent-orchestrator/tests/test/test_target_adapter_core.py` (F-074 core / HTTP surface)
- `services/agent-orchestrator/tests/test/test_target_android.py` (F-075 adapter)
- `services/agent-orchestrator/tests/test/test_target_mobile_evidence.py` (F-077 `evaluate_machine_checks`)
- `services/agent-orchestrator/tests/test/test_suite_storage.py` and `test_suite_migration_v10.py` (M-002/F-106 v10 storage)
- M-032/F-108/F-109 suite/assertion tests — consumed read-only through `test_suites` / `suite_cases` / `machine_checks`

## Executed evidence (this revision, post-rework)

All commands executed from `services/agent-orchestrator` against the current
worktree (backend wave-1 implementation present; only the three oracle test
files edited in this round).

| Gate | Command | Exit | Deciding output / receipt |
|---|---|---|---|
| Oracle run (final) | `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py -q` (equivalent to `python -m pytest` on the same exact files) | 0 | `20 passed in 10.77s`, 20 total — receipt `run_call_00_UO3cSYvAC3zyLeYYOBEk0781` |
| Lint | `python -m ruff check tests/test/mobile_e2e_oracle_support.py tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py` | 0 | `All checks passed!` |

Rework intermediate receipts for traceability:
`run_call_00_3xuo0RPAE2lEW1e4WHFV1204` — 19 passed / 1 failed (AC-31 route
index still missed included routers); `run_call_00_FRmXor53u8n7HCN0QWrE5496` —
diagnostic on FastAPI 0.165.2 `_IncludedRouter`; both superseded by the final
green receipt above.

## Gaps and notes for wave-2 / gate owner

- `note:` Repository-level `python scripts/check_layers.py` and Rust gates are
  not part of this seat's exact-file rework command; AC-32's executable oracle
  enforces the app-package / no-forbidden-import invariant statically via AST.
- `note:` Frozen no-touch files (AC-32) are verified by the wave-2 diff: no
  change to `app/storage/migrations.py`, `pyproject.toml`, `docs/ipc.schema.json`,
  `app/browser/a11y_snapshot.py`, `app/security/secret_masker.py`,
  `app/targets/desktop.py`, `app/schemas/test_artifact.py`, or any Rust crate.
- `note:` `_route_index` uses `fastapi.routing.iter_route_contexts` when
  present (FastAPI >= 0.165) and falls back to recursive `routes` /
  `original_router` unwrapping for older FastAPI versions allowed by
  `fastapi>=0.115,<1`.
- `assumption:` Oracle seam names follow `design/00-design-plan.md` verbatim;
  tolerance helpers (`page_urls`, `flow_names`, `halt_codes`,
  `locator_strategies`, `step_action`) assert criteria rather than incidental
  serialization details.

## Verdict — Pass (20/20 oracles green; 3 oracle defects corrected; ruff clean)
