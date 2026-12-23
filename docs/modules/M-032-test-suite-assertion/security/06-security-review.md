---
feature-id: M-032
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-23
---
# Security Review — M-032 Test Suite & Assertion Library

## Scope
**Surface.** Validation revision `49fcbf8ea` (M-032 paths byte-identical to reviewed candidate `27d8c999e`: `changes_walkthrough 27d8c999e..49fcbf8ea` shows 0 changed files under `app/suites/`, `app/generator/{assertions,api_test,case}.py`, `app/browser/pom_codegen.py`, `app/schemas/test_artifact.py`, `app/repository/repository.py`, `app/api/server.py`, `tests/test/test_suites_api.py`, `tests/test/test_assertion_library.py`, `tests/test/test_m032_*.py`; only code delta in the range is `app/explorer/crawler.py` + its test, M-010/F-105, outside this module; working tree clean on M-032 paths). Re-confirmed line-level at this revision: `app/api/server.py:541`, `app/suites/router.py:19-23,31-52,65-97,105-169`, `app/suites/service.py:21-80,159-225`, `app/repository/repository.py:1801-1872`, `app/generator/api_test.py:22,37,150-151`, `app/browser/pom_codegen.py:21-34,274-298`, `tests/test/test_suites_api.py:324-360`, `tests/test/test_assertion_library.py:163-195`. Fresh QA wave-2 report (`qa/07-qa-report-w2.md`, `bec5b324f` = `27d8c999e` on M-032 paths): 27/27 exact-file tests, 12/12 AC oracles, 140/140 regression battery, 15/15 node UI consumers, ruff + `check_layers.py` exit 0.
**Checklist / level.** OWASP ASVS 5.0 Level 2 (V2, V4, V6, V8, V12, V16); OWASP Top 10:2025 A01/A03/A04/A08/A09; LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) LLM05/LLM06: scenario text reaches codegen only, unchanged.
**Boundaries traced.** TB-1 token gate → bounded body → `SuiteService`; TB-2 `add_suite_cases` → single-writer tx; TB-3 `kind/target/expected` → renderers → `ast.parse` + `assert_no_injected_nodes` → pytest exec; TB-4 refusals → logs (incl. 422 `field`).
**Out of scope.** F-106 schema, F-121 UI, M-012/M-013 runner, token transport; non-M-032 delta `app/explorer/crawler.py` (M-010/F-105); no new dependency/build step (no advisory feed held); git-history secret scan not run (no shell). No canonical intel listed ⇒ intel-drift N/A. Confidence **medium** (source read and traced; nothing executed; owner runs oracles).

## Findings
None open. The 422 `field` addition introduces no echo or injection regression: every value is a static literal or class constant (`router.py:41-52,116,127,139,148,157-168,238`; `service.py:27,37,73,79`) — `"body"`, `"name"`, `"description"`, `"criteria_json"`, `"project_id"`, `"case_ids"` — never submitted input; `_refusal` adds `field` only for status 422 (`router.py:50-51`). Generator files are unchanged since `dd628afed`.

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| 422 `field` as echo/injection vector | Field names are fixed literals/class attributes; messages static | `router.py:44,50-51,116`; `service.py:27,37,73,79` |
| API renderer missing node check | Fixed in `dd628afed`; `API_ALLOWED_IMPORTS={os,httpx,re}` + check on every output | `api_test.py:22,37,150-151`; `test_assertion_library.py:163-195` |
| `getattr` absent from forbidden vocabulary | Added at `pom_codegen.py:29`, subtracted only for allowed roots (`:281`) | `pom_codegen.py:22-34,274-298` |
| Unbounded JSON nesting → `RecursionError` in `_read_body` | Body capped 256 KiB before parse; default 500 has no traceback; token-holder only | `router.py:65-97` |
| `DELETE /suites/{id}/cases/{case_id}` without project predicate | Service re-checks suite ownership first; membership only creatable in-project | `service.py:184-192`; `repository.py:1843-1852` |
| Non-M-032 `crawler.py` comment/e-mail-sample edit in `27d8c999e..49fcbf8ea` | Removes a dead constant holding an invalid e-mail placeholder; no trust boundary of M-032 reached | `app/explorer/crawler.py:374-381` |

## Must-fix items
| ID | Owner | Closure oracle / result |
|---|---|---|
| SEC-M032-01 | backend + QA w2 | **CLOSED.** One mount behind `Depends(_require_settings_token)` (`server.py:541`); oracle probes **all 8 `/suites*` routes** with no header and wrong token → 401, `traced == []`, 0 rows (`test_suites_api.py:324-360`); wave-1 oracle `test_m032_suite_entity_api.py:571-598`; QA w2 27/27. |
| SEC-M032-02 | backend | **CLOSED.** 256 KiB cap declared + streamed → 413 `payload_too_large` before parse (`router.py:19,31-38,65-97`); `case_ids` ≤ 1000 (`router.py:20,155-169`); name 200 / description 2000 / criteria 16 KiB (`router.py:21-23,105-134`); oracle `test_m032_suite_entity_api.py:600-657`. |
| SEC-M032-03 | backend | **CLOSED.** Ownership + duplicate checks inside single writer-queue tx `_add_suite_cases_tx` with rollback (`repository.py:1801-1872`), typed mapping (`service.py:167-182`); oracle `test_m032_suite_entity_api.py:372-387`. |
| SEC-M032-04 | backend | **CLOSED.** Browser allow-list `{pytest,playwright,pages,re}` (`pom_codegen.py:21,274-298`); all 7 kinds via `!r` (`assertions.py:232-257`); `count` `int()` after `[0-9]+`; `import re` only for regex (`pom_codegen.py:255-260`); oracle `test_m032_assertion_library.py:305-310`. |
| SEC-M032-05 | backend | **CLOSED.** `_json_path` pure dict/list walk with dunder and depth>16 refusal (`assertions.py:79-88,110-118,368-388`); API frozen vocabulary `API_ALLOWED_IMPORTS` (`api_test.py:37`) and `render_api_test_file` runs `assert_no_injected_nodes(ast.parse(source), allowed_imports=API_ALLOWED_IMPORTS)` on every output (`api_test.py:150-151`); `getattr` forbidden (`pom_codegen.py:29`, `:281`); producer oracle refuses injected lines (`test_assertion_library.py:163-195`). |
| SEC-M032-06 | backend + M-013 | **CLOSED-AS-ACCEPTED (residual).** ≤1024 chars compiled at render (`assertions.py:16,102-109`); `re.search` via `!r` (`assertions.py:252-253,277-278`); backtracking residual owned by M-013 per-test timeout. |
| SEC-M032-07 | backend | **CLOSED.** Static `{code, message, field}` (422) / `{code, message}` refusals (`router.py:31-52`; `service.py:21-80`); no `str(exc)`/value echo; oracle asserts detail shape, no `Traceback`, no echoed name/foreign id (`test_m032_suite_entity_api.py:78-82,305,385,628-630,665`). |
