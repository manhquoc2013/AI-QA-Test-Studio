# F-123 WO-f123-scan — desktop e2e scan (wave 1, rework 2)
## Work orders delivered
- WO-f123-scan → `implemented`: `SCAN_RELOCATE_SNAPSHOT_NOT_FATAL` fixed — both `_snapshot()` calls in `_relocate` (`desktop.py:943-986`) now classify like the main-loop snapshot catch: `TARGET_DISABLED` re-raised, any other `TargetError` sets `fatal_code`/`error_code`/`stop_expansion` and returns `None`; caller (`:1028-1032`) stops without `navigation_error` when fatal; act errors stay budgeted. Partial summary unsaved with `error_code`; prior SiteModel/suite/case rows untouched.
- AC-13..AC-19: AC-16 relocation oracle and AC-18 relocation `TARGET_ERROR`/`TOOL_UNAVAILABLE` oracles green.
## Files changed
- `services/agent-orchestrator/app/targets/desktop.py` only (my delta: `_relocate` + `moved is None` block; peer F-124 uncommitted vision hunks in the same file left untouched).
## Tests owed (test seat: qa-engineer)
- `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
- Shared-worktree receipt `run_call_00_NWHv4jfvMCHSEOaf8oSa9665`: **24 passed, 1 failed** — sole failure `test_ac19` at `tests/test/test_target_desktop_scan.py:783` `assert "app.vision" not in source` (peer F-124 hook import `desktop.py:753`), not caused by this fix (pre-edit receipt `run_call_00_56DadBJzffS0Nqvx5vL69905`: 22 passed / 3 failed, ac16+ac18 failing).
- Isolated receipt `verify_clean_f123.py` (scratch copy: HEAD `desktop.py` + relocation fix, current QA tests): **25 passed in 6.11s** (exit 0).
## Build, lint and typecheck
- `cd services/agent-orchestrator && python -m ruff check app tests` → All checks passed (exit 0); `python scripts/check_layers.py` → OK, 215 files (exit 0); typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert the `_relocate`/caller hunk (restores budgeted `navigation_error` behaviour).
## Method
- Design plan S3c: mid-relocation snapshot loss is a tool/state failure → fatal (except `TARGET_DISABLED` propagation), partial summary unsaved, no DB write; act errors stay budgeted. Rejected: keeping relocation snapshot in the caller's budgeted catch (violates AC-16/AC-18(b)). Thresholds: `DEFAULT_MAX_ERRORS=3` (S1).
## Open risks with an owner
- SPEC_CONTRADICTION: F-123 AC-19 oracle `tests/test/test_target_desktop_scan.py:783` `assert "app.vision" not in source` vs F-124 D6 hook `from app.vision...` at `desktop.py:753` — owner: business-analyst / qa-engineer (`agent-1991`); blocks the 25-pass shared receipt.
- Shared worktree `git diff --name-only` lists other lanes' uncommitted files (docs/*, `tests/test/test_f114_*`, `learning_oracle_support.py`); my only source edit is `desktop.py`.
- Journal (`docs/JOURNAL.md` outside my write scope) suggested line: `fix(M-022/F-123): relocation snapshot failures fatal, partial unsaved with error_code, prior SiteModel/suite rows kept`.
