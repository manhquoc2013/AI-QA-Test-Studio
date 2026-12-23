# F-123 WO-f123-scan — desktop e2e scan (wave 1)
## Work orders delivered
- WO-f123-scan → `implemented`: S1–S4d in `app/targets/desktop.py`; AC-13..AC-19 oracles green; F-078/F-079 unchanged-green.
## Files changed
- `services/agent-orchestrator/app/targets/desktop.py` (only file; committed in `51c09df91`).
## Tests owed
- `tests/test/test_target_desktop_scan.py` (AC-13..AC-19) + `tests/test/test_target_desktop.py`, `tests/test/test_target_desktop_evidence.py` (F-078/F-079 regression): `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`.
- Re-run on QA-fixed oracle: 25 passed, 25 total (exit 0); QA fixed `test_target_desktop_scan.py:753` (`_NamedRow` → list).
- Earlier receipt `run_call_00_VKvH62oA7rU17OFkbA8O8101`: 24 passed, 1 failed (only that QA-owned line).
## Build, lint and typecheck
- `cd services/agent-orchestrator && python -m ruff check app tests` → All checks passed (exit 0).
- `python scripts/check_layers.py` → OK, 207 files (exit 0).
- typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert `desktop.py` (`51c09df91`).
## Method
- Design `Method`: content-hash BFS through `TargetCore` (S1–S4d). Oracle-settled deltas (design aligned in `3811016bd`): `scan_desktop_app(conn, project_id=..., profile_id=..., ...)`; `truncated_reason="max_errors"`; act `TARGET_ERROR` budgeted; mid-scan snapshot error returns partial unsaved.
## Open risks
- none blocking; QA owns combined-handoff acceptance.
