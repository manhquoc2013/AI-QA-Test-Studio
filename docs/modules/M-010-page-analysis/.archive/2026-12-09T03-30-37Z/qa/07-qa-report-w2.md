# M-010 page-analysis — QA wave 2 verification report

Revision `7824aa1c53485c6e67b012276a7a351e55d3e613`. All runs from `services/agent-orchestrator`, CPython 3.12.3, pytest 9.2.0 (`pytest` and `python -m pytest` = same interpreter). No production file touched.

## 1. Command → receipt → counts

| # | Command | Receipt | Result |
|---|---|---|---|
| 1 | `pytest tests/test/test_mcp_binding.py tests/test/test_explorer_crawler.py tests/test/test_explorer_element_model.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -q` — pre-repair baseline | `run_call_00_8iyZ8sJsuXYRRO7uGNnx3160` | 31 passed, 2 failed / 33 |
| 2 | `pytest tests/test/test_mcp_binding.py -q` — isolate F-030 AC-2 | `run_call_01_bpBJF9Jn9sqpdbeIFCjz2663` | 7 passed / 7 |
| 3 | Same six files as #1, **after repair** | `run_call_00_VUxd5fe5tvcyBmSFMhaJ6401` | **33 passed / 33** |
| 4 | `pytest tests/browser/test_mcp_binding_adapter.py tests/explorer/test_api_capture_har.py tests/explorer/test_crawler_fixture.py tests/explorer/test_element_form_fixture.py tests/explorer/test_flow_graph_samples.py tests/explorer/test_site_model_store.py -q` | `run_call_01_2iphy65IVRRsOAunYXQb1644` | **35 passed / 35** |
| 5 | `pytest tests/acceptance/test_f027_project_lifecycle.py -q` | `run_call_02_eK9IZAVJXeb1arBUmTYq1216` | **5 passed / 5** |
| 6 | `pytest tests/test/test_explorer_crawler.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -k "error or har or cycle or upsert or foreign" -v` — negative controls | `run_call_00_LbYR5ISCPAzlJthqNPMm8311` | **5 passed, 16 deselected** |

`0 pytest.skip` in every run: no `skipped` in any summary, counts sum to collected totals, no collection errors. Controls in #6: 500 page → `state=error` (crawler), HAR drift reported (api-capture), cycle detected (flow-graph), double upsert → one row (store), `test_f035_ac5_foreign_keys_reject_orphan_rows_and_write_nothing`.

## 2. Oracle diffs (test defects; code follows AC-5/BR-2)

**`tests/test/test_explorer_element_model.py` (F-032 AC-1).** Before: expected-visible = `hidden is False and role in INTERACTIVE_ROLES`, which counted r7 (`hidden=False`, `display="none"`) as visible while AC-5 (:212) requires "Bí mật" absent — self-contradictory, satisfiable only by violating AC-5. After: one spec-derived `_visible_inputs()` excluding `hidden`, `type=hidden`, `display:none`, `visibility:hidden|collapse`, `aria-hidden in {true,1}` (the five AC-5/BR-4 exclusions, matching `app/explorer/element_model.py::_is_hidden`), **plus** an independent hand-derived `EXPECTED_VISIBLE_NAMES` per fixture (`/login` 3, `/register` 5, `/search` 2) so the count no longer rests on a re-implementation alone.

**`tests/acceptance/test_f027_project_lifecycle.py` (F-027).** Before :150-151: `migrate(conn) == SCHEMA_VERSION == 1`, `current_version(conn) == 1` — stale once M-010's `_v2_site_model` made `SCHEMA_VERSION == 2` (`app/storage/migrations.py:25`, `_LADDER` :158-161). A third stale pin at :184 (`migrate(conn) == 1`) was unreachable because the test aborted at :150; repaired in the same pass. After: both compare against the already-imported `SCHEMA_VERSION`; docstring now says "walks the ladder from v0 to `SCHEMA_VERSION`". The test still proves v0→ladder head, `task_steps` columns, CASCADE and FK behaviour, and survives the next ladder step.

## 3. Coverage

30/30 Must criteria (F-030..F-035, AC-1..AC-5) are declared in `qa/acceptance-map.json` and each mapped node executes green in receipt #3 (33 nodes = 30 mapped + 3 siblings). Fixture level: #4; ladder regression: #5.

## 4. Not proven / risk

- **F-030 AC-2 — proven, one red on record.** Receipt #1 shows `test_f030_ac2_timeout_after_two_retries_raises_typed_error_with_attempts` failing ("DID NOT RAISE `McpCallTimeout`") in the six-file run on this revision; #2 (file alone) and #3 (same command post-repair) pass. Isolated repro of the same call (40 ms budget, 150 ms stub) raises `McpCallTimeout(attempts=3)` in 0.156 s → product path correct; classified **flaky-suspected oracle**, differing input is test selection only (timing margin). Harden on next touch: stub sleep 300 ms or budget 80 ms. Owner: qa-engineer.
- Nothing else unproven. BR-5 holds: the two test files are the only working-tree modifications.

## 5. Acceptance-map delta

None — no node added, removed or renamed; both repairs are predicate changes inside existing nodes, so every `file`/`test_name` pair still resolves and no seam changed.

## 6. Scope

Edited only the two test files above; this report is the only document written; `services/agent-orchestrator/app/**` byte-identical to the validated revision.
