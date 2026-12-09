# M-010 page-analysis — QA wave 2 verification report (rework 1)

Revision `67aec2cde68e0737c59d4a6f0eda1f679d74726f`. Runs from `services/agent-orchestrator`, CPython 3.12.3, pytest 9.2.0. `git diff --stat -- services/agent-orchestrator/app` empty: no production code modified.

## 1. Findings from the evidence audit — what changed and why

**M1 / UNRECORDED_EVIDENCE — resolved.** No M-010 command was declared, so `ai-kit-gate` could not run or record it. I declared the M-010 suite through the gate's own API (`ai-kit-gate --declare white_box …`, which validates exact test files and writes `docs/intel/_gates.json`), then ran each declaration through `ai-kit-gate --scope white_box --command "<declared>"`. Result: `docs/modules/M-010-page-analysis/_evidence.json` plus the six per-feature files now exist and carry these entries (each with `input_revision`):

| Declared command | Gate timestamp | pass / fail / skip |
|---|---|---|
| `pytest …/tests/test/test_mcp_binding.py …/test_explorer_crawler.py …/test_explorer_element_model.py …/test_explorer_api_capture.py …/test_explorer_flow_graph.py …/test_explorer_site_model_store.py …/tests/browser/test_mcp_binding_adapter.py` (superset of the six-file command) | 2026-12-09T03:51:04Z | **41 / 0 / 0**, exit 0 |
| `pytest …/tests/explorer/test_api_capture_har.py …/test_crawler_fixture.py …/test_element_form_fixture.py …/test_flow_graph_samples.py …/test_site_model_store.py` | 2026-12-09T03:51:18Z | **27 / 0 / 0**, exit 0 |
| `pytest …/tests/acceptance/test_f027_project_lifecycle.py` | 2026-12-09T03:51:25Z | **5 / 0 / 0**, exit 0 |

`_gates.json` is modified in the working tree and must ride the next candidate commit (written by the gate tool, not hand-edited).

**C7 (F-032 AC-4 only partially discriminating) — resolved.** AC-4 now carries a negative control in `tests/test/test_explorer_element_model.py`: a reload snapshot in which the field has disappeared must leave every locator of that element `stable: false`, so an implementation that ignores `reload_nodes` can no longer pass. Green in the gate run above (41 passed) and in `run_call_00_mEjZBLhGTHapBIPmNfRX9775` (33/33) after the edit.

**C8 (wording) — corrected.** The suite's 33 rows are 30 AC ids with three doubled: `F-030-AC-4`, `F-030-AC-5`, `F-033-AC-1` each map two nodes (`acceptance-map.json:5-8,19-20`), not "3 unmapped siblings".

**C1-C6, C10, C11 — unchanged:** the four counts are corroborated by the auditor and now by the gate's own runs; the F-030 AC-2 deterministic `TimeoutError` stub and the `SCHEMA_VERSION` comparisons are still in place.

## 2. Residual — half certification blocked outside this module

The recorded full white-box run (`_evidence.json`, 03:47:35Z, `partial: true`) is red on **another module's** target, not on M-010: `cargo test -p qa-supervisor --test supervisor_lifecycle` → exit 101, 4 passed / 2 failed (`drop_leaves_no_orphan_process`, `timeout_kills_tree_including_grandchild`). All eleven M-010/pytest entries in that same run are `ok: true`. So `white_box` is `false` for M-010 without any M-010 test failing. Owner: M-007 (qa-supervisor) — fix the two lifecycle tests or register that target as the owner's expected-red. My own `--scope white_box` attempt also exceeded this seat's 120 s tool window, which is why the recorded half is `partial`.

## 3. Coverage and map delta

30/30 Must criteria (F-030..F-035 AC-1..AC-5) execute green in the gate's 41-passed entry. Acceptance-map delta: **none** — the AC-4 negative control lives inside the existing node, no node added, removed or renamed, no seam changed.

## 4. Scope

Only `services/agent-orchestrator/tests/test/test_explorer_element_model.py` (AC-4 negative control) and this report were written by me; `docs/intel/_gates.json` was written by `ai-kit-gate --declare`. No change under `services/agent-orchestrator/app/`.
