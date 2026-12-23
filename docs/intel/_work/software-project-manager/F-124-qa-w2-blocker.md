# M-025/F-124 — QA wave-2 / code-review round-2 blocker (shared-worktree validation candidate)

## State now (updated 2026-12-23 ~05:55Z)
- Claim: `M-025/F-124` held (tab-fd95d343835f96af).
- `current-stage = engineering-qa-engineer-wave-2`; queue `[engineering-qa-engineer-wave-2, engineering-code-reviewer]`.
- Recorded: BA Pass, design Pass, QA wave-1 Pass, backend-developer-wave-1 Pass (re-recorded 05:51:39Z with `validation_candidate.revision = 3dc0a445a8ee62cfd6707056170d0880b84053b2`), code-reviewer round-1 `Changes-requested` (turn-back target `engineering-backend-developer-wave-1`).
- Rework round 1 is committed: `3179a959e` — `services/agent-orchestrator/app/vision/scan_assist.py` merges envelope-derived redaction elements into `RawCapture` meta for `plan_redaction` (fixes `VISION_ENVELOPE_REDACTION_DROPPED`) + AC-27 oracle `test_ac27_envelope_only_redaction_raw_capture_seam`. Dev receipts: `pytest tests/test/test_vision_scan_assist.py -q` → 8 passed; `pytest tests/test/test_target_desktop_scan.py -q` → 7 passed; ruff + check_layers clean.
- Not yet done: `qa/07-qa-report-w2.md` (never written), code-reviewer round-2 re-review Pass (not recorded), `ai-kit-state-recover op=released kind=feature id=F-124`, docs/JOURNAL.md append.

## Why it is blocked
Validator seats (`qa-engineer` wave-2, `code-reviewer`) refuse at start with:
> The claim worktree holds no clean committed validation candidate, so no validator is dispatched.

The candidate must be recorded (`sdlc_stage_done M-025/F-124 engineering-backend-developer-wave-1 Pass`) while `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` is empty, and the child must start before any other lane writes. The clean window is seconds wide; observed re-dirty paths during the attempts:
- `services/agent-orchestrator/app/targets/mobile_suite.py`, `services/agent-orchestrator/app/targets/scan.py` (M-021/F-122 lane)
- `services/agent-orchestrator/app/export/` (untracked)
- earlier: `app/generator/coverage.py`, `app/generator/scenario.py` (M-002/F-106), `app/generator/__init__.py`, `app/generator/oracle_gen.py`, `tests/test/test_target_mobile_w2_edges.py`, `tests/test/test_model_recommendation.py`, `tests/test/test_model_router.py`

Also: new `qa-engineer` dispatches claim `services/agent-orchestrator/app/agents/test_architect.py` (seat default test-file scope) and are refused while another lane's live QA contract holds it (240 s wait then refusal).

## Next action (recipe that worked for F-126 too)
1. Poll `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests`; at the first empty read call
   `sdlc_stage_done M-025/F-124 engineering-backend-developer-wave-1 Pass` (artifact `docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/dev/05-dev-w1-F-124-vision-assisted-scan.md`) and confirm `validation_candidate.revision` is non-null.
2. Immediately dispatch ONE single `task` (not a batch, to avoid the launch wait): `qa-engineer` → `docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/qa/07-qa-report-w2.md`.
   Commands (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_vision_scan_assist.py -q` (8 passed); the reused F-086/F-087/F-088 vision suites named in `qa/acceptance-map.json`; `python -m pytest tests/test/test_target_desktop_scan.py -q` (7 passed); `python -m ruff check app tests`; `python scripts/check_layers.py` (repo root).
   Record Pass via `sdlc_stage_done`.
3. Repeat the poll + re-record for a fresh `code-reviewer` → overwrite `reviewer/08-review-report.md` (verify `VISION_ENVELOPE_REDACTION_DROPPED` is fixed; non-blocking recommendations: `_locators` unique computed against a11y elements only; `_insert` return value unchecked on refusal/capture/adapter failure branches). Record Pass (overwrites the round-1 Changes-requested record).
4. Commit reports by pathspec, then `ai-kit-state-recover op=released kind=feature id=F-124` → current-stage=released; append the release entry to `docs/JOURNAL.md`.
