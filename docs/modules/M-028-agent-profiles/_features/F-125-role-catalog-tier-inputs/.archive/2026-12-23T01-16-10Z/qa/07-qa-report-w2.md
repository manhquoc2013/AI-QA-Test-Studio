---
feature: F-125-role-catalog-tier-inputs · module: M-028 · stage: engineering-qa-engineer-wave-2 · verdict: Pass
generated-at: 2026-12-22T12:15:00Z
validation-revision: 3b6335226741800c8900d1fff98969765e8d6a6e
head-at-verify: d68d261e972d9f54c3e55cfba0d8ce1a58d329c1
reads: feature-brief.md; ba/00-lean-spec.md; design/00-design-plan.md; dev/05-dev-w1-f-125-role-catalog-tier-inputs.md; qa/07-qa-report-w1.md; qa/acceptance-map.json; tests/test/test_f125_role_catalog_tier.py; app/agents/catalog.py; app/agents/profiles.py
---
# QA report — M-028 / F-125 (wave 2 — verification battery)

**Pass.** Independent wave-2 battery re-run against the delivered build: F-125 oracles **9 passed** (exit 0), existing M-028 suite **39 passed** (exit 0), ruff clean (exit 0), layer invariants clean (exit 0). AC-19..AC-22 each map to a passing oracle; no broken case, no coverage gap, no regression in the reused M-028 tests. No production code, oracle test, design/ba artifact or wave-1 report was edited by this stage.

Revision check: `git diff --stat 3b6335226741800c8900d1fff98969765e8d6a6e..HEAD -- app/agents/catalog.py app/agents/profiles.py tests/test/test_f125_role_catalog_tier.py app/agents/prompts.py app/agents/complexity.py` (services/agent-orchestrator) is **empty** — the F-125 seams, the oracle test and the frozen prompt/complexity modules are byte-identical to the validation revision (HEAD `d68d261e9` is only later F-126/M-013 commits).

## Receipts (fresh, this revision)
| # | Check | Command (cwd) | Outcome |
|---|---|---|---|
| 1 | F-125 oracles | `pytest tests/test/test_f125_role_catalog_tier.py -q` (services/agent-orchestrator, `test_runner`) | exit 0, **9 passed in 1.60s**, `run_call_00_8cT1uGLf4ft5xDzsaLh72165` |
| 2 | Existing M-028 suite (7 files) | `pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q` (services/agent-orchestrator, `test_runner`) | exit 0, **39 passed in 9.10s**, `run_call_01_RRLIbnqX0E0Aak8y0q915400` |
| 3 | Lint | `python -m ruff check app tests` (services/agent-orchestrator, `lint`) | exit 0, `All checks passed!` |
| 4 | Layer invariants | `python scripts/check_layers.py` (repo root, `bash`) | exit 0, `check_layers: OK — 207 file(s) scanned, imports clean` |

## AC verification against the delivered build
- **AC-19 (Pass).** `app/agents/catalog.py:22-43` carries `tier: int = 0` as the trailing field (5-arg positional constructor unchanged), `CATALOG` tiers `test_architect=2, analyzer=0, optimizer=3, runner_healer=4, orchestrator=1`; `tier_for_role` (`catalog.py:102-107`) resolves via `normalize_role` (`browser_coder` → 3, unknown/non-str → `None`, no raise); identity fields/order/aliases and the token-gated `GET /agents/roles` 5-role order unchanged; no second role→tier table. Oracles: `test_f125_ac19_catalog_tiers_alias_unknown_lookup_and_additive_constructor`, `test_f125_ac19_catalog_identity_single_tier_source_and_wire_untouched` — PASS.
- **AC-20 (Pass).** `TIER_OFFSETS = {minimal:-1, low:0, medium:0, high:+1}`, `adjusted_tier` clamps to 1..4, `effective_tier` (`catalog.py:110-150`) returns `None` for unknown role, the catalog tier for deterministic roles ignoring signals/level/pin, catalog tier when no signal, and bands through M-017 `complexity.score`/`level_for_score` (`m017.2`) for the two LLM roles; pure (0 network/DB/subprocess/env; static no-exec check on `catalog.py`). Oracles: `test_f125_ac20_offsets_clamp_boundaries_and_no_signal_default`, `test_f125_ac20_deterministic_roles_stay_on_catalog_tier_and_unknown_role_is_none`, `test_f125_ac20_tier_math_reuses_m017_is_deterministic_and_pure` — PASS.
- **AC-21 (Pass).** `PROFILE_FIELDS` appends `tier` (10th), `default_profile` emits `tier: None`, `_validate_field` (`profiles.py:206-218`) returns `invalid_type` for bool/str/float and `out_of_range` for 0/5/−1, 422 typed with 0 settings/audit rows and no revision move; valid write = 1 `app_settings` row + 1 audit row, revision grows, `GET /agents/profiles` reads `tier`; legacy 9-field profile validates and reads with `tier: null`; explicit profile `tier` pins the effective tier (wins catalog, ignores complexity), `null` falls back to catalog + complexity; `secret_literal`/`unknown_role`/`unknown_field`/401 gate preserved. Oracles: `test_f125_ac21_profile_tier_write_round_trip_audit_and_legacy_compat`, `test_f125_ac21_profile_tier_validation_typed_422_zero_rows`, `test_f125_ac21_profile_tier_pins_effective_tier_and_null_falls_back` — PASS.
- **AC-22 (Pass).** `test_f125_ac22_shipped_m028_contracts_prompts_bindings_readiness_and_schema_frozen` (prompt golden SHA-256, `uses_llm` only `test_architect`/`optimizer`, `/agents/roles` 5 roles token-gated, readiness, `/models/bindings` 5-key shape, schema head unchanged at v10 with no `tier` DDL, deps unchanged, no exec seams) plus 7 reused existing M-028 oracles — all PASS in receipt #2. `prompts.py` and `complexity.py` untouched; `check_layers.py` exit 0.

## Acceptance-map coverage (16 rows; every AC covered)
| AC | Map rows | Result |
|---|---|---|
| AC-19 | 2 (test_f125_role_catalog_tier.py) | PASS |
| AC-20 | 3 (test_f125_role_catalog_tier.py) | PASS |
| AC-21 | 3 (test_f125_role_catalog_tier.py) | PASS |
| AC-22 | 1 F-125 + 7 reused M-028 (`test_prompt_templates`, `test_role_catalog`, `test_role_readiness`, `test_model_bindings`×2, `test_llm_factory`, `test_agent_profiles`) | PASS |

All mapped test names exist at the declared files and ran in receipts #1/#2. No production, oracle-test, design/ba or wave-1 report changes made in this stage.

## Gaps / notes
- **Gap: none.** AC-19..AC-22 each have at least one passing oracle on the validated revision.
- **assumption:** the AC-22 schema pin tracks the workspace head (`SCHEMA_VERSION == 10`, F-106 v10) while F-125's "no migration/DDL" holds as `"tier" not in migration_src` + unchanged 1..10 ladder; `ba/00-lean-spec.md` BR-16/Non-goals still words the head as 9 (stale wording, business-analyst can refresh; no behaviour impact).
- **note (tooling):** `test_runner` rejects `python -m pytest` wrappers; invoke the direct runner (`pytest <files>`) from `services/agent-orchestrator`.
