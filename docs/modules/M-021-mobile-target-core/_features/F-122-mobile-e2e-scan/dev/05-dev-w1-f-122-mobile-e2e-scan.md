# F-122 Mobile E2E Scan — Backend Wave-1 Dev Summary

Verdict: Pass
## Work orders delivered
- WO-F122-scan → implemented (`app/targets/scan.py`): D-2 SiteModel scan via injected adapter, D-4 pre-check order, caps/node_cap halts, typed partial-persist errors.
- WO-F122-suite → implemented (`app/targets/mobile_suite.py`): D-3 `android:e2e:<app_ref>`, `mcase-<h>` cases, replay steps + F-077 machine_checks + target_bindings, NO_FLOWS 422, idempotent regen.
- WO-F122-surface → implemented (`app/api/targets_router.py`, `app/targets/__init__.py`): token-gated POST /targets/scan + /targets/suites, 16 KiB body, run_in_threadpool, exports.
## Files changed
- `services/agent-orchestrator/app/targets/scan.py` (new)
- `services/agent-orchestrator/app/targets/mobile_suite.py` (new)
- `services/agent-orchestrator/app/targets/__init__.py`
- `services/agent-orchestrator/app/api/targets_router.py`
## Tests run (receipts)
- `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py -q` → exit 0, 20 passed / 20 (`run_call_00_kNkMQXA8iBL2aQltrD3q3834`).
- `python -m ruff check app tests` → exit 0, All checks passed.
- `python scripts/check_layers.py` → exit 0, 225 files scanned, imports clean.
## Data and contract changes
- none: reuses SiteModelStore 6 tables (schema v10), existing test tables and `repository.write_tx`; no migration.
## Method
- Design plan D-1..D-4: deterministic ordered traversal, self-loop tap edges + back edges, `ref` omitted from element payload so uuid5/site_hash dedupe across scans; suite cases content-addressed and masked end-to-end.
## Open risks
- `android._parse_bounds` does not parse `[x1,y1][x2,y2]` fixture bounds (zeros); scan falls back to XML document order when bounds tie. Owner: F-075 adapter maintainer.
