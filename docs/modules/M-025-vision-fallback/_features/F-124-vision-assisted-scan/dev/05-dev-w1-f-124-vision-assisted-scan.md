# F-124 dev wave-1 — vision-assisted scan (WO-f124-assist, WO-f124-desktop-hook)

## Work orders delivered
- WO-f124-assist → implemented (+ rework 1): `app/vision/scan_assist.py` D1..D5 plus reviewer blocker VISION_ENVELOPE_REDACTION_DROPPED fixed — `_EnvelopeRedactionSeam`/`_merge_raw_capture` union envelope redaction elements into `RawCapture.meta.elements` (preserving seam return shape, `meta=None` ⇒ REDACTION_FAILED, bytes/callable seams unchanged), and `_redaction_elements` classifies password by role OR name.
- WO-f124-desktop-hook → implemented: `app/targets/desktop.py` (`vision_assist=` kw-only, `DesktopScanResult.vision_assist`, `assist_scan_state` once per triggered state, assisted elements after a11y, `_scan_mask_env` masks node text before persistence).

## Files changed
- `services/agent-orchestrator/app/vision/scan_assist.py` (new; rework round 1 touches this file only in code); `app/vision/__init__.py` (additive re-exports); `app/targets/desktop.py` (hook, `_scan_mask_env`, trailing result field).

## Tests owed (test seat: qa-engineer)
- `pytest tests/test/test_vision_scan_assist.py -q` (cwd `services/agent-orchestrator`) — AC-21..AC-27; receipt `run_call_00_PfNU5X5gJdm3JwH8Jxg17598`: 7 passed, 7 total.
- Owed by QA: envelope-only redaction oracle — `RawCapture` seam with empty meta + envelope password/PII node ⇒ region blacked; invalid envelope region ⇒ `REDACTION_FAILED`; password node matched by name only. (`capture.py` untouched.)
- `pytest tests/test/test_target_desktop_scan.py -q` — F-123 regression; receipt `run_call_00_lM0HRPcaHppz8uj6LXfH7317`: 7 passed, 7 total (relaxed F-123 oracle).

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): All checks passed! (exit 0); `python scripts/check_layers.py` (repo root): `check_layers: OK — 225 file(s) scanned, imports clean` (exit 0); Python-only slice, no TS gate.

## Data and contract changes
- none: no schema/migration; reuses `vision_traces`; `source`/`bbox_px` stay in-memory; `scan_desktop_app`/`DesktopScanResult` additive with defaults. Rollback: delete `scan_assist.py`, its re-exports, the `vision_assist` kw/field and hook loop in `desktop.py`.

## Method
- Design D1..D6 (`design/00-design-plan.md`); D4 fix keeps F-087 `capture.py` unchanged and merges envelope regions at the scan_assist seam. Recorded deviations: extra region keys ignored (AC-25 allows ignore/reject); labels masked with `mask_vision_text` (superset of `mask()`, PII per AC-27); five-rung locators `role>label>testid>id>css` (AC-23 oracle).

## Open risks with an owner
- None blocking. Reviewer non-blocking suggestions left as-is per brief: `_locators` unique computed against a11y elements only; `_insert` return value unchecked on refusal/capture/adapter failure branches (owner: code-reviewer release-note recommendations).
