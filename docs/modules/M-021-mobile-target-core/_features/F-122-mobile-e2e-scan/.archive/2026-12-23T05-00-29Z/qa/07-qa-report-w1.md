---
stage: engineering-qa-engineer-wave-1
status: complete
verdict: Pass
confidence: high
module: M-021
feature: F-122
feature-name: "Mobile E2E Context Scan & Suite"
generated: 2026-12-23
inputs:
  - docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/ba/00-lean-spec.md
  - docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/feature-brief.md
  - docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/design/00-design-plan.md
  - docs/intel/_intake/TRI-1797929801218-4563.json
---

# QA wave-1 — F-122 Mobile E2E Context Scan & Suite (AC-26..AC-32)

## Summary

Wave-1 acceptance oracle authored before implementation, pinned to the approved
feature brief, `ba/00-lean-spec.md` and `design/00-design-plan.md` (D-1..D-3).
No production source was edited.

- **Oracles**: 20 acceptance tests across 4 files + 1 shared support module.
- **Map**: `qa/acceptance-map.json` — every acceptance criterion AC-26..AC-32 has
  at least one executable oracle; 22 map entries (AC-26 x3, AC-27 x5, AC-28 x4,
  AC-29 x3, AC-30 x2, AC-31 x3, AC-32 x2).
- **Actual outcome on this revision (pre-dev)**: 20/20 red, every failure for the
  expected pre-development reason (`app.targets.scan` / `app.targets.mobile_suite`
  not importable, `POST /targets/scan` not registered). No test failed because of
  a harness, fixture or syntax defect.
- **Lint**: ruff clean on all 5 new test files (exit 0).
- **Verdict**: Pass (the oracle is complete and executable; product red is
  expected until wave-2 development ships).

## Files authored (all new; production tree untouched)

| File | Role |
|---|---|
| `services/agent-orchestrator/tests/test/mobile_e2e_oracle_support.py` | Shared offline graph-replay fixture, DB/profile seeding, route adapter patch, tolerance helpers |
| `services/agent-orchestrator/tests/test/test_target_mobile_scan.py` | AC-26, AC-27, AC-29 (scan), AC-30 (scan) — 10 tests |
| `services/agent-orchestrator/tests/test/test_target_mobile_suite.py` | AC-28, AC-29 (suite), AC-30 (suite) — 5 tests |
| `services/agent-orchestrator/tests/test/test_target_mobile_route.py` | AC-31 routes + AC-29 HTTP statuses — 3 tests |
| `services/agent-orchestrator/tests/test/test_target_mobile_compat.py` | AC-32 compatibility / no-touch — 2 tests |
| `docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/qa/acceptance-map.json` | AC → test map |
| `docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/qa/07-qa-report-w1.md` | This report |

Deliberately not touched: the intake edit targets `app/agents/test_architect.py`,
`app/generator/api_test.py`, `app/schemas/test_artifact.py` belong to other
modules; frozen files `migrations.py`, `pyproject.toml`, `ipc.schema.json`,
`a11y_snapshot.py`, `secret_masker.py`, `desktop.py`, `test_artifact.py` and all
Rust crates are outside this seat's write scope and were not modified.

## Pinned oracle seams (from design plan 00-design-plan.md, D-1..D-3)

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
| AC-26 | `test_target_mobile_scan.py::test_ac26_scan_replays_android_graph_into_six_site_model_tables`, `::test_ac26_default_factory_uses_f075_android_adapter`, `::test_ac27_two_scans_dedupe_by_uuid5_and_ordering_is_deterministic` | Two oracles: scan result envelope + persisted 6-table row counts and `SiteModelStore.load` round trip; default factory constructs the F-075 `AndroidTargetAdapter`; second scan is a uuid5 no-op |
| AC-27 | `test_target_mobile_scan.py::test_ac27_bounds_defaults_ceilings_and_invalid_bounds`, `::test_ac27_screen_and_step_caps_return_partial_model_with_halts`, `::test_ac27_truncated_snapshot_sets_complete_false_with_node_cap`, `::test_ac27_mid_scan_error_persists_partial_model_and_reraises_typed_error`, `::test_ac27_error_before_first_page_writes_no_site_model` | Boundary values for bounds (`0`, `-1`, ceiling+1, bool, non-int); state transitions for cap/truncation/mid-scan error; asserts partial model persisted, `complete=false`, halt code, typed error details, masked message, and zero write before first page |
| AC-28 | `test_target_mobile_suite.py::test_ac28_suite_generation_writes_suite_cases_and_bindings_in_one_transaction`, `::test_ac28_rerun_is_idempotent_and_converges_after_partial_failure`, `::test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`, `::test_ac28_zero_flow_model_is_rejected_without_writing` | Response + persisted rows (`test_suites`, `suite_cases`, `test_stories`, `test_scenarios`, `test_cases`, `target_bindings`); F-077 `evaluate_machine_checks` re-evaluates generated checks against page envelopes; rerun idempotence and convergence after simulated write failure; NO_FLOWS rejected with 0 writes |
| AC-29 | `test_target_mobile_scan.py::test_ac29_scan_prechecks_refuse_before_any_adapter_call`; `test_target_mobile_suite.py::test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals`; `test_target_mobile_route.py::test_ac31_scan_route_returns_scan_and_typed_errors` | Decision table over 404 / 403 / 501 / 422 / 503; asserts zero adapter calls and zero persisted rows for every refusal; unknown site hash/model → 404; app_ref mismatch → 422 |
| AC-30 | `test_target_mobile_scan.py::test_ac30_scan_masks_secrets_in_envelope_result_and_site_model`; `test_target_mobile_suite.py::test_ac30_case_payloads_and_bindings_only_carry_masked_text` | Raw secret strings absent from scan result, loaded SiteModel, case payloads and bindings; masked element name `api_key=[REDACTED_*]` present; navigation-only action set asserted on the adapter call log |
| AC-31 | `test_target_mobile_route.py::test_ac31_routes_registered_behind_token_and_existing_routes_survive`, `::test_ac31_scan_route_returns_scan_and_typed_errors`, `::test_ac31_suites_route_returns_suite_and_is_idempotent` | HTTP: routes registered additively; 401 before oversized body (420-byte-cap path); 413 on >16 KiB body; 422 malformed JSON/bounds; 200 bodies; 403/404/501/422 typed codes; second suite POST idempotent |
| AC-32 | `test_target_mobile_compat.py::test_ac32_schema_stays_v10_and_new_modules_import_no_forbidden_subsystem`, `::test_ac32_existing_m021_surface_and_machine_check_kinds_unchanged` | Static invariants: `SCHEMA_VERSION == 10`, `_LADDER` keys 1..10; AST import scan of `app/targets/scan.py` and `app/targets/mobile_suite.py` (no generator, no `schemas.test_artifact`, no vision/Appium/HTTP); existing `/targets/*` routes, adapter methods, `MACHINE_CHECK_KINDS`, `SITE_MODEL_SCHEMA_VERSION == 2` unchanged |

