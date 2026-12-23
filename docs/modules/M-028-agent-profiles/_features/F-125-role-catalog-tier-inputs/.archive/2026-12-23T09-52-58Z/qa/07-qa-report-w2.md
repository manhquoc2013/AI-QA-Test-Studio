---
feature: F-125-role-catalog-tier-inputs · module: M-028 · stage: engineering-qa-engineer-wave-2 · verdict: Pass
generated-at: 2026-12-23T09:58:00Z
validation-revision: 4b4babbe60ffbccc38da9fcbb84046c55c568682
candidate-revision: d47d19068bb4c47e425ab6fa96235a5e2420cb61
head-at-verify: 4b4babbe60ffbccc38da9fcbb84046c55c568682
reads: feature-brief.md; ba/00-lean-spec.md; design/00-design-plan.md; dev/05-dev-w1-f-125-role-catalog-tier-inputs.md; qa/07-qa-report-w1.md; qa/acceptance-map.json; tests/test/test_f125_role_catalog_tier.py; app/agents/catalog.py; app/agents/profiles.py; reviewer/08-review-report.md
---
# QA report — M-028 / F-125 (wave 2 — verification battery)

**Pass.** Fresh wave-2 battery re-run on validation revision `4b4babbe6` (HEAD; F-125 surfaces byte-identical to dispatch candidate `d47d19068`): F-125 oracles **9 passed** (exit 0), existing M-028 suite **39 passed** (exit 0), ruff clean (exit 0), layer invariants clean (exit 0). AC-19..AC-22 each map to a passing oracle; no broken case, no coverage gap, no regression in the reused M-028 tests. No production code, oracle test, design/ba artifact or wave-1 report was edited by this stage.

Revision check: `HEAD == 4b4babbe60ffbccc38da9fcbb84046c55c568682`. `git diff --name-only d47d19068bb4c47e425ab6fa96235a5e2420cb61 4b4babbe60ffbccc38da9fcbb84046c55c568682 -- services/` is empty (the only changes between candidate and HEAD are `docs/**`, including `_state.md`); `git status --porcelain -- services/agent-orchestrator` is empty, so the battery ran on committed bytes. The F-125 delivery commits are `ca1f4af2d` (`app/agents/catalog.py`, `app/agents/profiles.py`) and `e7cf070e9` (`tests/test/test_f125_role_catalog_tier.py`).

## Receipts (fresh, this revision)
| # | Check | Command (cwd) | Outcome |
|---|---|---|---|
| 1 | F-125 oracles | `pytest tests/test/test_f125_role_catalog_tier.py -q` (services/agent-orchestrator, `test_runner`) | exit 0, **9 passed, 9 total in 4.71s**, `run_call_00_nkMQ7O9tLVX57w6YKj5t3278` |
| 2 | Existing M-028 suite (7 files) | `pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q` (services/agent-orchestrator, `test_runner`) | exit 0, **39 passed, 39 total in 10.17s**, `run_call_01_GYlKZKdkV23eueQC2Kcd2653` |
| 3 | Lint | `python -m ruff check app tests` (services/agent-orchestrator, `lint`) | exit 0, `All checks passed!` |
| 4 | Layer invariants | `python scripts/check_layers.py` (repo root, `bash`) | exit 0, `check_layers: OK — 235 file(s) scanned, imports clean` |

