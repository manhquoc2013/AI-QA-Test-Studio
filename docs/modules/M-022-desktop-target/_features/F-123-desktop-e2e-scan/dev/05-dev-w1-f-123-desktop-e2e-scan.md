# F-123 WO-f123-scan — desktop e2e scan (wave 1, replan-once confirmation)
## Work orders delivered
- WO-f123-scan → `implemented` (replan-once confirmed, no code change): `git status --porcelain -- services/agent-orchestrator/app/targets/desktop.py` is empty (clean) at HEAD `698dcc6e4`; runtime at commit `87bdfdf56` (`desktop.py:1269-1281`) matches revised design plan S3c line 28 / AC-16 row line 47 — fatal mid-scan → `truncated_reason="navigation_error"` inside `_TRUNCATION` with typed `error_code`, non-fatal `stop_reason` coerced to `"navigation_error"` when outside `_TRUNCATION`, budgeted errors stop at `max_errors`.
- Earlier rework-6 fixes unchanged: QA w2 finding 1 landed in `desktop.py:1269-1281`; finding 2 (AC-19 oracle pins F-124 `VISION_DISABLED`/`capture_redacted`) stays QA-owned in `tests/test/test_target_desktop_scan.py:844-846` (both still exported by `app/vision`; oracle green).
## Files changed
- none this replan (`desktop.py` clean, untouched since `87bdfdf56`); dev report only.
## Tests owed (test seat: qa-engineer)
- `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
- Replan receipt: test_runner `run_call_00_HeCx6Omm99G6YYF8OTv93477` → 25 passed, 25 total (exit 0), includes QA's 4 AC-16 fatal `truncated_reason == "navigation_error"` assertions (`test_target_desktop_scan.py:607,625,638,720`).
- Earlier receipt `run_call_00_hugWJIvIUQsuTr8r7Pm85500` was pre-replan and is superseded by the run above.
## Build, lint and typecheck
- `cd services/agent-orchestrator && python -m ruff check app tests` → All checks passed (exit 0); `python scripts/check_layers.py` → OK, 235 files (exit 0); typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert the `desktop.py:1269-1281` hunk in `87bdfdf56`.
## Method
- Revised design plan S3c/AC-16 enum: fatal mid-scan → `"navigation_error"` (closed `_TRUNCATION`), typed `error_code` preserved; non-fatal stop_reason coerced if non-member. Replan requested no code change; runtime checked against plan lines 28/47. Thresholds: `DEFAULT_MAX_ERRORS=3`, `_TRUNCATION` 6 members (S1).
## Open risks with an owner
- AC-19 oracle depends on F-124 refusal string `VISION_DISABLED` / `capture_redacted` rename — owner qa-engineer with M-025/F-124.
- Journal (`docs/JOURNAL.md` outside write scope) suggested line: `fix(M-022/F-123): fatal scan stop keeps truncated_reason inside AC-16 enum (navigation_error), error_code carries typed cause; S3c/AC-16 aligned`.
