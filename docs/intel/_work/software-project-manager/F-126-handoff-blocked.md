# M-029/F-126 — handoff / blocker record (2026-12-23)

## Machine state
- `current-stage: engineering-qa-engineer-wave-1`, stages-queue = [qa-wave-1, backend-developer-wave-1, qa-wave-2, code-reviewer]; NOT released.
- BA Pass (rework round 1, commit `eddb25885`), solution-designer Pass, backend-developer-wave-1 implementation committed (`d2e8c45dc`: `app/llm/usage.py`), QA wave-1 oracle + docs committed (`5e8e832d8`), oracle keying fix + amended wave-1 report committed (`d68d261e9`), JOURNAL entry `f476cd5a0`.
- QA wave-1 recorded `Changes-requested` round 3 by the engine's seat-mutation guard (harness-side, not product): the git index became unreadable after an engine restart.

## Blocker: corrupt git index
`git status` in `D:\Works\Tools\AI-QA-Test-Studio` fails:

```
error: bad signature 0x00000000
fatal: index file corrupt
```

Cause: engine restart during a model call (2026-12-23) corrupted `.git/index` (also observed NUL-filled `qa/acceptance-map.json` on disk, since rewritten by the QA seat).
The software-project-manager seat's shell grant has no command to remove/rebuild `.git/index` (`rm`, `git reset`, `git read-tree` are not permitted), so no commit or validator can proceed from this session.

Repair (human / shell with full git): delete `.git/index` and rebuild from HEAD:
`del .git\index` then `git reset --mixed HEAD` (or `git read-tree HEAD && git update-index --refresh`), verify `git status --short` works and no tracked content was lost.

## Work completed but uncommitted after the index corruption
- `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/qa/07-qa-report-w1.md` (attempt-3 receipt `run_call_01_6gw8YQI1zfg059ZRa0PS0129`, 83 passed, ruff exit 0)
- `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/qa/acceptance-map.json` (AC-24 entry fixed to `test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten`)
- `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/_state.md` (engine state)
Inspect the diff after index repair; adopt via commit by pathspec (lane's own files only).

## Verified facts
- Exact suite `python -m pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` (cwd `services/agent-orchestrator`): 83 passed, 0 failed (receipt has not been re-run by the PM seat).
- `python -m ruff check app tests`: exit 0.
- `python scripts/check_layers.py`: OK (207 files), from the developer wave.

## Next actions (engine rework ladder `replan_once`, round 3)
1. Repair `.git/index` (above); confirm `git status --short` works; commit the uncommitted QA map + report + `_state.md` by pathspec.
2. Dispatch `solution-designer` for M-029/F-126 to revise the plan for the rework-ladder blockers (none technical: gate finding was resolved; the only blocker is the corrupt-index seat-mutation record), then `business-analyst` against the revised plan.
3. Resume QA wave-1 session `ses_f2aa018db7425cdb55f3b1cb4ac3ca06202f19b418fc76ebf8087a764d48b1b0` with the revised plan and re-run `task-join`; the engine records the verdicts on that join.
4. Then backend-developer-wave-1 re-pass (code already committed in `d2e8c45dc`), QA wave-2 + code-reviewer together (requires clean shared worktree; F-117's `app/agents/orchestrator.py` + `tests/test/test_orchestrator_planning.py` were still dirty), then release to `current-stage=released`.
