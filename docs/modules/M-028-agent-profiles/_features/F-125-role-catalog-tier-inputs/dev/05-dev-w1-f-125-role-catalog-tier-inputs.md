# Dev Wave 1 — M-028 / F-125 Role Catalog Tier & Complexity Inputs

## Work orders delivered
- WO-f125-backend → `implemented`: `catalog.py` + `profiles.py` meet AC-19/AC-20/AC-21/AC-22; F-125 oracles + existing M-028 tests all green after QA fixed the oracle fixture.

## Files changed
- `services/agent-orchestrator/app/agents/catalog.py` — `RoleCatalogEntry.tier: int = 0` trailing; `CATALOG` tiers (test_architect 2, analyzer 0, optimizer 3, runner_healer 4, orchestrator 1); `tier_for_role` (alias-aware, unknown/non-str → `None`); `TIER_OFFSETS`, `MIN_LLM_TIER=1`, `MAX_TIER=4`, `adjusted_tier`, `effective_tier(role, *, signals, level, pinned_tier)` reusing `complexity.score`+`level_for_score`; 0 I/O.
- `services/agent-orchestrator/app/agents/profiles.py` — `PROFILE_FIELDS` appends `tier` (10th); `default_profile` adds `"tier": None`; `_validate_field`: non-int/bool/str/float → `invalid_type`, outside 1..4 → `out_of_range`, `None` ok; legacy 9-field maps unchanged.
- Untouched: `prompts.py`, `complexity.py`, routes, migrations, deps, QA tests.

## Tests owed
- `pytest tests/test/test_f125_role_catalog_tier.py tests/test/test_role_catalog.py tests/test/test_agent_profiles.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q` (cwd `services/agent-orchestrator`, `test_runner` receipt `run_call_01_f230ZBIM8bNzxUcgDcSL4812`): **47 passed, exit 0**.
- Attempt 1 reds (3 tests) were the QA-owned fixture assuming `TaskSignals(retry_count=4)` → M-017 `high` while frozen `RETRY_CAP=30` yields score 30 → `low`; qa-engineer replaced the bundle (+ AC-22 schema pin to head 10); no product code change was needed.
- AC-19..AC-22 green: 9 F-125 oracles + 7 reused existing M-028 tests.

## Build, lint and typecheck ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`, head 3855b480b) → exit 0, `All checks passed!`.
- `python scripts/check_layers.py` (root) → exit 0, `check_layers: OK — 207 file(s) scanned, imports clean`.
- Build/typecheck: N/A (Python service; no separate gate).

## Data and contract changes
- `none` persisted/DDL (`tier` not in migrations); additive shapes: `RoleCatalogEntry.tier` trailing default 0, `PROFILE_FIELDS` +`tier`, profile JSON `"tier": null`. Rollback: revert both files, no data migration to unwind.

## Method
Design plan entry (`design/00-design-plan.md` §seams-and-contracts): single catalog tier table, pure resolver reusing M-017 bands; rejected a second role→tier map and any prompt/complexity edit.

## Open risks
- assumption: deterministic roles ignore signals/level/pin and return tier 0; profile view emits `"tier": null` — per design plan and oracle expectations.
- note: `ba/00-lean-spec.md` BR-16 still words the schema head as 9 while workspace head is 10 (F-106); no F-125 behaviour impact (owner: business-analyst if refreshed).
