# M-029/F-126 blocker — QA wave-2 / code-reviewer dispatch refused: no clean committed validation candidate

Status: lane at `current-stage: engineering-qa-engineer-wave-2` (stage queue: `engineering-qa-engineer-wave-2`, `engineering-code-reviewer`).
Recorded Pass: business-analyst, solution-designer, qa-engineer-wave-1, backend-developer-wave-1 (re-recorded 2026-12-23T03:57:18Z), verify.
Code-reviewer report at candidate `0f6008400` was archived as stale to `.archive/2026-12-23T03-57-20Z/reviewer/08-review-report.md` when the fresh candidate was minted; `reviewer/08-review-report.md` on disk is the pre-rework copy restored by a chore commit and must be rewritten by a fresh code-reviewer run on the new candidate.

## Observed (2026-12-23, shared main worktree)

The producing stage re-record (`sdlc_stage_done engineering-backend-developer-wave-1 Pass`, the exit the refusal names) minted a validation candidate once the worktree was momentarily clean:

```
validation_candidate: { revision: 09641609a845a3bae8fc7c37ae85328ffc15c7d9, lane: M-029/F-126 }
ready_level: [engineering-qa-engineer-wave-2, engineering-code-reviewer]
```

Dispatching that ready level in one `task-batch` (join any) produced:
- item 0 (`qa-engineer` wave-2): `LLM.ToolFailure: Write-scope conflict: services/agent-orchestrator/app/agents/test_architect.py is held by live contract tct_d7497f33-2a9b-4e5e-be80-a5d38221b961 (F-120 QA wave-1 rework, session ses_32cdb941…), still held after 240s` — item never admitted; the batch sealed.
- item 1 (`code-reviewer`): launched after the 240s lease wait and was refused at admission — `LLM.ToolFailure: The claim worktree holds no clean committed validation candidate, so no validator is dispatched.` HEAD had moved on (`09641609a → b0fb7358f`) and other live lanes had uncommitted code/test files in the shared worktree by then.

Earlier in the same session a `qa-engineer` wave-2 dispatch at 03:09 was refused with the same message (no candidate had been minted at that point).

## Root cause

17 lanes are live in the single shared main worktree. Every `sdlc_stage_done` dev/QA record requires the worktree to be clean of every path outside the lane's declared delivery, and validator admission re-checks the clean committed candidate at launch. With lanes writing and committing continuously, the clean window closes between minting the candidate and the validator child launching (the 240s write-lease wait made it certain). Clearing commits (`chore(P9): commit shared-worktree …`) by other lanes made the blocking set churn: 12 paths at 03:31 → 1 at 03:53 → 2 at 03:55 → 0 at 03:57 → 1–4 again by 04:10.

Files dirty at 04:10 that are not F-126 work: `services/agent-orchestrator/tests/test/test_llm_tier_routing.py` (F-120 QA child agent-2038), `services/agent-orchestrator/app/llm/binding_resolver.py`, `services/agent-orchestrator/app/llm/recommendation.py`, `services/agent-orchestrator/app/llm/router.py`. F-120 PM (agent-1998) and F-124 PM (agent-1989) and M-032 PM (agent-1984) were messaged to commit their in-flight files.

## Next action (owner: orchestrator / engine owner)

1. Wait until no other lane has uncommitted code/test paths in the shared worktree (or serialize validator dispatch: mint candidate and launch both validators with no lease wait).
2. Record `sdlc_stage_done engineering-backend-developer-wave-1 Pass` (artifact `dev/05-dev-w1-F-126-usage-tier-cost-ledger.md`) to mint a candidate at the then-current clean HEAD.
3. Immediately dispatch ONE `task-batch` (join any) with `qa-engineer` → `qa/07-qa-report-w2.md` and `code-reviewer` → `reviewer/08-review-report.md` for candidate revision = that HEAD. F-126 source/test paths are byte-identical to `0f6008400` / QA wave-1 `de724efc3`: `services/agent-orchestrator/app/llm/usage.py`, `tests/test/test_usage_tier_ledger.py` (plus read-only `app/storage/migrations.py`, `app/models/pricing_catalog.py`, `app/api/usage_router.py`).
4. QA wave-2 expected: `python -m pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → 83 passed; `python -m pytest tests/test/test_pricing_catalog.py -q` → 7 passed; `python -m ruff check app tests` exit 0. Acceptance map 33/33.
5. Record both Pass verdicts with `sdlc_stage_done`, commit `post_release_paths`, release to `current-stage=released`.
