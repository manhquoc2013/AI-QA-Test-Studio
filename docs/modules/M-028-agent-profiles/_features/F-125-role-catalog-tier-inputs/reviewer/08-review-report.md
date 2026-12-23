---
feature-id: F-125
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- QA w2 archived receipt (rev 0d3ca18b1): `pytest tests/test/test_f125_role_catalog_tier.py -q` (services/agent-orchestrator) → exit 0, 9 passed, `run_call_00_tMOeJb6MJ5qR1FYlZTpH3911`; existing M-028 suite (7 files) → exit 0, 39 passed, `run_call_01_CplIc62s7u74P25UdjfI7953`. F-125 source, oracle and the 7 reused M-028 test files are byte-identical across 0d3ca18b1, 6e805bfb9, be6304418 and d47d19068 (`git diff --stat` empty).
- Fresh QA w2 receipt on d47d19068 is pending (qa-wave-2 running in parallel) — due at release.
- Reviewer, cwd services/agent-orchestrator, validation revision d47d19068: `python -m ruff check app tests` → exit 0, All checks passed!
- Reviewer, repo root, validation revision d47d19068: `python scripts/check_layers.py` → exit 0, `check_layers: OK — 235 file(s) scanned, imports clean`.
- Candidate `d47d19068` touches only M-032 docs and `docs/intel/_run-claim.json` (shared ledger heartbeat, outside F-125). Prior Changes-requested stamp was the mechanical seat-mutation charge on that ledger, not an F-125 defect; no F-125 surface changed. F-125 diff = `ca1f4af2d` (catalog.py, profiles.py) + `e7cf070e9` (test_f125_role_catalog_tier.py) + `docs/JOURNAL.md:7` (S3 closed).
## Scope inspected
`services/agent-orchestrator/app/agents/catalog.py`, `app/agents/profiles.py`, `tests/test/test_f125_role_catalog_tier.py` (full diff + file read vs baseline `27a252709`); callers `app/llm/router.py:161`, `app/llm/recommendation.py:174,492`, `app/api/agents_router.py:67-171`; untouched anchors `app/agents/complexity.py`, `app/agents/prompts.py`, `app/storage/migrations.py`, `app/models/bindings.py`; `qa/acceptance-map.json` (16 rows, all 16 test names present at declared files).
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1 suggestion | low × certain | docs/modules/M-028-agent-profiles/ba/00-lean-spec.md:35 | Module BR-2 still describes the closed profile domain without the additive 10th field `tier`; feature BR-16 still words schema head as 9 | `profiles.py:41-52` `PROFILE_FIELDS` ends with `"tier"`; lean-spec BR-2 omits it; feature `ba/00-lean-spec.md:38` says 9 | refresh BA wording for additive `tier` and current schema head | engineering-business-analyst (M-028) |
| S2 suggestion | low × likely | services/agent-orchestrator/tests/test/test_f125_role_catalog_tier.py:681-682 | AC-22 pins literal `SCHEMA_VERSION == 10` / ladder 1..10; every future migration must bump this oracle again | oracle lines 681-682 (already bumped 9→10 by F-106); real F-125 guard is `"tier" not in migrations` | compare ladder against a pre-F-125 baseline instead of the literal head | engineering-qa-engineer |
## Verdict
**Pass** on candidate revision d47d19068bb4c47e425ab6fa96235a5e2420cb61 (validation revision d47d19068bb4c47e425ab6fa96235a5e2420cb61; F-125 surfaces byte-identical to 0d3ca18b1, 6e805bfb9, be6304418). Tier values, alias and unknown lookups match AC-19/design; `TIER_OFFSETS`, `adjusted_tier` 1..4 clamp, level > signals > catalog precedence, deterministic roles, pin-only-for-LLM-roles and purity match AC-20/AC-21; `profiles.tier` is additive after `budget_tokens`, accepts int 1..4/null, refuses bool/str/float/out-of-range via typed 422 with 0 rows; legacy 9-field rows and 5-arg `RoleCatalogEntry` remain valid; `/agents/roles` wire shape unchanged (OD-1); new helpers called from `app/llm/router.py:161` and `recommendation.py:174`. No blocker.
## Untested edges
- Profiles holding `tier` read by pre-F-125 code raise typed `unknown_field` (documented rollback risk; strip `tier` before rollback).
- Full gate `scripts/test-all.ps1` not run by this seat; fresh QA w2 on d47d19068 is due at release.
