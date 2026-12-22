# Dev Wave 1 — M-028 / F-125 Role Catalog Tier & Complexity Inputs

## Work orders delivered
- WO-f125-backend → `partial`: `catalog.py` + `profiles.py` implemented to contract (AC-19/20/21/22); 3 QA-owned oracle tests red on a fixture defect, no product change outstanding.

## Files changed
- `services/agent-orchestrator/app/agents/catalog.py` — `RoleCatalogEntry.tier: int = 0` trailing; `CATALOG` tiers (test_architect 2, analyzer 0, optimizer 3, runner_healer 4, orchestrator 1); `tier_for_role` (alias-aware, unknown/non-str → `None`); `TIER_OFFSETS`, `MIN_LLM_TIER=1`, `MAX_TIER=4`, `adjusted_tier`, `effective_tier(role, *, signals, level, pinned_tier)` reusing `complexity.score`+`level_for_score`; 0 I/O.
- `services/agent-orchestrator/app/agents/profiles.py` — `PROFILE_FIELDS` appends `tier` (10th); `default_profile` adds `"tier": None`; `_validate_field`: non-int/bool/str/float → `invalid_type`, outside 1..4 → `out_of_range`, `None` ok; legacy 9-field maps unchanged.
- Untouched: `prompts.py`, `complexity.py`, routes, migrations, deps, QA tests.

## Tests owed
- `pytest tests/test/test_f125_role_catalog_tier.py tests/test/test_role_catalog.py tests/test/test_agent_profiles.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q` (cwd `services/agent-orchestrator`, receipt `run_call_00_ET_mTxUhTJX3NvS8MIq99Ak6425`): **44 passed, 3 failed**.
- All 3 failures are one fixture error in QA-owned `test_f125_role_catalog_tier.py` (~231, ~294, ~609): `TaskSignals(retry_count=4)` scores **30** not 60 — frozen M-017 `complexity.py` m017.2 has `RETRY_CAP=30`; `level_for_score(30)="low"` (bands 15/35/60) → `effective_tier("test_architect", signals=...)`=2, not 3. Test's own `adjusted_tier(2, level_for_score(score(signals)))` assertion passes. AC-20 forbids rewriting M-017; QA must use a bundle scoring ≥60. Informed agent-1868 + leader.
- AC-19 (2/2), AC-20 (2/3), AC-21 (2/3), AC-22 + 6 existing M-028 files: green.

## Build, lint and typecheck ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- `python scripts/check_layers.py` (root) → exit 0, `check_layers: OK — 207 file(s) scanned, imports clean`.
- Build/typecheck: N/A (Python service; no separate gate).

## Data and contract changes
- `none` persisted/DDL (`SCHEMA_VERSION == 9` untouched); additive shapes: `RoleCatalogEntry.tier` trailing default 0, `PROFILE_FIELDS` +`tier`, profile JSON `"tier": null`. Rollback: revert both files, no data migration to unwind.

## Method
Design plan entry (`design/00-design-plan.md` §seams-and-contracts): single catalog tier table, pure resolver reusing M-017 bands; rejected a second role→tier map and any prompt/complexity edit.

## Open risks
- Oracle fixture defect (owner: qa-engineer) blocks the F-125 oracle receipt; no product fix applies without violating AC-20.
- assumption: deterministic roles ignore signals/pin and return catalog tier; profile view returns `"tier": null` — per design plan and oracle expectations.
