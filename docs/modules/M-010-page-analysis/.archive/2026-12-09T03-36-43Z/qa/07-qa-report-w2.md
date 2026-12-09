# M-010 page-analysis — QA wave 2 verification report

Revision `1a02fd6033bbd03d01ba6544dfb0b85be60e1b33` (HEAD). Every run from `services/agent-orchestrator`, CPython 3.12.3, pytest 9.2.0. `git status --porcelain -- services/agent-orchestrator/app` empty: no production code modified.

## 1. Command → receipt → counts (current revision)

| # | Command | Receipt | Result |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_binding.py tests/test/test_explorer_crawler.py tests/test/test_explorer_element_model.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -q` | `run_call_00_vJVEDA7pLBUopfqN5cUu1869` | **33 passed / 33** |
| 2 | `python -m pytest tests/browser/test_mcp_binding_adapter.py tests/explorer -q` (6 explicit files: adapter + 5 fixture suites) | `run_call_01_Dmi3XQtS1uc8gB4HFb4M3550` | **35 passed / 35** |
| 3 | `python -m pytest tests/acceptance/test_f027_project_lifecycle.py -q` | `run_call_02_TR4FjlDzTMGKsJOnjeP23858` | **5 passed / 5** |
| 4 | `pytest tests/test/test_explorer_crawler.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -k "error or har or cycle or upsert or foreign" -q` — negative controls | `run_call_03_kdz175JRJmzi2e7bynoI0892` | **5 passed, 16 deselected** |

`0 pytest.skip`: no summary line carries `skipped`, counts sum to collected totals (33, 35, 5, 5), no collection errors. Receipts 1-3 re-executed after the revision move (`fresh`, HEAD 7824aa1c5 → 1a02fd603); the tested files are byte-identical across the move. Controls in #4: 500 page → `state=error` (crawler), HAR drift reported (api-capture), cycle detected (flow-graph), double upsert → one row (store), `test_f035_ac5_foreign_keys_reject_orphan_rows_and_write_nothing`.

## 2. Oracle fixes — still in place, confirmed on disk

- `tests/test/test_explorer_element_model.py`: `_visible_inputs()` (:129) excludes `hidden`, `type=hidden`, `display:none`, `visibility:hidden|collapse`, `aria-hidden in {true,1}` — the AC-5/BR-4 set — and `EXPECTED_VISIBLE_NAMES` (:156) asserts the exact visible name sequence per fixture (`/login` 3, `/register` 5, `/search` 2), used at :169-171. AC-1's count and AC-5's absence assertion can no longer contradict.
- `tests/acceptance/test_f027_project_lifecycle.py`: `migrate(conn) == SCHEMA_VERSION` at :152 and :186, `current_version(conn) == SCHEMA_VERSION` at :153, idempotency at :128-129, docstring :10 — no literal ladder number left.

## 3. Coverage

30/30 Must criteria (F-030..F-035 AC-1..AC-5) are declared in `qa/acceptance-map.json`; every mapped node executes green in receipt #1 (33 nodes = 30 mapped + 3 siblings). Fixture level: #2; ladder regression: #3.

## 4. Not proven / risk

- **F-030 AC-2 — proven, historical flake on record.** `test_f030_ac2_timeout_after_two_retries_raises_typed_error_with_attempts` failed once on the pre-repair baseline revision (`run_call_00_8iyZ8sJsuXYRRO7uGNnx3160`, 31 passed/2 failed, "DID NOT RAISE `McpCallTimeout`") and passed on the same revision in the file-alone run (`run_call_01_bpBJF9Jn9sqpdbeIFCjz2663`, 7/7). It did not repeat at this HEAD (receipt #1). Isolated repro raises `McpCallTimeout(attempts=3)` in 0.156 s → product path correct; margin is 40 ms budget vs 150 ms stub, so it can recur under load. Hardening if it repeats: stub sleep 300 ms or budget 80 ms. Owner: qa-engineer.
- Nothing else unproven. BR-5 holds: no change under `app/`.

## 5. Acceptance-map delta

None — no node added, removed or renamed; the two repairs changed predicates inside existing nodes, so every `file`/`test_name` pair still resolves and no seam changed.

## 6. Scope

No test file needed editing this pass (fixes already committed); this report is the only file written.
