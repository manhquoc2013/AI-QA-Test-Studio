---
feature-id: M-032
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-23
---
# Security Review — M-032 Test Suite & Assertion Library (re-certification)

## Scope
**Candidate.** Current HEAD `722fbdc87661da06d87499f7736a382c43f9b7c0` (`refs/heads/main`); reviewed product/test bytes are identical to the evidence-auditor's executed revision `4370f99ecfa2ecfb0159feb27a179fe70824d4ca` — walkthrough of `4370f99ec..HEAD` touches only `app/learning/{guidance,hooks}.py` and `tests/test/test_learning_recurrent_slice.py` (and, after `bf0390887`, docs/ only), no M-032 path. Evidence-auditor re-run on `4370f99ec`: `white_box` gate exit 0, `measured: true`, `gateFindings: []`, cmd1 27 pass / cmd2 44 pass (fresh 08:04:37Z and 08:07:15Z). Inputs: `security/03-threat-model.md` (SEC-M032-01..07), `design/00-design-plan.md` (DR-1/DR-2), `dev/05-dev-w1-test-suite-assertion.md`, `evidence-audit/09-evidence-audit-report.md` (C6 byte-identity, C7 reproduced).
**Surface / checklist.** OWASP ASVS 5.0 **Level 2** (local loopback-token operator, persisted suite data, executed generated code): V2, V4, V6, V8, V12, V13, V16; Top 10:2025 A01/A02/A03/A04/A08/A09 coverage check. Model surface: OWASP GenAI LLM Top 10 2026 (genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) — LLM05/LLM06 only (assertion text as untrusted input into deterministic renderers; no LLM sink).
**Boundaries traced.** TB-1 operator → `/suites*` → `_require_settings_token` → bounded parser → `SuiteService` → repository; TB-2 body ids → `_add_suite_cases_tx` single `write_tx`; TB-3 assertion fields → `assertions.py` → `generate_test_file`/`render_api_test_file` AST node check → pytest; TB-4 errors → responses. **Out of scope.** F-106 schema, F-121 UI rendering, M-012/M-013 runner + timeout (SEC-M032-06 residual), M-011 pom escaping, token transport. No new dependency (supply-chain: `re` stdlib; no advisory feed held; git-history secret scan not run — no shell). No canonical intel listed ⇒ intel-drift N/A. Confidence **medium** (source read; nothing executed by this seat; executed test receipts are the evidence-auditor's).

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 vector and severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| — | — | No open Critical/High/Medium finding on candidate `bf0390887`. All seven SEC-M032 items closed (table below). | — | — | — | — |

Residual risks (accepted, not blockers): (1) `regex` backtracking at pytest run time — bounded only by 1024-char cap + compile-at-render refusal (`assertions.py:102-109`); needs M-013 per-test timeout. (2) Unexpected non-`SuiteError` exception in a route (e.g. SQLite I/O) falls through to Starlette's default 500 `Internal Server Error` with no `str(exc)`/traceback (`server.py` sets no `debug=True`).

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `str(exc)` / submitted value echoed in a refusal | Router emits only static `SuiteError.message` strings; every class in `service.py` has a literal message and the router builds `{code, message[, field]}` from attributes, never `str(exc)`; oracle asserts `Traceback` and `Sensitive-Name-Value` absent | `app/suites/router.py:41-52`; `app/suites/service.py:21-79`; `tests/test/test_m032_suite_entity_api.py:616-633,659-665` |
| `_json_path` attribute/dynamic access via path or payload keys | Path validated at render: ≤256 chars, ≤16 dot segments, per-segment charset, any `__` refused; helper is a pure dict/list walk with `isinstance` guards, no `eval`/`getattr` | `app/generator/assertions.py:79-88,110-118,281-288,368-389` |
| Browser assertion escaping for all 7 kinds | Every `expected`/`target` passes through `repr`/`string_literal`; `count`/`status` coerce to `int`; module re-parsed and node-checked after render | `app/generator/assertions.py:232-257,335-343`; `app/browser/pom_codegen.py:238-239,269-271` |
| `re` import widens browser vocabulary | `re` is stdlib, no I/O; `import re` emitted only when a `regex` assertion is present; browser allow-list `{pytest,playwright,pages,re}` and API `{os,httpx,re}` parameterised | `app/browser/pom_codegen.py:21,274-287`; `app/generator/assertions.py:356-359`; `app/generator/api_test.py:37,151` |
| `POST /suites/{id}/run` spawns a runner | `run_suite` calls `CampaignService.design` only and returns `status:"designed"` with empty `run_ids` | `app/suites/service.py:207-225` |
| `DELETE /suites/{id}` cascading into cases | FK cascade limited to `suite_cases.suite_id`; AC-2 oracle asserts `test_cases` untouched | `app/repository/repository.py:1727-1745`; `test_m032_suite_entity_api.py` AC-2 |

## Must-fix items
| ID | Owner | Closure oracle | Status on `bf0390887` (bytes = `4370f99ec`) |
|---|---|---|---|
| SEC-M032-01 | backend-dev | 401 + `WWW-Authenticate: Bearer`, zero SQL on anonymous; single mount with gate | **CLOSED** — one `app.include_router(suites_router, dependencies=[Depends(_require_settings_token)])` at `app/api/server.py:541` (import `:88`, read directly); oracles: all 8 `/suites*` routes with empty and wrong bearer ⇒ 401, `traced == []`, row count unchanged (`test_suites_api.py:324-360`), plus `test_m032_suite_entity_api.py:566-598` |
| SEC-M032-02 | backend-dev | 413 `payload_too_large` before parse (declared/streamed); `case_ids` ≤1000; caps at/over boundary 422, 0 rows | **CLOSED** — `MAX_BODY_BYTES` 256 KiB + `_read_body` bounded `request.stream()` (`app/suites/router.py:19,65-97`); `MAX_CASE_IDS=1000` (`:20,155-169`); name 200 / description 2000 / criteria 16 KiB on `json.dumps` (`:21-23,105-134`); oracle `test_m032_suite_entity_api.py:600-657` |
| SEC-M032-03 | backend-dev | valid + foreign/unknown id ⇒ typed refusal, 0 rows, check inside single `write_tx` | **CLOSED** — `_add_suite_cases_tx` resolves suite project and every case's story project inside one transaction, raises typed errors and rolls back (`app/repository/repository.py:1801-1872`); `SuiteService.add_cases` maps to typed 404/409/422 (`app/suites/service.py:167-182`); oracle `test_m032_suite_entity_api.py:340-388` |
| SEC-M032-04 | backend-dev | hostile expected/target/pattern stays literal; AST clean; regex >1024 or bad refused | **CLOSED** — browser renderers use `{expected!r}`/`{target!r}`/`int()` (`app/generator/assertions.py:232-257,342`); `pom_codegen.generate_test_file` parses + `assert_no_injected_nodes` (`app/browser/pom_codegen.py:238-239`); allow-list `:21`, node check `:274-297`; oracle `test_m032_assertion_library.py` AC-9 |
| SEC-M032-05 | backend-dev | API output node-checked with `{os,httpx,re}`; `_json_path` pure, dunder/deep path refused | **CLOSED** — `API_ALLOWED_IMPORTS = {"os","httpx","re"}` (`app/generator/api_test.py:37`) run on every render (`:150-151`); `_json_path` pure walk (`app/generator/assertions.py:368-389`) with path validation (`:79-88,282,287`); oracle `test_m032_assertion_library.py` AC-10 |
| SEC-M032-06 | backend-dev + M-013 owner | `regex` ≤1024 chars, compiled at render, bad syntax typed refusal, 0 lines | **CLOSED** (`app/generator/assertions.py:16,102-109`); backtracking residual accepted for M-013 timeout |
| SEC-M032-07 | backend-dev | refusal detail keys exactly `{code, message}` (+`field` 422); no submitted value/`str(exc)`/traceback | **CLOSED** — `_refusal`/`_invalid`/`_payload_too_large` build static details (`app/suites/router.py:31-52`); service messages static (`app/suites/service.py:21-79,116-225`); oracle `test_m032_suite_entity_api.py:616-633,659-665` |
