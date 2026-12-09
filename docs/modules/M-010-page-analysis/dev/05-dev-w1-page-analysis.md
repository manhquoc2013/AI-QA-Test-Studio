# M-010 wave 1 — page-analysis backend (F-030..F-035)

## Work orders delivered
- WO-explorer-adapter, -crawler, -element-model, -api-capture, -flow-graph, -site-model-store: all `implemented` (F-030..F-035, AC-1..5 each); none partial or blocked.

## Files changed
NEW `app/browser/mcp_binding.py`; `app/explorer/{__init__,crawler,element_model,api_capture,flow_graph,store,site_model_store}.py`; EDIT `app/storage/migrations.py` (`SCHEMA_VERSION=2`, `_v2_site_model`); NEW `tests/browser/{fixture_server,stub_playwright_mcp,test_mcp_binding_adapter}.py`; `tests/explorer/{fixture_site,test_crawler_fixture,test_element_form_fixture,test_api_capture_har,test_flow_graph_samples,test_site_model_store}.py`. `site_model_store.py` is a 4-line alias of `store.py`, so the design name and the QA-pinned name share one implementation.

## Tests owed and run (green on the exact declared files)
- `pytest -q tests/browser/test_mcp_binding_adapter.py` → 8 passed (run_call_00_ET_StS87OpoMn9ebNu0SVnY8117). F-030: five port shapes through the real stdio stub; `file://` refused with the runner untouched; `McpCallTimeout(attempts=3)` after 3 calls; one respawn then success; always-dead → `McpUnavailable`; `initialize`/`isError` overrides.
- `pytest -q tests/explorer/test_crawler_fixture.py` → 7 passed (run_call_00_ET_zPsHUO2uHf23AgkBG1GO5326). F-031: 20 rows in `(depth,url)`, `duplicate_of`, 500 → `state='error'`, depth/page caps recorded, canonical dedupe, same-origin, determinism, <120 s.
- `pytest -q tests/explorer/test_element_form_fixture.py test_api_capture_har.py test_flow_graph_samples.py test_site_model_store.py` → 20 passed (run_call_00_ET_NJkZpoHlhAQvE2MIlDZf4244). F-032..F-035: reload stability, OpenAPI merge, cycle/rank/named flows, field round-trip, version refusal, idempotent save, v0/v1→2, FK.

## Build, lint and typecheck
`python -m compileall app tests/browser tests/explorer` → exit 0. Ruff is not installed in this sandbox (`No module named ruff`) and this service declares no typecheck/lint script; Rust gates untouched.

## Data and contract changes
Expand step shipped: `_v2_site_model` appended to `_LADDER`, plain `CREATE TABLE` (never `IF NOT EXISTS`), `SCHEMA_VERSION=2`; the v1 schema and rows are untouched, so v1 readers keep running. Rollback: drop the six tables and `PRAGMA user_version=1`; no persisted value is reinterpreted.

## Method
Design plan §Method as written: thread-deadline provider client, constant `browser_evaluate` programs, BFS heap crawl, match-then-template templating, three-colour DFS, uuid5 ids.

## Open risks
- risk: two stale oracles, both owned by `qa-engineer` (combined run run_call_00_KkWLnTuImHH4LNzlbkzR3088: 42 passed, 2 failed). `tests/test/test_explorer_element_model.py:138` counts r7 (`display:none`, `hidden=False`) as visible while `:212` asserts "Bí mật" absent — code follows AC-5/BR-2, fix the predicate. `tests/acceptance/test_f027_project_lifecycle.py:150-151` pins `SCHEMA_VERSION == 1`, stale after the mandated ladder step — compare to `SCHEMA_VERSION`.
- note: `tests/fixtures/**` is outside this seat's write scope, so the same data is built in-test (tmp_path HAR, inline snapshots, stdlib HTTP site); the design-owned fixtures drop in without test edits. `network()` returns the ack envelope (`ok/payload/attempts`) carrying the design's entry list under `payload` — QA pins the envelope, design pins the entries, both hold.
