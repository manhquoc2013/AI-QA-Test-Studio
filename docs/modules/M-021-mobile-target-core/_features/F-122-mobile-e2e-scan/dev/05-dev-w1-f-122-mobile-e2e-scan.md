# F-122 Mobile E2E Scan — Backend Wave-1 Dev Summary

## Work orders delivered
- WO-F122-scan → partial (`app/targets/scan.py`: D-2 SiteModel scan, caps, pre-checks, typed partial errors; 6/10 scan-oracle tests green; AC-26 blocked at test line 116 by frozen Store order vs oracle expectation).
- WO-F122-suite → partial (`app/targets/mobile_suite.py`: D-3 suite/cases/bindings, NO_FLOWS, regen idempotence; 4/5 suite tests green; AC-30 blocked at oracle line 337).
- WO-F122-surface → partial (`app/api/targets_router.py`, `app/targets/__init__.py`: token-gated POST /targets/scan + /targets/suites, 16 KiB, threadpool, exports; 2/3 route tests green; registration test blocked by FastAPI `_IncludedRouter`).

## Files changed
- `services/agent-orchestrator/app/targets/scan.py` (new)
- `services/agent-orchestrator/app/targets/mobile_suite.py` (new)
- `services/agent-orchestrator/app/targets/__init__.py`
- `services/agent-orchestrator/app/api/targets_router.py`

## Tests owed / run
- `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py -q` → 17 passed, 3 failed (receipt `run_call_01_ZCyAeryrl5kojxk7wbID2992`).
- Green: scan 9/10, suite 4/5, route 2/3, compat 2/2. Failures are oracle/framework conflicts, see open risks.

## Build, lint and typecheck
- `python -m ruff check app tests` → All checks passed (exit 0).
- `python scripts/check_layers.py` → OK, 225 files scanned (exit 0).
- `typecheck: NONE` (Python service; ruff + layers gate run).

## Data and contract changes
- none: reuses frozen SiteModelStore 6 tables (schema v10) and existing test_cases/target_bindings/repository.write_tx; no migration.

## Method
- Design plan D-1..D-4; deterministic D-2 screen key/formula, DFS navigation with self-loop tap edges + back edges, uuid5 store dedupe (element `ref` omitted for stable hash); D-3 content-addressed `mcase-<h>` and F-077 machine_checks.

## Open risks / blockers (owner: qa-engineer for frozen oracle fixes)
1. AC-26 scan test line 116 expects `model["flows"]` in BFS order (home first), but frozen `app/explorer/store.py:376` loads `ORDER BY name` and home key `55689e…` sorts after `1fbba3…`; totals already match (pages 4, elements 10, flow_edges 13).
2. AC-30 suite test line 337 calls `row[4]` on a 1-column `SELECT locator_json FROM target_bindings` (`_NamedRow` length 1) → IndexError after generation succeeded.
3. AC-31 route test `_route_index(app)` expects flattened `app.routes`; FastAPI 0.165.2 wraps every `include_router` in `_IncludedRouter` (path None), so even existing `/targets/profiles` are absent; request-level route tests pass (403/413/200).
4. Adapter `android._parse_bounds` parses only `[x,y,x,y]` not uiautomator `[x1,y1][x2,y2]`, so fixture `bounds_px` are zeros; scan sorts bounds-equal nodes by XML document order to match oracle element/exploration order.
