---
module: M-029
feature: F-126
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-23
source: ba/00-lean-spec.md (AC-19..AC-24); feature-brief.md; design/00-design-plan.md (S1-S6, OD-8..OD-11)
---

# QA Wave-1 Report — F-126 Usage & Cost Ledger by Routing Tier

## Summary
- Acceptance map `qa/acceptance-map.json` (AC-19..AC-24; 21 new oracle cases + 11 reused); oracle `services/agent-orchestrator/tests/test/test_usage_tier_ledger.py` (21 tests, test-first, written against the frozen F-126 brief/lean spec/design).
- Rework round 1 (attempt 2, committed at `d68d261e9`): `test_ac22_unpriced_and_zero_token_boundaries` keyed `role_model_stats` entries by `role` only, collapsing the two models per role ("mixed", "zero", "priced-plus-unpriced-zero"). Fixed to key by `(role, model)` with an explicit ascending `(role, model)` ordering assertion and all 8 per-`(role, model)` entries asserted (mixed priced/unpriced; zero priced/unpriced; unpriced-zero; zero-priced; priced-plus-unpriced-zero priced/unpriced). All other assertions and tests unchanged; no app source or other test file touched.
- Rework round 2 (attempt 4, gate finding `acceptance_oracle · acceptance_case_test_missing`, `acceptance-map.json#AC-24`): the map's AC-24 reused entry named `test_usage_migration_v8.py::test_ac1_schema_version_is_nine_and_fresh_db_lands_on_nine`, which no longer exists — F-106's schema-v10 change renamed that test to `test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten` (`test_usage_migration_v8.py:69`). Corrected the map entry's `test_name` to `test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten`; no test was added (AC-24 does not need a new case, the renamed existing test is the right oracle) and no test file was edited. During the engine restart the map on disk had become unreadable (NUL-filled); it was rewritten from the full recovered 40-entry content with only that `test_name` corrected.
- Attempt 4 (re-verification, no code edits): on the delivered implementation `app/llm/usage.py` the F-126 oracle plus the existing M-029 suites ran clean: **83 passed / 0 failed**, exit 0 (receipt `run_call_01_6gw8YQI1zfg059ZRa0PS0129`, 7.31s). `python -m ruff check app tests`: exit 0 `All checks passed!`.
- Every Then line of AC-19..AC-24 is machine-checkable; gap: none. All 40 map entries point at test functions that exist in their files, including `test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten` at `services/agent-orchestrator/tests/test/test_usage_migration_v8.py:69`.
- Frozen/untouched: `migrations.py` (F-106), `pricing_catalog.py`, `usage_router.py`, `runtime.py`, `factory.py`, existing tests; ticket paths `test_architect.py`, `api_test.py`, `test_artifact.py` not touched.
- Oracle design: `simulate_v10`/`force_v9_surface` apply/shed the two declared DDL objects (tier DEFAULT `'unassigned'`; `idx_llm_usage_role_model_created`); oracles pin exact Decimal cost, INT64_MAX×2 Python sums + trace with no `SUM(`/`COUNT(`/`GROUP BY`, persisted row + PRAGMA, leak scan (tables/WAL/SHM/logs/HTTP/stats + `scan_db`), keyword-only `role_model_stats` signature, OpenAPI `/usage` route set.

