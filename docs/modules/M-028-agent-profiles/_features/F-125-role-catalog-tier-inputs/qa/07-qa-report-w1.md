---
module: M-028
feature: F-125-role-catalog-tier-inputs
feature-name: Role Catalog Tier & Complexity Inputs
stage: engineering-qa-engineer-wave-1
verdict: Pass
date: 2026-12-22
---

# QA Wave 1 Report — M-028 / F-125 Role Catalog Tier & Complexity Inputs

## Verdict
**Pass.** AC-19..AC-22 are mapped to executable oracles and re-confirmed against the updated `ba/00-lean-spec.md` (rework 2, seam names only). Test-first outcome before the backend wave: **8 red** on the unimplemented F-125 seams (`catalog.tier_for_role`/`adjusted_tier`/`effective_tier`/`TIER_OFFSETS`, profile field `tier`), **1 green** (AC-22 regression of the shipped frozen contract). No broken cases, no coverage gap; ruff and layer invariants green.

## Artifacts
- `services/agent-orchestrator/tests/test/test_f125_role_catalog_tier.py` — 8 new oracles.
- `docs/modules/M-028-agent-profiles/_features/F-125-role-catalog-tier-inputs/qa/acceptance-map.json` — AC-19..AC-22 map.
- `docs/modules/M-028-agent-profiles/_features/F-125-role-catalog-tier-inputs/qa/07-qa-report-w1.md` — this report.

## Seam-name alignment (re-confirmed against updated lean spec)
Oracle file, design plan and acceptance map agree with `ba/00-lean-spec.md` as written: `catalog.tier_for_role`, `catalog.TIER_OFFSETS` (`minimal=-1, low=0, medium=0, high=+1`), `catalog.adjusted_tier`, `catalog.effective_tier`, `RoleCatalogEntry.tier` trailing default `0`, profile 10th field `tier` (int 1..4 | null), `SCHEMA_VERSION == 9`. AC-19..AC-22 text unchanged; no artifact edit was needed beyond refreshing the receipts below.

## Acceptance map
- **AC-19** (`test_f125_ac19_catalog_tiers_alias_unknown_lookup_and_additive_constructor`, `test_f125_ac19_catalog_identity_single_tier_source_and_wire_untouched`): tiers analyzer 0 / orchestrator 1 / test_architect 2 / optimizer 3 / runner_healer 4 on entry + lookup; alias `browser_coder`→3; `ghost`/non-str→`None` no raise; positional 5-arg constructor valid, trailing `tier` default 0; role order/uses_llm/mcp_policy_role/prompt refs/`ROLE_ALIASES`/5 `models.bindings` keys unchanged; no second role→tier dict; `/agents/roles` token gate + 5-role order.
- **AC-20** (`test_f125_ac20_offsets_clamp_boundaries_and_no_signal_default`, `test_f125_ac20_deterministic_roles_stay_on_catalog_tier_and_unknown_role_is_none`, `test_f125_ac20_tier_math_reuses_m017_is_deterministic_and_pure`): `TIER_OFFSETS == {minimal:-1, low:0, medium:0, high:+1}`; clamp boundaries 1/4 (never 0); no signal→catalog tier; explicit `level`; M-017 `TaskSignals` bands 0/15/40/60→minimal/low/medium/high via `complexity.score`+`level_for_score` (m017.2); deterministic roles ignore signals/level/pinned; unknown→`None`; pure/deterministic (network/socket/sqlite/subprocess monkeys raise; catalog.py static leaf scan).
- **AC-21** (`test_f125_ac21_profile_tier_write_round_trip_audit_and_legacy_compat`, `test_f125_ac21_profile_tier_validation_typed_422_zero_rows`, `test_f125_ac21_profile_tier_pins_effective_tier_and_null_falls_back`): `tier` is the 10th `PROFILE_FIELDS` entry, `default_profile` adds `None`; valid write = +1 `app_settings` +1 audit row, revision moves; update reuses row +1 audit; boundaries 1/4 and `null` accepted; legacy 9-field map validates/stores unchanged and reads `tier: null`; bool/str/float→`invalid_type`, ∉1..4→`out_of_range`, analyzer/ghost/browser_coder→`unknown_role`, extra field→`unknown_field`, secret→`secret_literal` — all 422 typed, zero rows/audit, revision and effective value untouched; generic `/settings/agents.profiles` shares validator; 401 token gate writes nothing; profile pin wins over catalog+complexity, invalid pin ignored.
- **AC-22** (`test_f125_ac22_shipped_m028_contracts_prompts_bindings_readiness_and_schema_frozen` + reused `test_f095_ac13_default_prompts_byte_identical_to_golden`, `test_f094_ac7_roles_route_catalog_shape_token_gate_and_bindings_preserved`, `test_f094_ac9_readiness_requires_only_the_two_llm_roles`, `test_only_the_five_closed_roles_are_accepted_with_bounded_max_tokens`, `test_get_bindings_travels_with_the_service_role_vocabulary`, `test_healthz_reports_degraded_with_the_five_missing_roles_then_ready`, `test_f093_ac6_security_dependencies_schema_and_frozen_contracts`): 5 roles / 2 LLM roles; prompt bytes+SHA-256 `8001bc15…9597` (test_architect), `22d5025c…98b7` (optimizer); `SCHEMA_VERSION == 9`/ladder 1..9/no `tier` in migrations; deps exactly pydantic/fastapi/uvicorn; AST scan no `eval/exec/compile/__import__` in catalog/profiles/prompts; `/agents/roles` 401/200 order; readiness unconfigured→ready with 2 LLM roles; `/models/bindings` 5 keys and binding shape, deterministic `null`, `missing_roles` deterministic; frozen WS events and `DEFAULT_SETTING_KEYS == ()`.

