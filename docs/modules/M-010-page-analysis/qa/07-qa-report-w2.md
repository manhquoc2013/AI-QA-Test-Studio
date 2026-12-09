# M-010 page-analysis — QA wave 2 verification report

Revision `67aec2cde68e0737c59d4a6f0eda1f679d74726f` (HEAD). Runs from `services/agent-orchestrator`, CPython 3.12.3, pytest 9.2.0. `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` empty: no production code modified, no test change pending.

## 1. Command → receipt → counts (this revision)

| # | Command | Receipt | Result |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_binding.py tests/test/test_explorer_crawler.py tests/test/test_explorer_element_model.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -q` | `run_call_00_QvIgGLq3RTOGIDpgBcpv2137` | **33 passed / 33** |
| 2 | `python -m pytest tests/browser/test_mcp_binding_adapter.py tests/explorer -q` (6 explicit files: adapter + 5 fixture suites) | `run_call_01_1HIhfMeUBPJmr9L6cUuI8659` | **35 passed / 35** |
| 3 | `python -m pytest tests/acceptance/test_f027_project_lifecycle.py -q` | `run_call_02_40Sr0Day3zaXo94rL4AR0814` | **5 passed / 5** |
| 4 | `pytest tests/test/test_explorer_crawler.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -k "error or har or cycle or upsert or foreign" -q` — negative controls | `run_call_03_kfPHuh26GvIpQgJ3yz3W8445` | **5 passed, 16 deselected** |

`0 pytest.skip`: no summary carries `skipped`, counts sum to collected totals (33, 35, 5, 5), no collection errors. Controls in #4: 500 page → `state=error` (crawler), HAR drift reported (api-capture), cycle detected (flow-graph), double upsert → one row (store), `test_f035_ac5_foreign_keys_reject_orphan_rows_and_write_nothing`.

## 2. Oracle state at this revision

- `test_mcp_binding.py::test_f030_ac2_…` now raises `TimeoutError` from the stub instead of sleeping under a 40 ms deadline; it asserts 3 calls, `attempts == 3`, no respawn (:256-278). Deterministic — the earlier 40 ms/150 ms margin is gone; the adapter's own wall-clock deadline stays graded by `tests/browser/test_mcp_binding_adapter.py`.
- `test_explorer_element_model.py::test_f032_ac4_…` (:228-253) now builds through `_build_with_reload(…, LOGIN, rerendered)`, so the stable locator is earned by re-resolving in the re-rendered snapshot and cross-checked against a direct build of that snapshot — no `stable` granted for lack of a reload.
- `test_explorer_element_model.py` AC-1 keeps `_visible_inputs()` + `EXPECTED_VISIBLE_NAMES`; AC-5 keeps the `type=hidden` / `display:none` absence assertions.
- `test_f027_project_lifecycle.py` compares against the imported `SCHEMA_VERSION` at :152, :153, :186 — no stale ladder literal.

## 3. Coverage

30/30 Must criteria (F-030..F-035, AC-1..AC-5) are declared in `qa/acceptance-map.json`; each mapped node executes green in receipt #1 (33 nodes = 30 mapped + 3 siblings). Fixture level: #2; ladder regression: #3.

## 4. Flaky nodes / not proven

- **F-030 AC-2 — clean this revision, flake history closed.** It failed once at `run_call_00_8iyZ8sJsuXYRRO7uGNnx3160` (31 passed/2 failed, wall-clock stub) and passed alone at `run_call_01_bpBJF9Jn9sqpdbeIFCjz2663`; after the deterministic rewrite it passed in receipts #1 and #2 here, with no repeat.
- Nothing else unproven. BR-5 holds: no change under `app/`.

## 5. Acceptance-map delta

None — no node added, removed or renamed; the reworked oracles keep their `file`/`test_name` pairs, so every map entry still resolves and no seam changed.

## 6. Scope

No test file needed editing this pass; this report is the only file written.
