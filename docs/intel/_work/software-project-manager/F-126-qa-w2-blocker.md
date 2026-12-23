# M-029/F-126 QA wave-2 dispatch blocker — attempt 5 (2026-12-23 ~05:08Z / 12:08+07)

## State now
- Claim: `M-029/F-126` held (tab-fc83e06f9d3cf672); `current-stage = engineering-qa-engineer-wave-2`, queue `[engineering-qa-engineer-wave-2, engineering-code-reviewer]`.
- `sdlc_stage_done M-029/F-126 engineering-backend-developer-wave-1 Pass` re-recorded 5× this attempt (04:59:12Z, 04:59:56Z, 05:02:11Z, 05:07:47Z + earlier) — Pass records, but `validation_candidate.revision = null` every time:
  "changed paths outside this lane's declared delivery keep the claim worktree from a clean commit".
- HEAD `b8e304670` (12:05:19+07). Oracle conflict RESOLVED: M-034 commit `109ee8511` renamed the shipped key to `models.routing_bindings`, so test_usage_tier_ledger.py:1212 AC-24 can pass.
- F-126 source/tests unchanged: `services/agent-orchestrator/app/llm/usage.py`, `tests/test/test_usage_tier_ledger.py`.

## Dirty code/test paths at 05:08Z (none are F-126 work)
- M-021/F-122 (mobile e2e scan): `services/agent-orchestrator/tests/test/test_target_mobile_route.py`, `test_target_mobile_scan.py` (staged), `test_target_mobile_suite.py` (staged).
- M-025/F-124 (vision assisted scan): `services/agent-orchestrator/app/vision/scan_assist.py` (just modified).
- Earlier this attempt (now committed): M-032 suites/assertions/pom_codegen/api_test/case/test_artifact; M-035 f115 detector; M-010/F-105 tests/explorer/*; M-034 router/settings/server/repository/test_context_compression.

## Next action (same recipe; owner: software-project-manager)
1. Poll `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests`; at the first empty read call `sdlc_stage_done M-029/F-126 engineering-backend-developer-wave-1 Pass` (artifact `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/dev/05-dev-w1-f-126-usage-tier-cost-ledger.md`) and confirm `validation_candidate.revision` is non-null; retry the call until it is.
2. Immediately dispatch ONE `task-batch` (join any): `qa-engineer` → `qa/07-qa-report-w2.md` (`pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → 83 passed; `pytest tests/test/test_pricing_catalog.py -q` → 7 passed; `python -m ruff check app tests` exit 0; acceptance map 33/33) AND `code-reviewer` → `reviewer/08-review-report.md`.
3. Record both Pass, commit `post_release_paths`, release → `current-stage=released`.
