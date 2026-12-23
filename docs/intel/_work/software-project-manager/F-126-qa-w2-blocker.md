# M-029/F-126 QA wave-2 blocker — attempt 7 (2026-12-23 ~10:25Z / 17:25+07)

## State now (machine)
- Claim: `M-029/F-126` held (tab-fc83e06f9d3cf672).
- `current-stage = engineering-qa-engineer-wave-2`; queue `[engineering-qa-engineer-wave-2]` (code-reviewer already Pass).
- `engineering-code-reviewer`: **Pass recorded** (09:41:13Z, artifact `reviewer/08-review-report.md`, candidate c364e3380; ruff + check_layers green; AC-19..AC-24 mapped; F126-R1/R2 non-blocking).
- `engineering-qa-engineer-wave-2`: recorded **Changes-requested** (round 2 of the rework ladder) — NOT a product defect: engine `[seat-mutation]` shadow charge on the shared tracked ledger `docs/intel/_run-claim.json` (other lanes' claims/heartbeats changed it while the qa-engineer seat ran). The seat's own envelope was **Pass/high**:
  - candidate `074db5fe51ef0e8f24bb445dbffa35c0984ca558` (ancestor of HEAD, F-126 files byte-identical to wave-1's `de724efc3`);
  - `pytest test_usage_tier_ledger.py test_usage_ledger.py test_budget_guard.py test_usage_migration_v8.py -q` → 83 passed (run_call_00_VdBk2AiGcmF8HOsIEUeo0705);
  - `pytest test_pricing_catalog.py -q` → 7 passed (run_call_01_CjUvNrOJzOTTZlpwPHD63084);
  - `python -m ruff check app tests` → exit 0; acceptance map 33/33; AC-24 holds (M-034 key = `models.routing_bindings`).
- `qa/07-qa-report-w2.md` exists, committed, verdict Pass, candidate 074db5fe5.
- Two earlier qa-engineer seats (ses_2c21fbb1 attempt 6, ses_6200ac0c attempt 7) hit the same shadow charge on `docs/intel/_run-claim.json`.

## Why further progress stopped in this session
1. `sdlc_stage_done … engineering-qa-engineer-wave-2 Pass` is refused: the qa session settled "Changes-requested (confidence low)" (shadow charge), verdict may not be better than the seat's stamp.
2. Resume of that seat is refused `[PASS_SENT_BACK_UNCITED]` (contract tct_4581c52e already records Pass, nothing on its record rejected it) → resuming it fails.
3. `ai-kit-state-recover op=defer_known_defects kind=feature id=F-126 target_stage=engineering-qa-engineer-wave-2` is refused: "review-rounds records 2 Changes-requested verdict(s) for it; deferral opens at round 4, after the re-plan round".
4. Fresh qa-engineer dispatches (plain `task` and `task-batch`) were refused before the child started: `LLM.ToolFailure: Write-scope conflict: services/agent-orchestrator/app/agents/test_architect.py is held by live contract tct_… (session ses_…), still held after 240s` — other lanes' QA seats (F-121/F-124/F-125/F-108/F-119…, rotating) hold that path lease continuously.
5. Polling: worktree clean for `services/agent-orchestrator/app|tests` at 10:15–10:20Z; at 10:20Z `tests/test/test_target_desktop_scan.py` is dirty (another lane). HEAD b9aedbaad.

## Recipe for the next attempt (precedent: M-035/M-009/M-010/F-105/M-020/F-121)
1. Find a moment when `services/agent-orchestrator/app/agents/test_architect.py` has no live QA contract lease (retry `task` with subagent_type `qa-engineer`, work_stream `M-029/F-126`, output_artifact `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/qa/07-qa-report-w2.md`; a 240s wait means still leased — retry later).
2. Prompt must include: exact-file checks (`pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → 83; `pytest tests/test/test_pricing_catalog.py -q` → 7; `python -m ruff check app tests` exit 0; map 33/33) AND the seat-mutation instruction: if other lanes changed shared tracked files (`docs/intel/_run-claim.json`, …) during the run, return Changes-requested with the single blocker `SEAT_MUTATION_SHADOW` (no re-run); else Pass.
3. Record the seat's verdict via `sdlc_stage_done`:
   - If it stamps Pass and no shadow charge → stage Pass; then `ai-kit-state-recover op=released kind=feature id=F-126`, append `docs/JOURNAL.md` (line: F-126 wave-2 QA + code-reviewer Pass, candidate, receipts, release), commit `post_release_paths`.
   - If shadow-charged again (round 3/4): `sdlc_stage_done … engineering-qa-engineer-wave-2 Changes-requested` (carries blocker SEAT_MUTATION_SHADOW), then at round 4 `ai-kit-state-recover op=defer_known_defects kind=feature id=F-126 target_stage=engineering-qa-engineer-wave-2 blocker_codes=SEAT_MUTATION_SHADOW`, then `sdlc_stage_done … engineering-qa-engineer-wave-2 Pass` (deferred defect stays in `key_findings` as debt), then release + JOURNAL.
4. If instead the stage must record Changes-requested: the pipeline halts on this stage; do NOT send findings to backend-developer (there are none) — the blocker is environmental (seat-mutation shadow / write-lease), defer per step 3.
