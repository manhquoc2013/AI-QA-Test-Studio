---
module-id: M-032
stage: engineering-qa-engineer-wave-1
agent: engineering-qa-engineer
verdict: Pass
wave: 1
revision: 2
last-updated: 2026-12-23
---
## Summary

Wave-1 oracles realigned to BA lean-spec rev 3, F-108/F-109 briefs, design DR-1/DR-2 and the threat model. Twelve tests cover AC-1..AC-12; 11 are expected-red pre-implementation and AC-12 (generator purity invariant) is green. No test is broken.

- Acceptance map: `docs/modules/M-032-test-suite-assertion/qa/acceptance-map.json` (same 12 test ids)
- F-108 oracles: `services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py`
- F-109 oracles: `services/agent-orchestrator/tests/test/test_m032_assertion_library.py`

## Rework delta (settled contract)

| Contract | Oracle now pins |
|---|---|
| DR-1 run response / empty suite | `POST /suites/{id}/run` → 201 `{campaign_id, project_id, status:"designed", case_count, case_ids, run_ids:[]}`; empty suite → **409** `empty_suite`, 0 campaign (conflict resolved) |
| DR-1 body/membership bounds | >256 KiB declared or chunked body → 413 `payload_too_large` before parse; `case_ids` 1001 → 422 `invalid_request`; atomic all-or-nothing add with valid id first + foreign `C5` last |
| DR-1 responses/errors | `DELETE /suites/{id}` → 200 `{deleted: suite_id}`; membership add/delete/reorder → 200/201 with suite object or `{suite_id, items}`; error detail exactly `{code, message}` (+`field` on 422), no submitted value / foreign id / `Traceback` echo; 401 before any SQL (trace callback) + single gated mount of `suites_router` in `server.py` |
| DR-2 library | `app/generator/assertions.py` with `ASSERTION_RENDERERS[(family, kind)]`, `validate_expected`, `AssertionUnsupportedError` (`assertion_kind_unsupported_for_target`), `AssertionValueError` (`assertion_expected_invalid`, `.kind`, `.family`); regex ≤1024 compile; `_json_path` dunder/depth>16 refuse; family allow-lists (browser `{pytest,playwright,pages,re}`, API `{os,httpx,re}`) |
| DR-2 renderers | Browser kind matrix, `bound_visible` unchanged, `import re` only for regex, hostile escaping; API matrix with `response.status_code == 201`, `response.text` ops, `_json_path(payload, path)` pure walk emitted once, no `eval/exec/getattr/__import__`, `QA_API_BASE_URL` env |
| DR-2 hint grammar | `equals:<text>`, `contains:<text>`, `regex:<pattern>`, `visible:<label>`, `count=<int>`, `status_code=<n>`, `status=<n>`, `json_path=<path> == <value>`; malformed reserved hint keeps its kind; no prefix → legacy `url`/`text`; `classify_then_assertion` present |

## What ran (cwd `services/agent-orchestrator`)

| Command | Exit | Result |
|---|---|---|
| `python -m ruff check app tests` | 0 | `All checks passed!` |
| `test_runner: pytest tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py` | 1 | `1 passed, 11 failed, 12 total` (receipt `run_call_00_4lEVweN8dAHWkp6ItDkJ6018`) |

Failure classification (all pre-implementation, matching settled contract): F-108 routes return 404 `{"detail":"Not Found"}` (no `app/suites` router mounted); AC-7 `AssertionKind` still 5 literals; AC-8/AC-10 `app/generator/assertions.py` missing; AC-9 `assert_no_injected_nodes(..., allowed_imports=...)` not parameterised yet + regex branch absent; AC-11 `classify_then_assertion` missing. AC-12 green: `app/generator` imports no network/DB module.

## AC map state

AC-1..AC-6 `test_ac1..test_ac6` expected-red (no route); AC-7 expected-red (5 kinds); AC-8/AC-10 expected-red (`assertions.py` missing); AC-9 expected-red (node-check keyword + kind branches); AC-11 expected-red (no `classify_then_assertion`); AC-12 green.

## Assumptions and remaining notes

- `assumption:` API assertions ride on `api_op["assertions"]` as a list of `{kind, target, expected}` passed to `render_api_test_file(op)` (design DR-2; overturnable by solution-designer).
- `assumption:` 401 zero-SQL proof uses `set_trace_callback` when the connection wrapper exposes it; if the wrapper hides it, the row-count/receipt oracle still applies.
- `gap:` AC-4 "case deleted after being added to suite" remains unreachable via FK cascade (`suite_cases.case_id → test_cases.id` cascade removes the membership), so run proceeds with remaining cases; recorded for designer if a distinct input path is intended.
- `deferred:` Existing M-011/M-002 pin suites and the full project gate belong to the wave-2 test seat.
- Evidence: receipt `run_call_00_4lEVweN8dAHWkp6ItDkJ6018`; lint exit 0 (`All checks passed!`).
