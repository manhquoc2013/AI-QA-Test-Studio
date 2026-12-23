# F-123 WO-f123-scan — desktop e2e scan (wave 1, rework 3)
## Work orders delivered
- WO-f123-scan → `implemented`: `SCAN_RELOCATE_SNAPSHOT_NOT_FATAL` committed in `d5a1c7406` (`git status --porcelain -- desktop.py` clean): both `_snapshot()` calls in `_relocate` (`desktop.py:959-983`) classify like the main-loop snapshot catch — `TARGET_DISABLED` re-raised, other `TargetError` sets `fatal_code`/`error_code`/`stop_expansion` and returns `None`; caller (`:1028-1032`) stops without `navigation_error` when fatal; act errors stay budgeted; partial summary unsaved with `error_code`, prior SiteModel/suite/case rows untouched.
- AC-16/AC-18 relocation oracles green; SPEC_CONTRADICTION settled by BA (F-124 additive default-off `vision_assist=None` hook stands; F-123 scan path vision-free when hook is off); QA wave-2 owns relaxing the AC-19 oracle at `tests/test/test_target_desktop_scan.py:782-786` (file unchanged since `4057b472a`, QA-owned, not edited here).
## Files changed
- `services/agent-orchestrator/app/targets/desktop.py` only (no app source changed this rework; committed `d5a1c7406`).
## Tests owed (test seat: qa-engineer)
- `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
- Three-file receipt `run_call_03_ZU9kpuMsQbVFLUyEb9Ts3719`: 24 passed, 1 failed (exit 1) — sole failure `test_ac19` at `tests/test/test_target_desktop_scan.py:783` `assert "app.vision" not in source` (stale oracle pending QA wave-2).
- Relocation slice receipt `run_call_00_mE1ekfySL6xn6Sx3iGXO7653` (`-k "ac16 or ac18"`): 2 passed, 2 total (exit 0).
- Isolated F-123-only receipt (`verify_clean_f123.py`): 25 passed in 6.11s (exit 0).
## Build, lint and typecheck
- `cd services/agent-orchestrator && python -m ruff check app tests` → All checks passed (exit 0); `python scripts/check_layers.py` → OK, 219 files (exit 0); typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert the `_relocate`/caller hunk (restores budgeted `navigation_error` behaviour).
## Method
- Design plan S3c: mid-relocation snapshot loss is a tool/state failure → fatal (except `TARGET_DISABLED` propagation), partial summary unsaved, no DB write; act errors stay budgeted. Rejected: keeping relocation snapshot in the caller's budgeted catch (violates AC-16/AC-18(b)). Thresholds: `DEFAULT_MAX_ERRORS=3` (S1).
## Open risks with an owner
- BLOCKED on QA wave-2: relax AC-19 oracle `tests/test/test_target_desktop_scan.py:782-786` to behavioural vision-off assertion so the three-file suite returns to 25/25 — owner: qa-engineer.
- Journal (`docs/JOURNAL.md` outside my write scope) suggested line: `fix(M-022/F-123): relocation snapshot failures fatal, partial unsaved with error_code, prior SiteModel/suite rows kept`.
