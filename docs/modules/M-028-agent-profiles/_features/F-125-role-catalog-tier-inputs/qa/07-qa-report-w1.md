---
feature: F-125-role-catalog-tier-inputs · module: M-028 · stage: engineering-qa-engineer-wave-1 · verdict: Pass
generated-at: 2026-12-22T12:00:00Z
reads: feature-brief.md; ba/00-lean-spec.md; design/00-design-plan.md; qa/acceptance-map.json; tests/test/test_f125_role_catalog_tier.py; app/agents/complexity.py; app/storage/migrations.py
---
# QA report — M-028 / F-125 (wave 1)

**Pass.** AC-19..AC-22 oracles green on wave-1 backend `ca1f4af2d`; shipped M-028 suite green without loosened expectations; ruff + layer invariants clean; no broken case, no coverage gap. Fresh file after the archived report; `qa/acceptance-map.json` kept, unchanged (16 rows).

## Oracle fix (only `tests/test/test_f125_role_catalog_tier.py` edited; no production/other test touched)
- High-band M-017 bundle: `TaskSignals(retry_count=4)` scores 30 → `low` under frozen `complexity.py` (RETRY_POINTS=15, RETRY_CAP=30, BAND_THRESHOLDS=(15,35,60)). Replaced with `TaskSignals(retry_count=2, task_class="healing", artifact_kind="diff", ambiguity_markers=3)` = 30+14+10+12 = **66 → high** in the AC-20/AC-21 high_sig sites; band totals now `[0, 15, 40, 66]` (minimal/low/medium bundles unchanged: 0/15/40).
- AC-22 freeze pin aligned to current schema head: F-106 v10 is on disk (`SCHEMA_VERSION = 10`, `_LADDER` 1..10). Now asserts `SCHEMA_VERSION == 10` and `set(_LADDER) == set(range(1, 11))`; keeps `assert "tier" not in migration_src` (F-125 adds no DDL/migration).

## Acceptance map coverage (new 9 + reused 7)
- AC-19: `test_f125_ac19_catalog_tiers_alias_unknown_lookup_and_additive_constructor`; `test_f125_ac19_catalog_identity_single_tier_source_and_wire_untouched` — PASS (unknown/non-str → None, alias → 3, 5-arg construct valid, no second tier map).
- AC-20: `test_f125_ac20_offsets_clamp_boundaries_and_no_signal_default`; `test_f125_ac20_deterministic_roles_stay_on_catalog_tier_and_unknown_role_is_none`; `test_f125_ac20_tier_math_reuses_m017_is_deterministic_and_pure` — PASS (clamp 1/4, neutral low/medium, unknown level, no signal → catalog, deterministic fixed, unknown → None, 0 I/O).
- AC-21: `test_f125_ac21_profile_tier_write_round_trip_audit_and_legacy_compat`; `test_f125_ac21_profile_tier_validation_typed_422_zero_rows`; `test_f125_ac21_profile_tier_pins_effective_tier_and_null_falls_back` — PASS (invalid_type/out_of_range/unknown_role/unknown_field/secret_literal 422 with 0 rows/audit, legacy 9-field compat, pin precedence).
- AC-22: `test_f125_ac22_shipped_m028_contracts_prompts_bindings_readiness_and_schema_frozen` + reused `test_prompt_templates.py::test_f095_ac13_default_prompts_byte_identical_to_golden`, `test_role_catalog.py::test_f094_ac7_...`, `test_role_readiness.py::test_f094_ac9_...`, `test_model_bindings.py::test_only_the_five_closed_roles_...` & `test_get_bindings_travels_...`, `test_llm_factory.py::test_healthz_reports_degraded_...`, `test_agent_profiles.py::test_f093_ac6_...` — ALL PASS.

## Receipts (fresh)
| Check | Command (cwd) | Outcome |
|---|---|---|
| F-125 oracles | `pytest tests/test/test_f125_role_catalog_tier.py -q` (services/agent-orchestrator, test_runner) | exit 0, **9 passed in 1.39s**, `run_call_00_e6iMnItNRxnghbHHaDTX9210` |
| Existing M-028 | `pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q` (services/agent-orchestrator, test_runner) | exit 0, **39 passed in 8.71s**, `run_call_00_Rp026wuWDBQRqPMY4NIA5271` |
| Lint | `python -m ruff check app tests` (services/agent-orchestrator) | exit 0, `All checks passed!` |
| Layers | `python scripts/check_layers.py` (root) | exit 0, `OK — 207 file(s) scanned, imports clean` |

## Gaps / notes
- **Gap: none.** Every AC-19..AC-22 line has mapped oracles, all green.
- **assumption:** AC-22 schema pin tracks the workspace head (10, F-106 v10) while F-125's "no migration/DDL" is checked as `"tier" not in migration_src` + unchanged ladder; `ba/00-lean-spec.md` BR-16/Non-goals still says `SCHEMA_VERSION == 9` (stale wording, business-analyst can refresh; no F-125 behaviour impact).