## Receipts (pre-dev, current revision — re-confirmed)
- New oracles: `pytest tests/test/test_f125_role_catalog_tier.py -q` (`services/agent-orchestrator`) via `test_runner`, receipt `run_call_00_tdJ1fOXlhc3Is3CbMYTk5746`, **exit 1 expected**: `8 failed, 1 passed in 1.51s` — 7 red on missing tier math surface (`tier_for_role`/`adjusted_tier`/`effective_tier`/`TIER_OFFSETS`), 1 red on `PROFILE_FIELDS` lacking trailing `tier`, 1 red on baseline tier write `{"code":"unknown_field","field":"value.test_architect.tier"}`; AC-22 test passed. All reds classified product/pre-dev (not oracle, environment or flake).
- Existing M-028 suite (AC-22 reuse): `pytest` on the 6 brief-named files + `test_agent_profiles_api.py` via `test_runner`, receipt `run_call_01_qG0XQwee9pINC6AH3JO51719`, **exit 0**: `39 passed in 9.22s`.
- Lint: `python -m ruff check app tests` (`services/agent-orchestrator`) → **exit 0**, `All checks passed!`.
- Layers: `python scripts/check_layers.py` (root) → **exit 0**, `check_layers: OK — 207 file(s) scanned, imports clean`.

## Boundary / notes
- Frozen files untouched: `catalog.py`, `profiles.py`, `prompts.py`, `complexity.py`, migrations/settings, shipped prompts, existing M-028 tests; no migration/DDL/dependency change.
- Ticket write scope named `app/agents/test_architect.py`, `app/generator/api_test.py`, `app/schemas/test_artifact.py`; none is an F-125 source path (`ba/00-lean-spec.md` scopes `catalog.py`, `profiles.py`, `prompts.py`, `complexity.py`), so all three were left untouched.
- Module-level `docs/modules/M-028-agent-profiles/qa/acceptance-map.json` was not edited (feature-scoped boundary); the feature map above is authoritative for F-125 and can be rolled up by the orchestrator.
- assumption: AC-22's new regression test is green pre-dev by design; it guards shipped M-028 behaviour against drift in the backend wave.
- note: oracles follow `design/00-design-plan.md` / `ba/00-lean-spec.md` incl. OD-2/OD-3/OD-4 (offset table, `tier` field+null, pin precedence). No human-only checkpoint; all four ACs are machine-checkable. Gap: none.
