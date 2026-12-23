# M-029/F-126 QA wave-2 dispatch blocker — attempt 4 (2026-12-23 ~04:47Z)

## State now
- Claim: `M-029/F-126` held by this session's tab; `current-stage = engineering-qa-engineer-wave-2`, queue `[engineering-qa-engineer-wave-2, engineering-code-reviewer]`.
- `sdlc_stage_done M-029/F-126 engineering-backend-developer-wave-1 Pass` re-recorded 3× (04:43:44Z, 04:46:15Z, 04:46:58Z; artifact `dev/05-dev-w1-f-126-usage-tier-cost-ledger.md`) — handled as Pass, but `validation_candidate.revision = null` every time:
  "changed paths outside this lane's declared delivery keep the claim worktree from a clean commit".
- Clean window seen once at ~04:40Z (`git status --porcelain -- services/ apps/` empty at HEAD `fb16f14a4`); the worktree was dirty again by the time the `sdlc_stage_done` call ran ~10s later.
- HEAD is `fb16f14a4` (11:38:58+07:00, test(M-021/F-122)). F-126 source/tests are byte-identical to `0f6008400` / QA wave-1 `de724efc3`: `services/agent-orchestrator/app/llm/usage.py`, `tests/test/test_usage_tier_ledger.py`.

## Dirty code/test paths at 04:47Z (none are F-126 work)
- M-002/F-106 (engine `held_by_live_lane`): `services/agent-orchestrator/app/browser/pom_codegen.py`, `app/generator/api_test.py`, `app/generator/case.py`, `app/generator/assertions.py` (new), `app/schemas/test_artifact.py`.
- M-021/F-122 (mobile e2e scan, HEAD `fb16f14a4`): `app/api/targets_router.py`, `app/targets/__init__.py`, `app/targets/mobile_suite.py` (new), `app/targets/scan.py` (new), `app/suites/` (new: `__init__.py`, `router.py`, `service.py`).
- M-034/F-123 (model router / UI lane): `app/repository/repository.py`, plus earlier `app/api/server.py`, `app/api/settings_router.py`, `app/llm/router.py`, `tests/test/test_context_compression.py` (rotating; committed between polls).

## Cross-module oracle conflict (peer msg_2a12c3709001bPK92TJaRJBuwY from build "Review kỹ toàn bộ hệ thống")
- M-034/F-112 (commit `5698ea515`) registered shipped key `models.tier_bindings`; F-126's frozen oracle `tests/test/test_usage_tier_ledger.py::test_ac24_summary_unchanged_with_tier_and_existing_http_contracts_hold` (line 1212, asserts no shipped key contains "tier") FAILS until M-034 renames the key. Routed to M-034 PM (ses_9134a017) asking to rename the key (keep AC-24 frozen). QA wave-2 cannot Pass while this is unresolved.

## Next action (same as before, owner: software-project-manager)
1. At a clean shared worktree (or serialize: mint candidate and launch validators without lease wait), call `sdlc_stage_done M-029/F-126 engineering-backend-developer-wave-1 Pass` (artifact `dev/05-dev-w1-f-126-usage-tier-cost-ledger.md`) and confirm `validation_candidate.revision` is non-null.
2. Immediately dispatch ONE `task-batch` (join any): `qa-engineer` → `qa/07-qa-report-w2.md` (`pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → 83 passed; `pytest tests/test/test_pricing_catalog.py -q` → 7 passed; `python -m ruff check app tests` exit 0; acceptance map 33/33) AND `code-reviewer` → `reviewer/08-review-report.md`.
3. First confirm with M-034 PM (ses_9134a017) that `models.tier_bindings` was renamed so AC-24 is green.
4. Record both Pass, commit `post_release_paths`, release → `current-stage=released`.
