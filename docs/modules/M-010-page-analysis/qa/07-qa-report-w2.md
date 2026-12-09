# M-010 page-analysis — QA wave 2 verification report

Revision `3e1b4704481dffff4dd15f60d529052ce36b3232` (HEAD), cwd `services/agent-orchestrator`, CPython 3.12.3 / pytest 9.2.0. `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` empty: no production code modified, no test change pending. Only delta since last certification: the F-030 AC-3 oracle repair in `tests/browser/test_mcp_binding_adapter.py` (7 lines).

## 1. Command → receipt → counts

| # | Command | Receipt | Result | Skips |
|---|---|---|---|---|
| 1 | `pytest tests/test/test_mcp_binding.py tests/test/test_explorer_crawler.py tests/test/test_explorer_element_model.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -q` | `run_call_00_R5zB1jDCjKi0rLlRyr3B8323` | exit 0 — 33 passed / 33 (3.94 s) | 0 |
| 2 | `pytest tests/browser/test_mcp_binding_adapter.py tests/explorer/test_crawler_fixture.py tests/explorer/test_element_form_fixture.py tests/explorer/test_api_capture_har.py tests/explorer/test_flow_graph_samples.py tests/explorer/test_site_model_store.py -q` | `run_call_00_fJhOavLJojzB9rmYknj71641` | exit 0 — 35 passed / 35 (4.04 s) | 0 |
| 3 | `pytest tests/acceptance/test_f027_project_lifecycle.py -q` | `run_call_01_1OFpY6yKcg6nfAaRLNI70807` | exit 0 — 5 passed / 5 (0.31 s) | 0 |
| 4 | `pytest tests/test/test_explorer_crawler.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py -k "error or har or cycle or upsert or foreign" -q` | `run_call_00_GwcIiZkSirRVIEiQ6Lzb9613` | exit 0 — 5 passed, 16 deselected / 21 | 0 |

Zero skips: each run reports `passed == total` (1–3) or `passed + deselected == collected` (4), with no `skipped`, `xfail` or `error` line. All four were executed fresh in this pass by this seat; none is another session's reused run.

## 2. F-030 AC-3 oracle repair (only delta)

`test_f030_ac3_a_hung_tool_times_out_after_three_attempts` (lines 105–120): `attempts == 3` kept (the AC) and `elapsed < 5.0` kept; `runner.calls == 3` → `<= 3` with the reason pinned — the stdio stub locks before counting and the hung worker holds that lock 30 s, so a deadline-aborted retry may not record a delivered call (observed 2), while each attempt respawns the aborted provider (observed spawns 3). Green in receipt #2 (35/35), alongside `DEFAULT_TIMEOUT_MS == 5000` / `DEFAULT_MAX_RETRIES == 2`.

`risk:` `calls <= 3` no longer independently proves per-attempt delivery; `attempts == 3` and `elapsed < 5 s` carry that. Owner of any strengthening: qa-engineer (count before locking restores a strict equality without a wall-clock margin).

## 3. Must-AC coverage — 30/30

6 features × 5 Must ACs. The acceptance map carries 33 rows over those 30 (F-030 AC-4/AC-5 and F-033 AC-1 have two nodes) — exactly the 33 tests receipt #1 executed.

| Feature | ACs | Map rows | File (receipt #1) | Result |
|---|---|---|---|---|
| F-030 | 1–5 | 7 | `tests/test/test_mcp_binding.py` | passed |
| F-031 | 1–5 | 5 | `tests/test/test_explorer_crawler.py` | passed |
| F-032 | 1–5 | 5 | `tests/test/test_explorer_element_model.py` | passed |
| F-033 | 1–5 | 6 | `tests/test/test_explorer_api_capture.py` | passed |
| F-034 | 1–5 | 5 | `tests/test/test_explorer_flow_graph.py` | passed |
| F-035 | 1–5 | 5 | `tests/test/test_explorer_site_model_store.py` | passed |

Receipt #2 is the second oracle per AC against real fixture servers and the stdio stub: 35/35. Receipt #3: upstream F-027 project-lifecycle acceptance suite 5/5 — the F-035 `v2` migration did not regress it.
Negative controls (receipt #4): 5 selected / 16 deselected — `…_http_500_page_stays_inventory_state_error…`, `…_captured_operations_equal_the_har_operation_set`, `…_missing_operation_is_reported_as_har_drift`, `…_a_to_b_to_a_cycle_is_reported…`, `test_f035_ac5_foreign_keys_reject_orphan_rows_and_write_nothing`. `upsert` matches no id in these four files (kept verbatim from the brief). All 5 green.

## 4. Acceptance-map delta, scope, verdict

- **Delta: none** — `qa/acceptance-map.json` unchanged at `3e1b47044`; the repaired AC-3 node keeps its name; no row added, removed or renamed, so every entry resolves to an executed test.
- **Scope** — wrote only `docs/modules/M-010-page-analysis/qa/07-qa-report-w2.md`; no change under `app/` or `tests/` (BR-5 holds).
- **Pass** — revision `3e1b47044`: 33/33, 35/35, 5/5 and 5/5 green with zero skips; 30/30 Must ACs mapped and executed.