## Criterion → oracle map
| AC | New oracle tests (`test_usage_tier_ledger.py`) | Reused coverage |
|---|---|---|
| AC-19 | `test_ac19_normalize_tier_valid_invalid_and_boundaries`, `test_ac19_call_context_and_usage_row_tier_is_trailing_optional_none`, `test_ac19_ledgered_client_writes_normalized_tier_and_preserves_role`, `test_ac19_failed_call_and_ledger_fault_keep_tier_semantics`, `test_ac19_runtime_step_without_tier_writes_one_unassigned_row` | `test_usage_ledger.py::test_ac3_each_retry_attempt_writes_its_own_row`, `test_ac3_failed_provider_call_writes_one_failed_row_and_no_extra_call` |
| AC-20 | `test_ac20_v10_surface_shape_and_ledger_writes_all_16_columns`, `test_ac20_v9_surface_writes_15_columns_loses_no_row_and_reads_unassigned`, `test_ac20_head_migration_rerun_is_noop_and_v8_prefix_intact` | `test_usage_migration_v8.py::test_ac1_v8_llm_usage_shape_constraints_and_indexes_match_supplement_e` |
| AC-21 | `test_ac21_groups_by_role_model_sorted_with_full_entry_shape`, `test_ac21_filters_match_summary_semantics_and_never_raise`, `test_ac21_python_sums_no_sql_aggregate_and_int64_safe`, `test_ac21_empty_table_and_signature_contract` | `test_usage_ledger.py::test_ac4_summary_filters_aggregates_and_nearest_rank_percentiles` |
| AC-22 | `test_ac22_cost_exact_decimal_and_json_float`, `test_ac22_unpriced_and_zero_token_boundaries`, `test_ac22_cost_is_derived_at_read_time_not_persisted` | `test_pricing_catalog.py::test_ac8_cost_for_is_exact_decimal_with_no_float_drift`, `test_usage_ledger.py::test_ac4_cost_null_when_any_token_row_unpriced_and_zero_token_rows_cost_zero` |
| AC-23 | `test_ac23_tiers_breakdown_and_exact_tier_filter`, `test_ac23_error_rate_is_failed_over_calls`, `test_ac23_invalid_tier_stored_unassigned_and_no_text_leak` | `test_usage_ledger.py::test_ac5_usage_table_and_responses_hold_no_prompt_response_or_secret` |
| AC-24 | `test_ac24_summary_unchanged_with_tier_and_existing_http_contracts_hold`, `test_ac24_caller_without_tier_zero_diff_and_retry_rows`, `test_ac24_module_exports_and_no_new_third_party_dependency` | `test_usage_ledger.py::test_ac6_default_contract_surface_unchanged_and_golden_payload_zero_diff`, `test_ac4_summary_route_contract_auth_and_bare_app_503`; `test_budget_guard.py::test_ac11_budget_route_returns_limits_spent_and_remaining`, `test_ac12_null_budget_defaults_keep_baseline_behaviour_and_add_no_schema`; `test_usage_migration_v8.py::test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten` |

## Executed checks (receipts; cwd `services/agent-orchestrator`)
| Check | Command | Outcome | Receipt |
|---|---|---|---|
| F-126 oracle + M-029 suites | `python -m pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` | exit 0: 83 passed, 0 failed (7.31s) | `run_call_01_6gw8YQI1zfg059ZRa0PS0129` (attempt 4) |
| Lint | `python -m ruff check app tests` | exit 0: `All checks passed!` | inline lint, 2026-12-23 (attempt 4) |
| AC-24 map entry vs oracle file | grep `^def test_ac1_schema_version` in `tests/test/test_usage_migration_v8.py` | one match at line 69: `test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten` | grep, 2026-12-23 |

Attempt history (for delta): attempt 1 pre-development baseline `pytest tests/test/test_usage_tier_ledger.py -q` -> 4 passed, 17 failed (expected red; receipt `run_call_00_7O8kBneSwkj5uMWwvjgS0505`), `pytest tests/test/test_usage_ledger.py tests/test/test_budget_guard.py -q` -> 57 passed (receipt `run_call_01_JXaWMXpF5puJc9P4ubS29305`). Attempt 2 after the developer delivered `app/llm/usage.py` and the AC-22 role-keying fix -> 83 passed (receipt `run_call_00_7rHkXclvcE222uJALpS20311`). Attempt 3 on the committed tree -> 83 passed (receipt `run_call_00_huWRVCFpeAYrFXCuwNiA2033`). Attempt 4 after the AC-24 map `test_name` correction -> 83 passed (receipt `run_call_01_6gw8YQI1zfg059ZRa0PS0129`), ruff clean.

## Assumptions / risks / handoff
- assumption: tier is the opaque S1 label `^[a-z0-9][a-z0-9_-]{0,31}$`; F-125's int tier 0..4 is accepted stringified — M-034/F-112 must pass `str(tier)`. Overturned by: M-028/F-125 + M-034 designer (OD-11).
- assumption: v10 DDL is exactly the two statements in `simulate_v10` (OD-8); F-106 owns `migrations.py`. Overturned by: M-002/F-106.
- risk: AC-24 pins the 8-name `WS_EVENT_NAMES` tuple and the three `USAGE_SETTING_KEYS`; another module adding one owns that update. If the developer renames a helper, update `app.llm.usage.__all__` and `test_ac24_module_exports_and_no_new_third_party_dependency` together.
- risk (environment, observed attempt 4): after the engine restart `.git/index` reported `bad signature 0x00000000` and the QA map on disk was NUL-filled; the map was restored from the recovered content. Any re-record should verify `.git` integrity before committing.
- Journal line (docs/JOURNAL.md outside grant): "F-126 wave-1 QA rework: fixed `test_ac22_unpriced_and_zero_token_boundaries` to key entries by `(role, model)` (8 entries, sorted); corrected acceptance-map AC-24 entry to the renamed `test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten`; F-126 oracle + M-029 suites 83 passed; ruff clean."
