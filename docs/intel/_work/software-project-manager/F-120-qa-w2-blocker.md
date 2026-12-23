# F-120 / M-016 tier-routing-factory — blocker note (attempt 10, 2026-12-23T07:3xZ)

State: F-120 current-stage=engineering-qa-engineer-wave-2; stages-queue=[engineering-qa-engineer-wave-2] ONLY.

Completed and committed:
- BA, design, QA wave-1 Pass (merged 32ae1e878); QA wave-1 oracle repair 238e426aa.
- backend-developer wave-1 Pass (rework candidate 37762303f; fresh receipts: pytest 4 files 60 passed on 365cd4432, ruff exit 0, check_layers exit 0 235 files).
- engineering-code-reviewer Pass RECORDED at 07:22:58Z (child ses_2c90f77d, Pass/medium at candidate 37762303f: AC-1..AC-7 + DR-1..DR-6 hold; R1/R2 closed; R3/R4 low non-blocking, owner M-016 solution-designer).
- docs/JOURNAL.md F-120 shipped-behaviour entry added by backend-developer.

Blocker: only engineering-qa-engineer-wave-2 remains; its qa-engineer dispatch is refused twice (240s lease waits each) with:
"Write-scope conflict: `services/agent-orchestrator/app/agents/test_architect.py` is held by live contract tct_97067e39-ba68-4ef2-afba-04100742bc07 (session ses_6deba46745eab27aeb9b2a4945c04ca222a82bef0f45134333e71f15e78d46bd), still held after this dispatch waited 240s for it (budget.taskWriteLeaseWaitSeconds)."
Holder: M-010/F-105 qa-engineer 07-qa-report-w2 (ses_6deba467, running). The qa-engineer seat serializes fleet-wide on that ticket path; write_scope narrowing does not bypass it.

Next steps once the lease is free (HEAD may have moved past 37762303f / 865d4e641):
1. sdlc_claim M-016/F-120; check `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui` is empty.
2. sdlc_stage_done M-016/F-120 engineering-backend-developer-wave-1 Pass (mints fresh validation_candidate.revision).
3. Dispatch ONE qa-engineer: engineering-qa-engineer-wave-2, output_artifact docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w2.md, work_stream M-016/F-120, write_scope that report only; battery: pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_budget_guard.py -q; pytest tests/test/test_usage_tier_ledger.py -q; ruff check app tests; check_layers.py; verdict Pass/Changes-requested.
4. Record its Pass with sdlc_stage_done (stage engineering-qa-engineer-wave-2, artifact qa/07-qa-report-w2.md).
5. ai-kit-state-recover op=released kind=feature id=F-120; commit post_release_paths; sdlc_release status=done.
