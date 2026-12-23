# F-123 WO-f123-scan — desktop e2e scan (wave 1, rework 4)
## Work orders delivered
- WO-f123-scan → `implemented`: `SCAN_RELOCATE_SNAPSHOT_NOT_FATAL` fix committed in `d5a1c7406` (`git status --porcelain -- desktop.py` clean): both `_snapshot()` calls in `_relocate` (`desktop.py:959-983`) classify like the main-loop snapshot catch — `TARGET_DISABLED` re-raised, other `TargetError` sets `fatal_code`/`error_code`/`stop_expansion` and returns `None`; caller (`:1028-1032`) stops without `navigation_error` when fatal; act errors stay budgeted; partial summary unsaved with `error_code`, prior SiteModel/suite/case rows untouched.
- AC-13..AC-19 all green after QA wave-2 relaxed the AC-19 oracle per the BA settlement (F-124 additive default-off `vision_assist=None` hook stands; vision-off scan path makes zero capture/vision/LLM/network calls).
## Files changed
- `services/agent-orchestrator/app/targets/desktop.py` only (no app source changed this rework; already committed in `d5a1c7406`).
## Tests owed (test seat: qa-engineer)
- `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
- Receipt `run_call_04_WhLYo2IBCG9gyYGS1d9j6238` (HEAD `995d23531`, QA wave-2 oracle on disk): 25 passed, 25 total (exit 0).
## Build, lint and typecheck
- `cd services/agent-orchestrator && python -m ruff check app tests` → All checks passed (exit 0); `python scripts/check_layers.py` → OK, 225 files (exit 0); typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert the `_relocate`/caller hunk in `desktop.py` (restores budgeted `navigation_error` behaviour).
## Method
- Design plan S3c: mid-relocation snapshot loss is a tool/state failure → fatal (except `TARGET_DISABLED` propagation), partial summary unsaved, no DB write; act errors stay budgeted. Rejected: keeping relocation snapshot in the caller's budgeted catch (violates AC-16/AC-18(b)). Thresholds: `DEFAULT_MAX_ERRORS=3` (S1).
## Open risks with an owner
- none blocking; QA owns combined-handoff acceptance. Prior QA-oracle stale blocker resolved by QA wave-2's behavioural vision-off oracle; `tests/test/test_target_desktop_scan.py` shows ` M` in the shared tree (QA peer's uncommitted oracle edit), not touched by me.
- Journal (`docs/JOURNAL.md` outside my write scope) suggested line: `fix(M-022/F-123): relocation snapshot failures fatal, partial unsaved with error_code, prior SiteModel/suite rows kept`.
