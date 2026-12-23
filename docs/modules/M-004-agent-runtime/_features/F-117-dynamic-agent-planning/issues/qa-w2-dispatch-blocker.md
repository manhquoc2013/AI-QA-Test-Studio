# F-117 QA wave-2 dispatch blocker — no clean committed validation candidate

- feature: M-004/F-117-dynamic-agent-planning
- current-stage: engineering-qa-engineer-wave-2 (stages-queue = [engineering-qa-engineer-wave-2])
- contract: tct_70630d11-e331-447f-8787-d2f669061f45 (r8..r12, all failed on dispatch)
- observed: 2026-12-23 (05:20Z)

## Refusal (verbatim)

> The claim worktree holds no clean committed validation candidate, so no validator is dispatched. The engine commits the lane's declared delivery when its producing stage records Pass; that record's validation_candidate names the changed paths outside the delivery and the seat that owns them. software-project-manager routes them to that seat, which declares them as this lane's source or reverts them, then records that stage Pass again.

## What is already done

- engineering-code-reviewer Pass recorded (2026-12-23T01:29:49Z, candidate 0d3ca18b13035311438067a0308494c47bae3f61); `reviewer/08-review-report.md` is on main.
- F-117 delivery is clean and committed: `services/agent-orchestrator/app/agents/orchestrator.py`, `services/agent-orchestrator/tests/test/test_orchestrator_planning.py` (`git diff 5bfdc8371 -- orchestrator.py test_orchestrator_planning.py test_orchestrator_resume.py` empty).
- `qa/07-qa-report-w2.md` is absent on main: prior report archived at `.archive/2026-12-23T01-54-18Z/qa/07-qa-report-w2.md` when wave-2 was requeued (acceptance_withdrawn at 2026-12-23T01:54:18Z).

## Cause

The P9 program runs many PM sessions against one shared main worktree. While this lane clears the shared dirt (commits 2af5907b0, 7f7d8c172, ab8616c80, e5da9b7e2, af85fe155, 923001fed, c0e2b7628, b56d4a70b, b133bbf73, 5cffa9ff6, 2a37976e3, 21feaee76, 336681d8d, 54babb089, 855c43f65, 92c17c396), live sibling lanes re-dirty the worktree within seconds. The commit-capture gate refuses committing peer-owned paths freshly written by live sessions (e.g. agent-2037 `app/generator/coverage.py`, `app/generator/scenario.py`; agent-2108 `tests/test/test_model_recommendation.py`, `tests/test/test_model_router.py`; agent-2109 `qa/07-qa-report-w2.md` of M-034; plus state docs and intake outcomes).

Dispatch was attempted 5 times (qa-engineer #103, #123, #142, #245, #272; contract r8→r12), including once while `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` was empty — still refused, so state/doc dirt also enters the candidate tree.

## Next action

1. Let the live sibling seats settle and their PMs commit their paths so `git status --porcelain -- services apps crates docs` is empty.
2. Re-claim M-004/F-117.
3. Dispatch `qa-engineer` for `engineering-qa-engineer-wave-2` (output `docs/modules/M-004-agent-runtime/_features/F-117-dynamic-agent-planning/qa/07-qa-report-w2.md`).
4. Record the Pass with `sdlc_stage_done`, commit the report by pathspec, then `sdlc_release` → current-stage=released.

Durable memory fact: AM-119b46d76608798b (gotcha, topic `p9-shared-worktree-validator-candidate`).
