---
feature-id: F-108 / F-109 (M-032)
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- Validation revision `1159ff4fdd1ce4e9ac4498d7e6b2d9b3373b1407`; current HEAD `b637aa9d833bc940e9562fb799afd31e94c67a29` (docs-only QA re-cert commit) is identical on code (`git diff --stat 1159ff4fd HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/src apps/desktop-ui/tests scripts` is empty, exit 0). Every reviewed M-032 path is byte-identical to `27d8c999e` (`git diff --quiet 27d8c999e HEAD -- <app/test paths>` exits 0), i.e. unchanged since the prior review Pass on `9ec371158`.
- Reviewer scoped checks at HEAD: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → All checks passed, exit 0; `python scripts/check_layers.py` → `check_layers: OK — 235 file(s) scanned, imports clean`, exit 0. Pytest is outside this seat's shell grants.
- Upstream receipts: QA wave-2 `qa/07-qa-report-w2.md` on `8161a8907` (code-identical to `1159ff4fd`) — 27/27 exact M-032 tests, 44/44 white-box scope regression, 15/15 UI consumers, ruff + check_layers exit 0; `_evidence.json` white-box 27 + 44 pass with 0 fail/skip; AC coverage 12/12 matching `qa/acceptance-map.json`.
## Scope inspected
No new code delta since prior Pass; re-confirmed `app/suites/router.py` (full), `app/suites/service.py` (full), `app/generator/assertions.py` (full), `app/generator/case.py`, `app/generator/api_test.py`, `app/browser/pom_codegen.py`, `app/repository/repository.py:1801-1888`, `app/api/server.py:88,541`, `app/schemas/test_artifact.py`, `app/storage/migrations.py:39` (`SCHEMA_VERSION = 10` unchanged), and all four M-032 test files. Production reach: tests import and call production (`app.api.server.create_app`, `app.generator.*`, `app.browser.pom_codegen`); router mounted once behind `_require_settings_token` (`server.py:541`). No sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| `CLOSED API-NODE-CHECK-MISSING` | — (was high × possible) | `app/generator/api_test.py:22,37,150-151`; `app/browser/pom_codegen.py:22-34,291` | API renderer now runs the family node check and refuses `getattr`. | `assert_no_injected_nodes(tree, allowed_imports=API_ALLOWED_IMPORTS)` with `{os,httpx,re}`; `getattr` in `_FORBIDDEN_NAMES`; `test_assertion_library.py:163-195` asserts `SourceInjectionError`. | none | closed |
| `CLOSED MALFORMED-EMPTY-HINT-FALLBACK` | — (was medium × possible) | `app/generator/case.py:104-124` | Reserved prefix with empty value keeps its kind and refuses typed instead of legacy `url`. | `case.py:109,116-124` return reserved kind; `test_assertion_library.py:247-264` pins 11 malformed forms as `ValueError`. | none | closed |
| `CLOSED 422-FIELD-ABSENT-ON-SERVICE-REFUSALS` | — (was low × likely) | `app/suites/router.py:48-52`; `app/suites/service.py:26-27,37,73,79` | Service-raised 422s emit a static `field`; no submitted value echoed. | `test_suites_api.py:78-81,219,252` requires exact `{code,message,field}`. | none | closed |
| `CLOSED 401-MEMBERSHIP-ROUTES-UNTESTED` | — (was medium × possible) | `tests/test/test_suites_api.py:324-360` | 401-before-SQL probed on all 8 `/suites*` routes including POST/PUT/DELETE membership. | `traced == []` and row count unchanged; SEC-M032-01 closed. | none | closed |
| `MALFORMED-HINT-ABORTS-CASE-SET` (suggestion) | medium × rare | `app/generator/case.py:109,116-124,246-248` | One malformed Then step raises `ValidationError` out of `generate_cases`, aborting the case set. | Oracle AC-11 accepts `ValidationError` (`test_m032_assertion_library.py:547-555`); contract-conform, pre-existing. | Catch and append `CaseRejection(code="invalid_assertion")`. | backend-developer |
| `JSON-PATH-EXPECTED-IS-STRING` (question, carried) | medium × rare | `app/generator/case.py:115`; `app/generator/assertions.py:281-283` | `json_path=data.id == 42` renders `== '42'`; JSON integer/bool/null never equals the string. | Matches DR-2 line 37 and oracle pin `test_m032_assertion_library.py:415-416` — spec-level, not a dev deviation. | Decide at design: `json.loads` with string fallback, or document string-only. | engineering-solution-designer |
## Verdict
Pass on revision `1159ff4fd` (current HEAD `b637aa9d8` code-identical) — **WO-suite-api: Pass** (409 `empty_suite` with 0 campaigns; run 201 `{campaign_id, project_id, status:"designed", case_count, case_ids, run_ids: []}` in `order_no` order via `CampaignService.design`; bounded body 413 before parse; atomic in-tx ownership append/reorder; single gated mount `server.py:541`; every 422 carries static `field`). **WO-assertion-lib: Pass** (11-value `AssertionKind`, single `ASSERTION_RENDERERS` matrix, DR-2 hint grammar incl. malformed refusal, `repr` escaping, API+browser family node checks, `getattr` forbidden, pure `_json_path`, byte-identical legacy delegation). Residual items are non-blocking; QA acceptance and release join on this revision.
## Untested edges
- NFR-5 p95 exists only as a QA wave-2 scratch probe, not a pinned test (owner qa-engineer).
- Full `pytest` suite is not executable from this seat's shell grants; exact-file and QA wave-2/evidence-auditor receipts cover the reviewed delta, and broader acceptance stays with QA/release.
