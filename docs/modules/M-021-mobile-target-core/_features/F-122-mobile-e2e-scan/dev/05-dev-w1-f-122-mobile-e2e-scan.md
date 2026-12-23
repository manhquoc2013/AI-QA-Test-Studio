# F-122 Mobile E2E Scan — Backend Wave-1 Dev Summary

Verdict: Pass (rework after code-review/QA-w2)
## Work orders delivered
- WO-F122-scan → implemented (`app/targets/scan.py`): D-2 SiteModel scan, D-4 pre-checks, caps/node_cap halts, typed partial-persist errors; `class_bounds` locator now `{strategy,value=class_name,bounds}` (F-2).
- WO-F122-suite → implemented (`app/targets/mobile_suite.py`): D-3 suite, `mcase-<h>` cases, replay steps + F-077 checks + bindings, NO_FLOWS 422, idempotent regen; iOS now 501 `UNSUPPORTED_PLATFORM` (F-1); suite via `Repository.create_suite(suite_id="SUITE-"+sha256("android-e2e|proj|app_ref")[:16])` + `add_suite_case(order_no=flow_index)` (F-3).
- WO-F122-surface → implemented (`app/api/targets_router.py`, `app/targets/__init__.py`): token-gated POST /targets/scan + /targets/suites, 16 KiB, run_in_threadpool, exports.
## Files changed
- `services/agent-orchestrator/app/targets/scan.py`
- `services/agent-orchestrator/app/targets/mobile_suite.py`
- `services/agent-orchestrator/app/targets/__init__.py`
- `services/agent-orchestrator/app/api/targets_router.py`
## Tests / gates (fresh receipts)
- `pytest` 4 wave-1 oracle files + `test_target_mobile_w2_edges.py` → exit 0, 26 passed / 26 (`run_call_00_DuT4XTVUvO5HlYa24yC34332`).
- `python -m ruff check app tests` → exit 0, All checks passed.
- `python scripts/check_layers.py` → exit 0, 229 files scanned, imports clean.
## Data and contract changes
- none: SiteModelStore 6 tables (schema v10), no migration; suite/case ids stay uuid5/content-hash, suite membership now through Repository API.
## Other findings answer
- F-4 fail-open default kept for direct service calls (wave-1 oracle calls `generate_mobile_suite` without settings; HTTP route passes settings and enforces 403); F-5 XML tie-break kept (F-075 bounds bug); F-6 machine_checks superset kept (AC-30 masked api_key flow); F-8 back step page_url=child + locators [] fixed; F-9 `latest` fallback kept.
## Open risks
- `android._parse_bounds` still only parses `[x1,y1,x2,y2]` (zeros on uiautomator fixture). Owner: F-075 adapter maintainer.
