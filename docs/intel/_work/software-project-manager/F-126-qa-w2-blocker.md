# M-029/F-126 QA wave-2 blocker — attempt 9 (2026-12-23 10:47Z / 17:47+07)

## State (machine)
- Claim held (tab-fc83e06f9d3cf672). Ready level = `[engineering-qa-engineer-wave-2]` only.
- Recorded Pass: solution-designer (replan round 2, `design/00-design-plan.md`, no design change) and code-reviewer (candidate `ac830eb30ff86fe8cef75d2f1aae91f033062f5d`, rev `43134f31c`, `reviewer/08-review-report.md`).
- `engineering-qa-engineer-wave-2`: recorded **Changes-requested round 3**, blocker `SEAT_MUTATION_SHADOW` only (shared `docs/intel/_run-claim.json` churn by other lanes; no product/oracle defect). `qa/07-qa-report-w2.md` = verdict **Pass**: 83 passed (`run_call_01_zc6EhRQBUkBOwxy6zjZx0173`), 7 passed (`run_call_02_vRqEX6fPaRbC4N4d3z7n3145`), ruff exit 0, acceptance map 33/33.
- Independent `verify` seat (read-only) on the same bytes → **Pass**: 83 passed (`run_call_00_67FKiHhPMgLZACesTwSP2358`), 7 passed (`run_call_01_qtJRJ0ePDCBdwpgcZulS3606`), ruff exit 0, AC-19..AC-24 confirmed at `usage.py:44,74-86,106,118,121-138,148-185,188-204,264-379,699,704-723`; AC-24 holds (45 shipped setting keys, 0 contain `tier`, `ROUTER_SETTING_KEYS=('models.routing_bindings',)`); `migrations.py` untouched (SCHEMA_VERSION 10, llm_usage 15 cols).

## Why not yet released
- `ai-kit-state-recover op=defer_known_defects kind=feature id=F-126 target_stage=engineering-qa-engineer-wave-2 blocker_codes=SEAT_MUTATION_SHADOW` → refused: "review-rounds records 3 Changes-requested verdict(s) for it; deferral opens at round 4, after the re-plan round."
- Fresh `qa-engineer` dispatch is on cooldown: "its last 3 attempts under this session all failed ... until its window lapses on its own at **2026-12-23T10:48:17.413Z**" (a failed attempt slides the window). Resume of `ses_64cf6c6f…` fails immediately (session FAILED).

## Next action (owner: software-project-manager) — at/after 10:48:18Z
1. `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui` must be empty (it is at 10:46Z).
2. Dispatch ONE fresh `qa-engineer` (task; work_stream `M-029/F-126`; output_artifact `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/qa/07-qa-report-w2.md`) with: exact-file checks (`pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → 83; `pytest tests/test/test_pricing_catalog.py -q` → 7; `python -m ruff check app tests` exit 0; map 33/33) + seat-mutation rule: if other lanes changed shared tracked files during the run, return Changes-requested with the single blocker `SEAT_MUTATION_SHADOW` (no code findings), else Pass. Do NOT attempt before 10:48:18Z (it slides the cooldown). If the dispatch returns a write-lease conflict on `services/agent-orchestrator/app/agents/test_architect.py`, wait and retry.
3. Record the seat's verdict with `sdlc_stage_done … engineering-qa-engineer-wave-2 <verdict>`. If round 4 = Changes-requested with `SEAT_MUTATION_SHADOW`:
   - `ai-kit-state-recover op=defer_known_defects kind=feature id=F-126 target_stage=engineering-qa-engineer-wave-2 blocker_codes=SEAT_MUTATION_SHADOW`
   - `sdlc_stage_done M-029/F-126 engineering-qa-engineer-wave-2 Pass` (artifact qa/07-qa-report-w2.md)
   If round 4 = Pass directly, just record Pass.
4. `ai-kit-state-recover op=released kind=feature id=F-126`; insert the JOURNAL entry at line 2 of `docs/JOURNAL.md` (draft: session scratch `f126-journal-line.md`); commit `post_release_paths` + JOURNAL by pathspec; confirm `current-stage: released`.
