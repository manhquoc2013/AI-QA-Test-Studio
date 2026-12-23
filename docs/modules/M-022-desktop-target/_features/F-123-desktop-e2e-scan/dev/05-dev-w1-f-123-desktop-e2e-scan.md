# F-123 WO-f123-scan — desktop e2e scan (wave 1, rework 6)
## Work orders delivered
- WO-f123-scan → `implemented`: QA wave-2 residual finding 1 fixed at `desktop.py:1269-1281` — a fatal mid-scan stop now sets `truncated_reason="navigation_error"` (member of the closed AC-16/S1 `_TRUNCATION` enum) while `error_code` still carries the typed cause (`TARGET_ERROR`/`TOOL_UNAVAILABLE`); non-fatal `stop_reason` is validated against `_TRUNCATION` (constant now referenced) with `"navigation_error"` fallback. No other behaviour changed.
- QA wave-2 finding 2 (AC-19 oracle pins F-124 refusal `VISION_DISABLED` and `VisionCapturePipeline.capture_redacted`) lives in QA-owned `tests/test/test_target_desktop_scan.py:844-846`, outside dev write scope; owner qa-engineer with M-025/F-124. Current `app/vision` still exports both (`app/vision/outcomes.py:30`, `app/vision/capture.py:112,160`) and the oracle is green.
## Files changed
- `services/agent-orchestrator/app/targets/desktop.py` only (scope diff `desktop.py`; peer `_state.md` edits in worktree are not mine).
## Tests owed (test seat: qa-engineer)
- `cd services/agent-orchestrator && python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
- Current receipt (uncommitted working tree): test_runner `run_call_00_hugWJIvIUQsuTr8r7Pm85500` → 25 passed, 25 total (exit 0).
- Owed oracle: AC-16/AC-18 partial-scan cases should assert `truncated_reason == "navigation_error"` (inside the AC-16 enum) on mid-scan fatal while `error_code` stays typed; owner qa-engineer.
## Build, lint and typecheck
- `cd services/agent-orchestrator && python -m ruff check app tests` → All checks passed (exit 0); `python scripts/check_layers.py` → OK, 235 files (exit 0); typecheck/build: NONE declared for Python.
## Data and contract changes
- none; rollback = revert the `desktop.py:1269-1281` hunk (restores `truncated_reason = fatal_code`).
## Method
- S1/S3c + AC-16 closed enum: map fatal mid-scan stop to `"navigation_error"` inside `_TRUNCATION` so `truncated_reason` stays in the frozen enum while `error_code` preserves the typed fatal cause (QA w2 option "map to an enum member and drop/use `_TRUNCATION`"). Rejected: keeping `fatal_code` in `truncated_reason` (outside AC-16 enum); dropping `_TRUNCATION` (S1 contract). Thresholds: `DEFAULT_MAX_ERRORS=3`, `_TRUNCATION` 6 members (S1).
## Open risks with an owner
- Design S3c/BR-4 wording still puts fatal code ahead of the truncation enum stress: owner solution-designer/business-analyst reconciles with the AC-16 enum decision now implemented.
- AC-19 oracle depends on F-124 refusal string `VISION_DISABLED` / `capture_redacted` rename — owner qa-engineer with M-025/F-124.
- Journal (`docs/JOURNAL.md` outside write scope) suggested line: `fix(M-022/F-123): fatal scan stop keeps truncated_reason inside AC-16 enum (navigation_error), error_code carries typed cause; _TRUNCATION enforced`.
