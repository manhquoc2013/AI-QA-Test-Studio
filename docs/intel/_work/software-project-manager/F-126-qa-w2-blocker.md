# M-029/F-126 QA wave-2 dispatch blocker — attempt 6 (2026-12-23 ~06:02Z / 13:02+07)

## State now
- Claim: `M-029/F-126` held (tab-fc83e06f9d3cf672); `current-stage = engineering-qa-engineer-wave-2`, queue `[engineering-qa-engineer-wave-2, engineering-code-reviewer]`.
- Oracle conflict RESOLVED: M-034 commit `109ee8511` renamed the shipped key to `models.routing_bindings`, so test_usage_tier_ledger.py:1212 AC-24 holds.
- F-126 source/tests unchanged: `services/agent-orchestrator/app/llm/usage.py`, `tests/test/test_usage_tier_ledger.py`.

## What happened this attempt (two new failure modes confirmed)
1. Candidate minted TWICE: `9863126ba3fdfd49cd5d0e186ee0ef85bafa3f5e` (05:38:17Z) and `3dc0a445a8ee62cfd6707056170d0880b84053b2` (05:50:50Z), each immediately followed by ONE `task-batch` (join any) of `qa-engineer` + `code-reviewer`.
2. BOTH batches were refused at admission by both validators with "The claim worktree holds no clean committed validation candidate". Cause: the batch waited 180–210 s in the engine's serialized validation write-lease queue (`max_dispatch_concurrency: 1`, lease holders `ses_0d8b46ce…` then `ses_0e06b1b4…` = F-107 qa-engineer wave-2) BEFORE launching; by launch time HEAD/worktree had moved.
3. After 05:50:50Z the worktree never went clean again in ~12 min of polling; `sdlc_stage_done … backend-developer-wave-1 Pass` re-recorded ~8× (05:44:05Z … 06:00:39Z), `validation_candidate.revision = null` every time after that.
   NOTE: a clean instant can also be missed — the status read and the `sdlc_stage_done` call are separate round-trips; call `sdlc_stage_done` directly (it is atomic and harmless when dirty) instead of check-then-act.

## Last dirty code/test list (06:00:39Z)
- M-002/F-106 (`held_by_live_lane`): `services/agent-orchestrator/app/evidence/campaign_report.py`, `app/evidence/report.py`.
- M-033 export lane: `services/agent-orchestrator/app/api/exports_router.py` (new), `app/export/__init__.py`, `app/export/document.py`, `app/export/markdown.py`, `app/export/ooxml.py` (new), `app/export/pdf.py` (new), `app/api/server.py`, `app/repository/repository.py`.
- Earlier rotating: M-021/F-122 (`app/targets/mobile_suite.py`, `scan.py`, `tests/test/test_target_mobile_w2_edges.py`), M-002/F-106 generator (`app/generator/__init__.py`, `oracle_gen.py`, `coverage.py`, `scenario.py`), M-025/F-124 (`app/vision/scan_assist.py`), M-004/F-117 (`app/llm/factory.py`), M-035 (`tests/test/test_f115_misunderstanding_detector.py`, `test_learning_misunderstanding_slice.py`), M-034 (`tests/test/test_model_router.py`, `test_model_recommendation.py`, `test_context_compression.py`).

## Next action (owner: software-project-manager)
1. Poll `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests`; on the first empty read, call `sdlc_stage_done M-029/F-126 engineering-backend-developer-wave-1 Pass` (artifact `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/dev/05-dev-w1-f-126-usage-tier-cost-ledger.md`); retry until `data.validation_candidate.revision` is non-null.
2. Immediately dispatch ONE `task-batch` (join any): `qa-engineer` → `qa/07-qa-report-w2.md` (cwd services/agent-orchestrator: `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → 83 passed; `pytest tests/test/test_pricing_catalog.py -q` → 7 passed; `python -m ruff check app tests` exit 0; acceptance map 33/33; candidate revision cited) AND `code-reviewer` → `reviewer/08-review-report.md` (ruff + `python scripts/check_layers.py`, AC-19..AC-24, F126-R1/R2 re-assessed).
3. Critical: the batch's `launches[].lease_wait_ms` must be small — if it reports a lease wait of minutes (another lane's validator holding the shared validation lease), the candidate will be stale at admission; re-mint and retry rather than letting validators fail.
4. Record both Pass with `sdlc_stage_done`, commit `post_release_paths`, append `docs/JOURNAL.md`, release → `current-stage=released`.
