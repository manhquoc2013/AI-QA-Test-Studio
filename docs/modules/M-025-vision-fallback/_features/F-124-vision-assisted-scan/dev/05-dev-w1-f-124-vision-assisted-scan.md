# F-124 dev wave-1 — vision-assisted scan (WO-f124-assist, WO-f124-desktop-hook)

## Work orders delivered
- WO-f124-assist → implemented: `app/vision/scan_assist.py` D1..D5 (trigger predicate, `VisionPolicy` gate, redacted capture, strict-JSON reply, centre hit-test, `AssistedElement`, one trace row per attempt, metadata-only logs); F-124 oracles AC-21..AC-27 green.
- WO-f124-desktop-hook → implemented (F-124 slice): `app/targets/desktop.py` (`vision_assist=` kw-only, `DesktopScanResult.vision_assist`, `assist_scan_state` once per triggered state, assisted elements after a11y, `_scan_mask_env` masks node text before persistence); F-124 hook oracles green. F-123 AC-19 substring oracle is a cross-lane note, not a F-124 blocker.

## Files changed
- `services/agent-orchestrator/app/vision/scan_assist.py` (new); `app/vision/__init__.py` (additive re-exports); `app/targets/desktop.py` (hook, `_scan_mask_env`, trailing result field).

## Tests owed (test seat: qa-engineer)
- `pytest tests/test/test_vision_scan_assist.py -q` (cwd `services/agent-orchestrator`) — AC-21..AC-27; QA receipt `run_call_00_xLlWfiZEBdhuHIaPn5ke7822` + dev fresh re-run: 7 passed, 7 total.
- Cross-lane note: `pytest tests/test/test_target_desktop_scan.py -q` (F-123 oracle) receipt `run_call_00_JJ61MMOYDB3q0nfHLDfG4464`: 6 passed, 1 failed — only `test_ac19...` `test_target_desktop_scan.py:783` `assert "app.vision" not in source` (F-123 lane owns the oracle relaxation under amended AC-18(c)/AC-19; AC-16/AC-18 relocation oracles passed on HEAD).

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): All checks passed! (exit 0); `python scripts/check_layers.py` (repo root): `check_layers: OK — 215 file(s) scanned, imports clean` (exit 0); Python-only slice, no TS gate.

## Data and contract changes
- none: no schema/migration; reuses `vision_traces`; `source`/`bbox_px` stay in-memory; `scan_desktop_app`/`DesktopScanResult` additive with defaults. Rollback: delete `scan_assist.py`, its re-exports, the `vision_assist` kw/field and hook loop in `desktop.py`.

## Method
- Design D1..D6 (`design/00-design-plan.md`); reused F-086 policy/trace, F-087 capture, `parse_bbox_norm`, `mask_vision_text`, `build_vision_messages`. Oracle-driven deviations: extra region keys ignored (AC-25 allows ignore/reject); labels masked with `mask_vision_text` (superset of `mask()`, PII per AC-27); five-rung locators `role>label>testid>id>css` (AC-23 oracle).

## Open risks with an owner
- Cross-lane: F-123 AC-19 oracle `assert "app.vision" not in source` (`test_target_desktop_scan.py:783`) vs F-124 D6 hook — owner: F-123 lane (`agent-2028` / `agent-1991`) relaxing the oracle; no dynamic-import workaround applied.
