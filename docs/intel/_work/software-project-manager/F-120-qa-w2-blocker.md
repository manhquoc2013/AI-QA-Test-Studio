# F-120 / M-016 tier-routing-factory — blocker note (attempt 6, 2026-12-23T06:0xZ)

State: F-120 current-stage=engineering-qa-engineer-wave-2; queue=[engineering-qa-engineer-wave-2, engineering-code-reviewer].

Completed and committed:
- BA, design, QA wave-1 Pass (earlier, merged 32ae1e878); QA wave-1 oracle repair 238e426aa.
- backend-developer wave-1 Pass recorded twice more (05:51:28Z, 06:0xZ); dev report dev/05-dev-w1-F-120-tier-routing-factory.md updated with fresh receipts on HEAD 3a1d229c2 (70 passed, ruff OK, check_layers OK 235 files; test_usage_tier_ledger.py 21 passed — former F-126 AC-24 red resolved by M-034 rename to models.routing_bindings).
- engineering-code-reviewer: report reviewer/08-review-report.md repaired (cross-aggregate deep-link removed) and stamped Pass; the engine recorded it Changes-requested earlier (seat-mutation shadow) and sent findings back to dev; dev re-verified Pass.

Blocker: validation_candidate.revision=null — the shared main worktree keeps uncommitted code from other live lanes at record/admission time. Dirty at 06:3xZ (after M-033 report.py 80490f93f, F-122 targets, M-034 settings_router 8b5a7d71e committed): services/agent-orchestrator/app/browser/pom_codegen.py, app/generator/api_test.py, app/generator/case.py, tests/test/test_assertion_library.py — all four are M-032's in-flight backend-developer rework (ses_ecc3af73, code-reviewer blocker API_NODE_CHECK_MISSING); M-032 PM commits them by pathspec when it settles. Earlier rounds: M-033 export rework (dev ses_9279cb65), M-021/F-122 review round (dev ses_1f81c297), M-034 settings_router.py, apps/desktop-ui/tests/model_recommendations.test.ts (M-020/F-121).

Next action (when `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui` is empty):
1. sdlc_stage_done module=M-016/F-120 stage=engineering-backend-developer-wave-1 verdict=Pass artifact=docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/dev/05-dev-w1-F-120-tier-routing-factory.md (mints candidate).
2. Dispatch QA wave-2 (qa/07-qa-report-w2.md) and code-reviewer (reviewer/08-review-report.md) as single tasks.
3. Record both Pass; ai-kit-state-recover op=released kind=feature id=F-120; append docs/JOURNAL.md; commit post_release_paths; sdlc_release status=done.