## AC verification against the delivered build
- **AC-19 (Pass).** `app/agents/catalog.py:22-43` carries `tier: int = 0` as the trailing field (5-arg positional constructor still valid), `CATALOG` tiers `test_architect=2, analyzer=0, optimizer=3, runner_healer=4, orchestrator=1`; `tier_for_role` (`catalog.py:102-107`) resolves through `normalize_role` (`browser_coder` → 3, unknown/non-str → `None`, no raise); role order, `uses_llm`, `mcp_policy_role`, prompt refs, `ROLE_ALIASES`, 5 `models.bindings` keys and token-gated `GET /agents/roles` 5-role order unchanged; no second role→tier table. Oracles: `test_f125_ac19_catalog_tiers_alias_unknown_lookup_and_additive_constructor`, `test_f125_ac19_catalog_identity_single_tier_source_and_wire_untouched` — PASS (receipt #1).
- **AC-20 (Pass).** `TIER_OFFSETS = {minimal:-1, low:0, medium:0, high:+1}` (`catalog.py:96`), `adjusted_tier` clamps to 1..4 (`catalog.py:110-115`), `effective_tier` (`catalog.py:118-150`) returns `None` for unknown role, the catalog tier for deterministic roles (ignoring signals/level/pin), the catalog tier when no signal, and bands through M-017 `complexity.score`/`level_for_score` (`POLICY_VERSION m017.2`, bands `[0,15,40,66]` → minimal/low/medium/high) for the two LLM roles; pure — 0 network/DB/subprocess/env, static no-exec check on `catalog.py`. Oracles: `test_f125_ac20_offsets_clamp_boundaries_and_no_signal_default`, `test_f125_ac20_deterministic_roles_stay_on_catalog_tier_and_unknown_role_is_none`, `test_f125_ac20_tier_math_reuses_m017_is_deterministic_and_pure` — PASS (receipt #1).
- **AC-21 (Pass).** `PROFILE_FIELDS` appends `tier` as the 10th field, `default_profile` emits `tier: None` (`profiles.py:41-52,82`); `_validate_field` (`profiles.py:206-218`) accepts `None` and int 1..4 (not bool), refuses bool/str/float as `invalid_type` and 0/5/-1 as `out_of_range`, typed 422 with 0 `app_settings`/audit rows and no revision move; valid write = 1 `app_settings` row + 1 audit row, revision grows, `GET /agents/profiles` reads `tier`; legacy 9-field profile validates and reads with `tier: null`; explicit profile `tier` pins the effective tier (wins catalog, ignores complexity), `null` falls back to catalog + complexity; `secret_literal`/`unknown_role`/`unknown_field`/401 gate preserved. Oracles: `test_f125_ac21_profile_tier_write_round_trip_audit_and_legacy_compat`, `test_f125_ac21_profile_tier_validation_typed_422_zero_rows`, `test_f125_ac21_profile_tier_pins_effective_tier_and_null_falls_back` — PASS (receipt #1).
- **AC-22 (Pass).** `test_f125_ac22_shipped_m028_contracts_prompts_bindings_readiness_and_schema_frozen` (prompt golden SHA-256, `uses_llm` only `test_architect`/`optimizer`, `/agents/roles` 5 roles token-gated, readiness, `/models/bindings` 5-key shape, schema head unchanged at v10 with `"tier" not in migrations.py`, deps unchanged, no exec seams) plus 7 reused existing M-028 oracles — all PASS (receipts #1/#2). `prompts.py` and `complexity.py` untouched in the delivery; `check_layers.py` exit 0 (receipt #4).

## Acceptance-map coverage (16 rows; every AC covered)
| AC | Map rows | Result |
|---|---|---|
| AC-19 | 2 (`test_f125_role_catalog_tier.py`) | PASS |
| AC-20 | 3 (`test_f125_role_catalog_tier.py`) | PASS |
| AC-21 | 3 (`test_f125_role_catalog_tier.py`) | PASS |
| AC-22 | 1 F-125 + 7 reused M-028 (`test_prompt_templates`, `test_role_catalog`, `test_role_readiness`, `test_model_bindings`×2, `test_llm_factory`, `test_agent_profiles`) | PASS |

All 16 mapped test names confirmed present at their declared files (grep on `def test_<name>`) and executed in receipts #1/#2. No production, oracle-test, design/ba or wave-1 report changes made in this stage. The 7 reused files are the M-028 suite; the dispatch pointer's parenthetical listing other file names (`test_context_compression.py`, …) does not match `qa/acceptance-map.json` and was treated as a mis-template.

## Gaps / notes
- **Gap: none.** AC-19..AC-22 each have a passing oracle on the validated revision.
- **assumption:** the AC-22 schema pin tracks the workspace head (`SCHEMA_VERSION == 10`, F-106 v10) while F-125's "no migration/DDL" holds as `"tier" not in migration_src` + unchanged 1..10 ladder; `ba/00-lean-spec.md` BR-16/Non-goals still words the head as 9 (stale wording, business-analyst owner; no behaviour impact).
- **note (reviewer S2):** the literal `SCHEMA_VERSION == 10` pin in `test_f125_role_catalog_tier.py:681-682` is a QA-owned suggestion; left unchanged here (not a blocker, oracle test untouched per stage scope).
- **note (tooling):** `test_runner` rejects `python -m pytest` wrappers; invoke the direct runner (`pytest <files>`) from `services/agent-orchestrator`. Prior wave-2 report archived at `.archive/2026-12-23T09-32-17Z/qa/07-qa-report-w2.md`; this file is fresh for `4b4babbe6`.
