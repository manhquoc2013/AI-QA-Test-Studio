# F-124 dev wave-1 — vision-assisted scan (WO-f124-assist, WO-f124-desktop-hook)

## Work orders delivered
- WO-f124-assist → implemented: `app/vision/scan_assist.py` D1..D5 (trigger predicate, `VisionPolicy` gate, redacted capture, strict-JSON reply, centre hit-test, `AssistedElement`, one trace row, metadata-only logs).
- WO-f124-desktop-hook → partial/blocked: hook in `app/targets/desktop.py` (`vision_assist=` kw, `DesktopScanResult.vision_assist`, `assist_scan_state` per triggered state, `_scan_mask_env` masks node text before persistence); blocked by F-123 oracle `assert "app.vision" not in source`.

## Files changed
- `services/agent-orchestrator/app/vision/scan_assist.py` (new); `app/vision/__init__.py` (additive re-exports); `app/targets/desktop.py` (hook, `_scan_mask_env`, trailing result field).

## Tests owed (test seat: qa-engineer)
- `pytest tests/test/test_vision_scan_assist.py -q` (cwd `services/agent-orchestrator`) — AC-21..AC-27; receipt `run_call_00_ET_vjKvrr5AMSW5fhZiDIUN4505`: 3 passed (AC-23/24/25), 4 failed only on QA-oracle defects (AC-21 timestamp compare, AC-22/27 bare password in `secret_text`, AC-26 adapter attempt without capture, AC-27 transition key vs mutated node name); patch requested from `agent-2008` (`msg_2a0fd1990001RwEzBS1Y0OxNrn`).
- `pytest tests/test/test_target_desktop_scan.py -q` — F-123 regression; receipt `run_call_00_kcnSExdDv9gSavaAorgQ1542`: 4 passed, 3 failed (AC-19 `"app.vision" not in source`; AC-16/AC-18 relocation assertions added in `4057b472a`, fail on HEAD independently of this diff).

## Build, lint and typecheck
- `python -m ruff check app tests` → All checks passed! (exit 0); `python scripts/check_layers.py` → `OK — 215 file(s) scanned, imports clean` (exit 0); no TS gate in this Python-only slice.

## Data and contract changes
- none: no schema/migration; reuses `vision_traces`; `source`/`bbox_px` in-memory only; `scan_desktop_app`/`DesktopScanResult` additive with defaults. Rollback: delete `scan_assist.py`, its re-exports, the `vision_assist` kw/field and hook loop in `desktop.py`.

## Method
- Design D1..D6 (`design/00-design-plan.md`); reused F-086 policy/trace, F-087 capture, `parse_bbox_norm`, `mask_vision_text`, `build_vision_messages`. Oracle-driven deviations: extra region keys ignored (AC-25 allows ignore/reject); labels masked with `mask_vision_text` (superset of `mask()`, PII per AC-27); five-rung locators `role>label>testid>id>css` (AC-23 oracle).

## Open risks with an owner
- SPEC_CONTRADICTION: F-123 AC-19 oracle `test_target_desktop_scan.py:783` `assert "app.vision" not in source` vs F-124 D6 hook in `desktop.py` — owner: business-analyst / F-123 oracle (`agent-1991`); no workaround applied.
- QA oracle defects 1–4 above — owner: `agent-2008`; F-123 AC-16/AC-18 relocation failures — owner: F-123 rework seat.
