# Dev Wave 1 — M-028 / F-125 Role Catalog Tier & Complexity Inputs

## Work orders delivered
- WO-f125-backend → `implemented`: `catalog.py` + `profiles.py` meet AC-19/AC-20/AC-21/AC-22; reviewer round added the JOURNAL entry (S3), no source change.

## Files changed
- `services/agent-orchestrator/app/agents/catalog.py` — `RoleCatalogEntry.tier: int = 0` trailing; `CATALOG` tiers (test_architect 2, analyzer 0, optimizer 3, runner_healer 4, orchestrator 1); `tier_for_role` (alias-aware, unknown/non-str → `None`); `TIER_OFFSETS`, `MIN_LLM_TIER=1`, `MAX_TIER=4`, `adjusted_tier`, `effective_tier(role, *, signals, level, pinned_tier)` reusing `complexity.score`+`level_for_score`; 0 I/O.
- `services/agent-orchestrator/app/agents/profiles.py` — `PROFILE_FIELDS` appends `tier` (10th); `default_profile` adds `"tier": None`; `_validate_field`: non-int/bool/str/float → `invalid_type`, outside 1..4 → `out_of_range`, `None` ok; legacy 9-field maps unchanged.
- `docs/JOURNAL.md` — added the reviewer-supplied F-125 shipped-behaviour entry at line 2 (S3); appended only, no other entry touched.
- Untouched: `prompts.py`, `complexity.py`, routes, migrations, deps, QA tests.

## Tests owed
- `pytest tests/test/test_f125_role_catalog_tier.py tests/test/test_role_catalog.py tests/test/test_agent_profiles.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py tests/test/test_agent_profiles_api.py -q` (cwd `services/agent-orchestrator`, HEAD `88118cadd`, receipt `run_call_00_UXvedafWnK3ZihhZo1WK6663`): **48 passed, exit 0** (9 F-125 oracles + 39 existing M-028).

## Build, lint and typecheck ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`, HEAD `88118cadd`) → exit 0, `All checks passed!`.
- `python scripts/check_layers.py` (root) → exit 0, `check_layers: OK — 207 file(s) scanned, imports clean`.
- Build/typecheck: N/A (Python service; no separate gate).

## Data and contract changes
- `none` persisted/DDL (`tier` not in migrations); additive shapes: `RoleCatalogEntry.tier` trailing default 0, `PROFILE_FIELDS` +`tier`, profile JSON `"tier": null`. Rollback: revert both files, no data migration to unwind.

## Method
Design plan entry (`design/00-design-plan.md` §seams-and-contracts): single catalog tier table, pure resolver reusing M-017 bands; rejected a second role→tier map and any prompt/complexity edit.

## Review response (rounds 1–2)
- QA w2 report (`qa/07-qa-report-w2.md`) reads Pass, "Gap: none"; its Changes-requested stamp had an empty rework receipt (mechanical).
- Code reviewer (`reviewer/08-review-report.md`) verdict **Pass**; only suggestions: **S3** fixed here (JOURNAL entry). **S1** (`docs/modules/M-028-agent-profiles/ba/00-lean-spec.md:35` BR-2 wording) is owned by engineering-business-analyst; **S2** (oracle literal `SCHEMA_VERSION == 10` pin) by engineering-qa-engineer — both outside this stage's write scope, left to their owners.

## Open risks
- assumption: deterministic roles ignore signals/level/pin and return catalog tier; profile view emits `"tier": null` — per design plan and oracle expectations.
- note: stale `ba/00-lean-spec.md` BR-16/BR-2 schema/field wording (owner: business-analyst); no F-125 behaviour impact.
