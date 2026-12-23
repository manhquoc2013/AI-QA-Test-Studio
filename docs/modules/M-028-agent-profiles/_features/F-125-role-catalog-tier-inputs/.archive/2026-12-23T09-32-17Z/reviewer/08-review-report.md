---
feature-id: F-125
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- QA w2 `pytest tests/test/test_f125_role_catalog_tier.py -q` (services/agent-orchestrator) → exit 0, 9 passed, rev 0d3ca18b1; F-125 paths are byte-identical at validation rev de724efc and HEAD 88118cadd (`git diff de724efc..HEAD -- app/agents tests/test/test_f125_role_catalog_tier.py` empty).
- QA w2 existing M-028 suite (7 files) → exit 0, 39 passed, rev 0d3ca18b1; source unchanged from validation rev as above.
- Reviewer run `python -m ruff check app tests` (services/agent-orchestrator, HEAD 88118cadd) → exit 0, All checks passed!
- Reviewer run `python scripts/check_layers.py` → exit 0, `check_layers: OK - 207 file(s) scanned, imports clean`.

## Scope inspected
`services/agent-orchestrator/app/agents/catalog.py`, `app/agents/profiles.py`, `tests/test/test_f125_role_catalog_tier.py` (F-125 commits ca1f4af2d + e7cf070e9 vs baseline 27a252709), full read of both production files and oracle; callers `api/agents_router.py`, `api/settings_router.py`, `api/reasoning_router.py`, `app/agents/runtime.py`, `apps/desktop-ui` (no F-125 UI consumer); `migrations.py` and `complexity.py` untouched by F-125.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1 suggestion | low × certain | docs/modules/M-028-agent-profiles/ba/00-lean-spec.md:35 | Module BR-2 still describes the profile domain without the additive 10th field `tier` | `profiles.py:41` `PROFILE_FIELDS` ends with `"tier"`; BR-2 lists only F-093 fields | refresh BR-2 / F-093 AC-2 wording for the additive `tier` field | engineering-business-analyst (M-028) |
| S2 suggestion | low × likely | services/agent-orchestrator/tests/test/test_f125_role_catalog_tier.py:681-682 | AC-22 pins literal `SCHEMA_VERSION == 10` / ladder 1..10, so every future migration must bump this oracle (already bumped 9→10 by F-106) | oracle lines 681-682; QA w2 note | keep `"tier" not in migrations` as the real guard; optionally compare to a pre-F-125 ladder baseline | engineering-qa-engineer |
| S3 suggestion | low × certain | docs/JOURNAL.md | F-125 ships catalog tier metadata + resolver + profile tier field without a journal entry | `grep F-125 docs/JOURNAL.md` hits only registry line 4 and infra line 217 | add: `2026-12-23 feat(M-028/F-125) Role catalog tier + profile tier input: RoleCatalogEntry.tier (trailing default 0), catalog.tier_for_role, TIER_OFFSETS/adjusted_tier/effective_tier in app/agents/catalog.py, agents.profiles gains validated tier (10th field); no migration/DDL, /agents/roles wire unchanged (OD-1).` | feature author |

## Verdict
**Pass.** Tier math matches BA spec and design: `tier_for_role` alias-aware/unknown→None with no second map, `TIER_OFFSETS={minimal:-1,low:0,medium:0,high:1}`, clamp 1..4, explicit valid level > signals > base, pinned tier honoured only for LLM roles. Profiles `tier` is additive (after `budget_tokens`, before unknown-field refusal), accepts 1..4 or null, rejects bool/float/out-of-range with typed refusal and no raw echo; legacy 9-field rows merge cleanly, 5-arg `RoleCatalogEntry` stays valid, `/agents/roles` wire shape unchanged (explicit rows, OD-1), no migration/DDL change. Note: `_state.md` carries a mechanical `Changes-requested` stamp for QA w2 while `qa/07-qa-report-w2.md` reads Pass with no findings — orchestration bookkeeping, no code defect.

## Untested edges
- Rolling stored profiles that contain `tier` back to pre-F-125 code raises typed `unknown_field`; documented design risk, no rollback path by design.
- Full gate `scripts/test-all.ps1` not run by this seat; QA w2 receipts cover the 7 M-028 files and F-125 oracles, remainder belongs to the release gate on this revision.