## Reused existing coverage (not duplicated, left untouched)

- `services/agent-orchestrator/tests/test/test_target_adapter_core.py` (F-074 core / HTTP surface)
- `services/agent-orchestrator/tests/test/test_target_android.py` (F-075 adapter)
- `services/agent-orchestrator/tests/test/test_target_mobile_evidence.py` (F-077 `evaluate_machine_checks`)
- `services/agent-orchestrator/tests/test/test_suite_storage.py` and `test_suite_migration_v10.py` (M-002/F-106 v10 storage)
- M-032/F-108/F-109 suite/assertion tests — consumed read-only through `test_suites` / `suite_cases` / `machine_checks`

## Executed evidence (this revision)

| Gate | Command (workdir `services/agent-orchestrator/`) | Exit | Deciding output / receipt |
|---|---|---|---|
| Lint | `python -m ruff check tests/test/mobile_e2e_oracle_support.py tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py` | 0 | `All checks passed!` |
| Oracle run (final) | `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py -q` | 1 (expected red) | `20 failed, 20 total` — receipt `run_call_00_01dCjtGKIhzLdd4Zbn0l0353`; every failure is `No module named 'app.targets.scan'` / `'app.targets.mobile_suite'` / `POST /targets/scan is not registered` |
| Oracle run (first) | same four files | 1 | `20 failed, 20 total` — receipt `run_call_01_jzQuUDmfvZ1QRRDl2ELt1770`; classified **oracle defect** (`migrations.migrate` not called in fixture, router path prefix doubled) — fixed, not a product signal; superseded by the final receipt |

Pre-implementation red is expected: `app/targets/scan.py`,
`app/targets/mobile_suite.py` and the two routes do not exist yet (wave-2
development owns them). Once development lands, the same four files are the
regression gate; a remaining red then is a product defect.

## Gaps and notes for wave-2 / gate owner

- `note:` `python scripts/check_layers.py` was not run by this seat (shell call
  interrupted); AC-32's executable oracle enforces the same app-package /
  no-forbidden-import invariant statically via AST. The repository-level gate
  still runs `check_layers.py` as declared by AGENTS.md.
- `note:` Frozen no-touch files (AC-32) are verified by the wave-2 diff: the
  diff must contain no change to `services/agent-orchestrator/app/storage/migrations.py`,
  `services/agent-orchestrator/pyproject.toml`, `docs/ipc.schema.json`,
  `services/agent-orchestrator/app/browser/a11y_snapshot.py`,
  `services/agent-orchestrator/app/security/secret_masker.py`,
  `services/agent-orchestrator/app/targets/desktop.py`,
  `services/agent-orchestrator/app/schemas/test_artifact.py`, or any Rust crate.
- `note:` Test-setup fault injection for "partial failure leaves at most an
  empty suite" is proven by monkeypatching `repository.write_tx` once
  (`test_ac28_rerun_is_idempotent_and_converges_after_partial_failure`).
- `assumption:` Oracle seam names follow `design/00-design-plan.md` verbatim;
  where the design allows alternative key shapes the oracle uses tolerance
  helpers (`page_urls`, `flow_names`, `halt_codes`, `locator_strategies`,
  `step_action`) so the criterion, not an incidental serialization choice, is
  asserted. Any deviation from the pinned seam is a design/oracle reconciliation
  item for wave-2, not a silent pass.

## Verdict — Pass (20 oracles + map; 20/20 red for the expected pre-dev reason; ruff green)
