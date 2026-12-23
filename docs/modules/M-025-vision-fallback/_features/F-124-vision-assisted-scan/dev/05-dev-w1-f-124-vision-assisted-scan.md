# F-124 dev wave-1 — vision-assisted scan (WO-f124-assist, WO-f124-desktop-hook)

## Work orders delivered
- WO-f124-assist → implemented (+ rework 1; rework 2/3 report-only, no code delta): `app/vision/scan_assist.py` D1..D5; `_EnvelopeRedactionSeam`/`_merge_raw_capture` union envelope redaction elements into `RawCapture.meta.elements` (meta=None still REDACTION_FAILED; bytes/callable seams unchanged); `_redaction_elements` classifies password by role OR name; `capture.py` untouched.
- WO-f124-desktop-hook → implemented: `app/targets/desktop.py` (`vision_assist=` kw-only, `DesktopScanResult.vision_assist`, `assist_scan_state` once per triggered state, assisted elements after a11y, `_scan_mask_env` masks node text before persistence).

## Files changed
- `services/agent-orchestrator/app/vision/scan_assist.py` (new; rework 1); `app/vision/__init__.py` (additive re-exports); `app/targets/desktop.py` (hook, `_scan_mask_env`, trailing result field). QA wave-2 report `qa/07-qa-report-w2.md` verdict Pass on unchanged bytes; no new finding to fix.

## Tests owed (test seat: qa-engineer)
- `pytest tests/test/test_vision_scan_assist.py -q` (cwd `services/agent-orchestrator`) — AC-21..AC-27 incl. `test_ac27_envelope_only_redaction_raw_capture_seam`; dev receipt `run_call_02_X17NwrEtYxEspMTfZEvH0650`: 8 passed, 8 total (exit 0); QA w2 receipt `run_call_00_kryzKFCB7GUXhlCRhuTX1112`: 8 passed (21 reused F-086/87/88 + 7 F-123 green).
- `pytest tests/test/test_target_desktop_scan.py -q` — F-123 regression; dev receipt `run_call_00_0R55X1xHuANTOiYbkzqy5749`: 7 passed, 7 total (relaxed oracle; unchanged tree since).

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): All checks passed! (exit 0); `python scripts/check_layers.py` (repo root): `check_layers: OK — 235 file(s) scanned, imports clean` (exit 0); Python-only slice, no TS gate.

## Data and contract changes
- none: no schema/migration (SCHEMA_VERSION 10 unchanged); reuses `vision_traces`; `source`/`bbox_px` in-memory only; `scan_desktop_app`/`DesktopScanResult` additive with defaults. Rollback: delete `scan_assist.py`, its re-exports, the `vision_assist` kw/field and hook loop in `desktop.py`.

## Method
- Design D1..D6 (`design/00-design-plan.md`); D4 fix at the `scan_assist` seam keeping F-087 `capture.py` untouched. Recorded deviations: extra region keys ignored (AC-25 allows ignore/reject); labels masked with `mask_vision_text` (superset of `mask()`, PII per AC-27); five-rung locators `role>label>testid>id>css` (AC-23 oracle).

## Open risks with an owner
- None blocking. Reviewer non-blocking suggestions left as-is per brief: `_locators` unique vs a11y elements only; `_insert` return unchecked on refusal/capture/adapter failure branches (owner: code-reviewer release-note recommendations).
