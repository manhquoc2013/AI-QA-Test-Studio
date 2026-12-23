# F-123 WO-f123-scan — desktop e2e scan (wave 1)
## Work orders delivered
- WO-f123-scan → `partial`: S1–S4d implemented in `app/targets/desktop.py`; AC-13..AC-18 + AC-19 behaviour green; one QA-owned oracle line still red (below).
## Files changed
- `services/agent-orchestrator/app/targets/desktop.py` (only file; `git status` = ` M`).
## Tests owed
- `tests/test/test_target_desktop_scan.py` (AC-13..AC-19) + `tests/test/test_target_desktop.py`, `tests/test/test_target_desktop_evidence.py` (F-078/F-079 regression): `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`.
- Receipt `run_call_00_VKvH62oA7rU17OFkbA8O8101`: 24 passed, 1 failed — only `test_ac19_...` at `test_target_desktop_scan.py:753` (`_suites` returns `_NamedRow`, not JSON-serializable). QA fix: `json.dumps([list(r) for r in _suites(conn)], ensure_ascii=False)`.
- Scratch tail check (`verify_ac19_tail.py`): page_count 2, suite `desktop-scan:prof-desktop-scan`, 6 files, 0 secret leaks.
## Build, lint and typecheck
- `python -m ruff check app tests` → All checks passed (exit 0).
- `python scripts/check_layers.py` → OK, 207 files (exit 0).
- typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert `desktop.py`.
## Method
- Design `Method`: content-hash BFS through `TargetCore` (S1–S4d). Oracle-forced deltas: `scan_desktop_app(conn, project_id=..., profile_id=..., ...)`; `truncated_reason="max_errors"`; act `TARGET_ERROR` budgeted; mid-scan snapshot error returns partial unsaved.
## Open risks
- `qa-engineer`: fix oracle line 753 and re-run to green. `solution-designer`: align design S3c with oracle (act `TARGET_ERROR` budgeted, `max_errors`) at review.
