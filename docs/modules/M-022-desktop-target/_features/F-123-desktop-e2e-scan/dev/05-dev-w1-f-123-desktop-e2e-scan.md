# F-123 WO-f123-scan — desktop e2e scan (wave 1, rework 5)
## Work orders delivered
- WO-f123-scan → `implemented`: `SCAN_RELOCATE_SNAPSHOT_NOT_FATAL` fix committed in `d5a1c7406` (`git status --porcelain -- desktop.py` clean at HEAD `2a3bcac9b`): `_relocate` snapshot failures (`desktop.py:959-983`) classify like the main-loop snapshot catch — `TARGET_DISABLED` re-raised, other `TargetError` sets `fatal_code`/`error_code`/`stop_expansion` and returns `None`; caller (`:1028-1032`) stops without `navigation_error` when fatal; act errors stay budgeted; partial summary unsaved with `error_code`, prior SiteModel/suite/case rows untouched.
- AC-13..AC-19 green on committed candidate; QA wave-2 verified independently (`qa/07-qa-report-w2.md`, Pass, no defect findings); no app source changed this rework.
## Files changed
- `services/agent-orchestrator/app/targets/desktop.py` only (no app source changed since `d5a1c7406`).
## Tests owed (test seat: qa-engineer)
- `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
- Current receipt (HEAD `2a3bcac9b`): 25 passed, 25 total (exit 0); QA wave-2 independent receipt `run_call_00_Wq8flSMe5eclBX50EsRO2678` 25/25 passed (exit 0).
## Build, lint and typecheck
- `cd services/agent-orchestrator && python -m ruff check app tests` → All checks passed (exit 0); `python scripts/check_layers.py` → OK, 228 files (exit 0); typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert the `_relocate`/caller hunk in `desktop.py` (restores budgeted `navigation_error` behaviour).
## Method
- Design plan S3c: mid-relocation snapshot loss is a tool/state failure → fatal (except `TARGET_DISABLED` propagation), partial summary unsaved, no DB write; act errors stay budgeted. Rejected: keeping relocation snapshot in the caller's budgeted catch (violates AC-16/AC-18(b)). Thresholds: `DEFAULT_MAX_ERRORS=3` (S1).
## Open risks with an owner
- none blocking. QA wave-2 residual non-blocking: `_TRUNCATION` unreferenced / `truncated_reason=fatal_code` outside the AC-16 enum (`desktop.py:641-650,1270`) — owner solution-designer / business-analyst (design S3c documents `truncated_reason=code`); AC-19 oracle pins F-124 `VISION_DISABLED` string — owner qa-engineer with M-025/F-124.
- Journal (`docs/JOURNAL.md` outside my write scope) suggested line: `fix(M-022/F-123): relocation snapshot failures fatal, partial unsaved with error_code, prior SiteModel/suite rows kept`.
