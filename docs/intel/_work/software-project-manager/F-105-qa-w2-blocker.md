# M-010/F-105 — QA wave-2 / code-reviewer blocker (shared-worktree validation candidate + QA seat lease)

## State now (2026-12-23 ~06:20Z)
- Claim: `M-010/F-105` held (tab-f1e4e6e258d41aba; re-claimed 06:07Z after the earlier failed release).
- `current-stage = engineering-qa-engineer-wave-2`; queue `[engineering-qa-engineer-wave-2, engineering-code-reviewer]`.
- Recorded Pass in main: BA, solution-designer, QA wave-1, backend-developer wave-1 (re-recorded 06:07:01Z on a clean app/tests window, `validation_candidate.revision = 4017fc6b590948d52d63b305f236bb385274da4d`).
- Committed in main: `e4acca770` (app/explorer/crawler.py, context_crawler.py, store.py, app/settings/registry.py, 3-line F-105 delta in app/api/server.py), `3dc0a445a` (F-080 shipped-keys pin in tests/test/test_context_compression.py), `fe1b6dc1b` (JOURNAL), QA wave-1 oracle in `b8e304670`/`6948b1c2b`.
- Not yet done: `qa/07-qa-report-w2.md` (restore + main re-verification), `white_box_scopes["M-010/F-105"]` in `docs/intel/_gates.json`, code-reviewer report, `ai-kit-state-recover op=released kind=feature id=F-105`, `sdlc_release(done)`.
- Original lane branch `ai-studio/lane/TRI-1797929801218-4563-mxzgqg0l` (worktree `...\turn-worktree\65f58541eaa7\l-101540-mxzgqg0l`, HEAD `da8815b4a`) already has QA wave-2 Pass + reviewer pending; `session action=merge_lane` conflicts (feature-brief.md, ba/00-lean-spec.md, _state.md, _evidence.json) and no reachable session can write inside that worktree (`foreign_working_tree`).

## Why it is blocked
`qa-engineer` (wave-2) and `code-reviewer` dispatch is refused at admission:
> The claim worktree holds no clean committed validation candidate, so no validator is dispatched.

and, when the candidate is fresh, the qa-engineer seat lease on `services/agent-orchestrator/app/agents/test_architect.py` (seat default scope) is held by another lane's live QA contract:
> Write-scope conflict: `services/agent-orchestrator/app/agents/test_architect.py` is held by live contract tct_fb7d409e-0aa7-4f68-950e-268a291c1d0d (session ses_75dc3b20eec325925625372e808ea1b1144da3ee3110d67ff23e292aa98f256b), still held after this dispatch waited 240s

The clean window for `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` is seconds wide; other lanes kept it dirty (M-033/F-111 export + api/exports_router.py + settings_router.py + evidence/report.py, M-021 scan/mobile_suite, M-011 generator/coverage.py + oracle_gen.py, M-034 router, M-016/M-025/M-029). One clean window was caught at 06:07:01Z and the backend-dev Pass was re-recorded on candidate `4017fc6b5`, but the immediate qa-engineer dispatch was then blocked by the `test_architect.py` lease (M-020/F-121 qa-engineer) and the window closed during the 240 s wait.

## Next action (recipe proven on F-124/F-126, see F-124-qa-w2-blocker.md)
1. Confirm no other lane's `qa-engineer` contract holds `services/agent-orchestrator/app/agents/test_architect.py` (session inspect; wait for it to settle).
2. Poll `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests`; at the first empty read call `sdlc_stage_done module=M-010/F-105 stage=engineering-backend-developer-wave-1 verdict=Pass artifact=docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/dev/05-dev-w1-f-105-context-aware-crawler.md` and confirm a new `validation_candidate.revision`.
3. Immediately dispatch ONE single `task` (not a batch): `qa-engineer` → `docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/qa/07-qa-report-w2.md`. Brief: restore the report from `ai-studio/lane/TRI-1797929801218-4563-mxzgqg0l:docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/qa/07-qa-report-w2.md`, append a main re-verification section, declare `white_box_scopes["M-010/F-105"]` via `ai-kit-gate --declare white_box --module M-010/F-105 3 <cmd1> <cmd2> <cmd3>` with: `pytest services/agent-orchestrator/tests/explorer/test_context_aware_crawler.py`; the 6-file explorer slice; the 7-file legacy explorer + MCP binding slice; then `ai-kit-gate --scope white_box --module M-010/F-105` (expect 16/43/41) and `python -m ruff check app tests`.
4. Record QA wave-2 Pass; repeat the poll + re-record for `code-reviewer` → `reviewer/08-review-report.md` (Pass; dev open items: server.py outside WO list, OD-5 residual risk, `_crawl_coverage` PARTIAL).
5. Commit both reports by pathspec; `ai-kit-state-recover op=released kind=feature id=F-105`; append release entry to `docs/JOURNAL.md`; `sdlc_release(done)`.
6. Fallback: merge queue on the lane branch after a session bound to `l-101540-mxzgqg0l` resolves the four conflicts (lane versions win), then code-review + release on that branch.
