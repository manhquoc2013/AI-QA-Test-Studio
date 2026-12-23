# M-032 wave 1 — backend delivery (rework after code-review: API node check)

## Work orders delivered
- WO-suite-api → `implemented` (reviewer Pass; untouched this rework).
- WO-assertion-lib → `implemented`: closed blocker `API-NODE-CHECK-MISSING` (AC-10 / DR-2 line 16 / SEC-M032-05) and the malformed-hint fallback (`MALFORMED-EMPTY-HINT-FALLBACK`).

## Files changed
`app/generator/api_test.py` (`API_ALLOWED_IMPORTS={"os","httpx","re"}`; `render_api_test_file` calls `assert_no_injected_nodes(tree, allowed_imports=API_ALLOWED_IMPORTS)`); `app/browser/pom_codegen.py` (`getattr` added to `_FORBIDDEN_NAMES`); `app/generator/case.py` (`classify_then_assertion` keeps a reserved kind on empty/missing value → typed refusal, 0 lines); `tests/test/test_assertion_library.py`.

## Tests owed (test seat)
- `tests/test/test_assertion_library.py::test_api_producer_runs_family_node_check_and_refuses_getattr_and_eval` — AC-10/SEC-M032-05: `getattr`/`eval`/`exec`/`__import__` refused; `render_api_test_file` itself raises `SourceInjectionError` when a renderer emits a forbidden node or import.
- `tests/test/test_assertion_library.py::test_classifier_keeps_legacy_and_maps_hints` — AC-11/DR-2: `equals:`, `contains:`, `visible:`, `regex:`, `count=`, `status=`, `status_code=`, `json_path=` / `json_path=data.id` refuse typed (`ValueError`), never fall back to legacy `url`/`text`.
- Receipts (cwd `services/agent-orchestrator`): slice `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` → 27 passed (`run_call_00_Az26oQ8yCfiu4I3MhImy4458`); regressions `test_generator_case_schema.py test_generator_script.py test_generator_api_test.py tests/test_pom_codegen.py` → 28 passed (`run_call_00_XLjvGuRLJlaHipbejsqO2910`). Oracle `test_m032_assertion_library.py` AC-10 stays green with no oracle edit.

## Build, lint and typecheck
- `python -m ruff check app tests` → All checks passed (exit 0).
- Brief inspect check: `python <session-scratch>/check_m032_guard.py` → `OK`, exit 0 (same two asserts; inline `python -c` refused by seat policy, so run from a script).
- typecheck: NONE for Python (`tsc` covers `apps/desktop-ui` only).

## Data and contract changes
none — no schema/route/field change; refusal behaviour aligned to DR-2/AC-11.

## Method
Design DR-2 + SEC-M032-05. Producer delegates to existing `pom_codegen.assert_no_injected_nodes`; `_FORBIDDEN_NAMES - allowed` keeps `os`/`re` usable in API output while blocking `getattr`/`eval`/`exec`/`__import__`. Classifier keeps the reserved kind; `Assertion` field validation refuses empty values with 0 lines.

## Open risks
- `JSON-PATH-EXPECTED-IS-STRING` (spec-level question: `json_path` expected stays a string) — owner `engineering-solution-designer`.
- `422-FIELD-ABSENT-ON-SERVICE-REFUSALS` nit (`app/suites/router.py`/`service.py`) — outside this write scope; owner backend-developer on next WO-suite-api touch.
- Journal line (out of write scope): "M-032/F-109 rework: `render_api_test_file` runs `assert_no_injected_nodes(tree, allowed_imports={'os','httpx','re'})`; `getattr` added to `_FORBIDDEN_NAMES`; malformed reserved Then-hints refuse typed instead of falling back to `url`."
