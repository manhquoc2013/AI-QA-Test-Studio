# M-032 wave 1 — backend delivery (rework 2: finding closure)

## Work orders delivered
- WO-suite-api → `implemented`: closed `422-FIELD-ABSENT-ON-SERVICE-REFUSALS` and the SEC-M032-05 401-membership-route gap.
- WO-assertion-lib → `implemented` (closed at `dd628afed`, re-verified on disk): `API_NODE_CHECK_MISSING` + `MALFORMED-EMPTY-HINT-FALLBACK` stay closed.

## Files changed
`app/suites/router.py:48-53` (`_refusal` adds static `field` on 422); `app/suites/service.py:24-78` (`SuiteError.field=""`; `InvalidRequestError.field="body"`; `CaseNotInProjectError`/`MembershipMismatchError.field="case_ids"`); `tests/test/test_suites_api.py` (`_typed` requires non-blank `field` on 422, pins `case_ids`, 401-before-SQL probe covers POST/PUT/DELETE membership routes).

## Finding disposition
- `API_NODE_CHECK_MISSING` — closed: `render_api_test_file` calls `assert_no_injected_nodes(tree, allowed_imports=API_ALLOWED_IMPORTS)` (`app/generator/api_test.py:151`), `getattr` in `_FORBIDDEN_NAMES` (`app/browser/pom_codegen.py:29`), producer test `tests/test/test_assertion_library.py:163`.
- `MALFORMED-EMPTY-HINT-FALLBACK` — closed at `app/generator/case.py:104-124`; reserved prefixes keep their kind and refuse typed.
- `422-FIELD-ABSENT-ON-SERVICE-REFUSALS` — fixed: 422 details are `{code,message,field}`; non-422 stays `{code,message}`; oracle `_assert_typed_in` accepts the shape.
- SEC-M032-05 untested edge — fixed: 401-before-SQL probe now covers all 8 `/suites*` routes, 0 SQL statements.
- `MALFORMED-HINT-ABORTS-CASE-SET` (reviewer suggestion, `app/generator/case.py`, outside write scope, oracle AC-11 accepts `ValidationError`) — left non-blocking.
- `JSON-PATH-EXPECTED-IS-STRING` — spec decision, owner `engineering-solution-designer`; NFR-5 p95 probe 5.81 ms (QA wave-2), owner `qa-engineer`.

## Tests owed / receipts (cwd `services/agent-orchestrator`)
- `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` → 27 passed, exit 0 (`run_call_00_zj7N7HIHEMIMtW1NpzTU3749`).
- `pytest tests/test/test_suites_api.py -q` → 5 passed, exit 0 (`run_call_01_ldID4799acy4MDVTFRQ98558`).

## Build, lint and typecheck
- `python -m ruff check app tests` → `All checks passed!`, exit 0. `python scripts/check_layers.py` (repo root) → `OK — 235 file(s) scanned, imports clean`, exit 0.
- typecheck: NONE for Python.

## Data and contract changes
none — additive static `field` on 422 per DR-1 line 28; rollback = revert `_refusal` field emission.

## Method
DR-1 line 28 ("422 adds `field`", static vocabulary, never submitted input): router reads the field hint from the typed `SuiteError` class and emits it only for 422.

## Open risks
- `MALFORMED-HINT-ABORTS-CASE-SET` suggestion — outside this write scope; owner backend-developer on next WO-assertion-lib touch.
- `JSON-PATH-EXPECTED-IS-STRING` — owner `engineering-solution-designer`; NFR-5 timing pin — owner `qa-engineer`.
