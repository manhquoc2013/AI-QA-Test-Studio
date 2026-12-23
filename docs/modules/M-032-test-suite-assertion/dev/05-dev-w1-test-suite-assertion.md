# M-032 wave 1 — backend delivery (F-108 TestSuite API, F-109 assertion library)

## Work orders delivered
- WO-suite-api → `implemented`: `app/suites/{__init__,service,router}.py` NEW; additive `Repository.add_suite_cases` + typed refusals; mounted once in `app/api/server.py` under `_require_settings_token`.
- WO-assertion-lib → `implemented`: `app/generator/assertions.py` NEW (`ASSERTION_RENDERERS[(family,kind)]`, `validate_expected`, typed refusals, 11 kinds); `pom_codegen`/`api_test`/`case.py` delegate to it.

## Files changed
`app/suites/{__init__,service,router}.py` (NEW); `app/repository/repository.py`; `app/api/server.py`; `app/generator/assertions.py` (NEW); `app/generator/{api_test,case}.py`; `app/browser/pom_codegen.py`; `app/schemas/test_artifact.py`; `tests/test/test_suites_api.py` (NEW); `tests/test/test_assertion_library.py` (NEW).

## Tests owed (test seat)
- `tests/test/test_suites_api.py` — AC-1..AC-6 guards (static refusals, 413 before parse, 401-before-SQL, atomic batch membership, 409 `empty_suite`).
- `tests/test/test_assertion_library.py` — AC-7..AC-12 guards (11 kinds, both matrices, typed refusals/0 lines, classifier hints, family node check).
- Receipt `run_call_01_xUorIAtQOPd8PkwyBkz08608`: both files 14 passed. QA oracles: suite 11/12, assertion 8/8 (`run_call_01_cwgrVB4lCl0B0xbDQcWw3177`).
- Regression `run_call_00_3p2kMrge7ZwK02L7XH9m7421` (generator x3, `tests/test_pom_codegen.py`, suite_storage, suite_migration_v10): 44 passed; `test_browser_coder.py` + `test_review_*`: 24 passed.

## Build, lint and typecheck
- `python -m ruff check app tests` (services/agent-orchestrator): All checks passed (exit 0).
- `python scripts/check_layers.py`: OK — 225 files, imports clean (exit 0).
- typecheck: NONE for Python here (`tsc` covers `apps/desktop-ui` only).
- Re-verification on HEAD (post-QA oracle fix `c2d9b1c8c`): ruff exit 0; `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py` → 26 passed (`run_call_01_TcnQAFdHxbyrCjIKeCbW5739`); `python scripts/check_layers.py` exit 0 (229 files). No code change needed.

## Data and contract changes
Additive only: `add_suite_cases` (`*_tx` on the single-writer queue) + `SuiteNotFoundError`/`SuiteCaseAlreadyMemberError`/`SuiteCaseNotInProjectError`/`is_unique_conflict`; existing suite methods keep F-106 contracts. No schema migration. Rollback: unmount `suites_router`, delete `app/suites/`, revert additive repository block; rows written remain readable by existing repository methods.

## Method
Design DR-1/DR-2. Rejected: new tables (forces a schema step); SQL inside `app/suites` (AC-6 AST scan); module-level `app.generator` import in `pom_codegen` (cycle via `app/generator/__init__.py` → lazy import inside functions). Caps: 256 KiB body, 1000 case ids, 200/2000 name/description, 16 KiB `criteria_json`, regex ≤1024, json_path depth ≤16.

## Open risks
- Resolved by qa-engineer (`c2d9b1c8c`): `test_m032_suite_entity_api.py::test_ac5_token_gate_and_payload_bounds` now sends ASCII `"Bearer invalid-token"`; oracle 12/12 green.
- WO verify names `tests/test/test_pom_codegen.py`; the real file is `tests/test_pom_codegen.py` (ran that).
