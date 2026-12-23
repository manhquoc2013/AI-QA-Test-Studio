---
feature-id: M-032
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-23
---
# Security Review — M-032 Test Suite & Assertion Library

## Scope
**Surface.** Realized diff `adb550a4a..dd628afed` at candidate `8ca7ac875`: `app/suites/router.py`, `app/suites/service.py`, `app/api/server.py:541`, `app/repository/repository.py:1801-1872`, `app/generator/assertions.py`, `app/browser/pom_codegen.py:21-34,176-179,237-240,274-298`, `app/generator/api_test.py:22,37,150-151`, `app/generator/case.py:95-122`; oracles `tests/test/test_m032_suite_entity_api.py`, `tests/test/test_assertion_library.py:163-195`, `tests/test/test_m032_assertion_library.py`.
**Checklist / level.** OWASP ASVS 5.0 Level 2 (V2, V4, V6, V8, V12, V16); OWASP Top 10:2025 A01/A03/A04/A08/A09 coverage; LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) LLM05/LLM06: scenario text reaches codegen only, unchanged.
**Boundaries traced.** TB-1 token gate → bounded body → `SuiteService`; TB-2 `add_suite_cases` → single-writer tx → `suite_cases`/`campaigns`; TB-3 `kind/target/expected` → `ASSERTION_RENDERERS` → `ast.parse` + `assert_no_injected_nodes` → pytest exec; TB-4 refusals → logs.
**Out of scope.** F-106 schema, F-121 UI, M-012/M-013 runner, token transport; no new dependency/build step (no advisory feed held); git-history secret scan not run (no shell). No canonical intel listed ⇒ intel-drift N/A. Confidence **medium** (source read and traced; nothing executed; owner runs the closure oracles).

## Findings
None open. SEC-M032-05, left partial on the prior revision, is now closed by `dd628afed` (see Must-fix table); no exploitable gap remains on TB-1..TB-4.

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| API renderer missing node check (prior revision) | Fixed in `dd628afed`: `API_ALLOWED_IMPORTS={os,httpx,re}` and `assert_no_injected_nodes` on every rendered module | `api_test.py:22,37,150-151`; oracle `test_assertion_library.py:163-195` |
| `getattr` absent from `_FORBIDDEN_NAMES` (prior revision) | Fixed in `dd628afed`: added at `pom_codegen.py:29`; still subtracted when a family allows it (`:281`) | `pom_codegen.py:22-34,274-298`; oracle `test_assertion_library.py:166-191` |
| Unbounded JSON nesting → `RecursionError` in `_read_body` | Body capped 256 KiB before parse; FastAPI default 500 carries no traceback; token-holder only. Robustness note, not a boundary crossing | `router.py:65-97` |
| `count` with >4300-digit expected → `ValueError` in `int()` at render | Token-holder's own scenario text; raises during generation with 0 lines written | `assertions.py:40,94-97,257,288` |
| `DELETE /suites/{id}/cases/{case_id}` without project predicate | Service re-checks suite ownership first; membership only creatable in-project | `service.py:179-187`; `repository.py:1843-1852` |

## Must-fix items
| ID | Owner | Closure oracle / result |
|---|---|---|
| SEC-M032-01 | backend + QA w2 | **CLOSED.** One mount behind `Depends(_require_settings_token)` (`server.py:541`; grep finds no other mount); gate before handler/body (`server.py:262-266`); oracle: 401 + `WWW-Authenticate: Bearer` + `traced == []` + 0 rows (`test_m032_suite_entity_api.py:571-598`). |
| SEC-M032-02 | backend | **CLOSED.** 256 KiB cap on declared and streamed bodies → 413 `payload_too_large` before parse (`router.py:19,31-38,65-97`); `case_ids` ≤ 1000 (`router.py:20,155-169`); name 200 / description 2000 / criteria_json 16 KiB (`router.py:21-23,105-134`); oracle at cap/+1, both 413 modes, >1000 → 422 0 rows (`test_m032_suite_entity_api.py:600-657`). |
| SEC-M032-03 | backend | **CLOSED.** Project and per-case ownership + duplicate checks inside the single writer-queue transaction `_add_suite_cases_tx` with rollback (`repository.py:1801-1872`); typed errors mapped (`service.py:162-177`); valid-then-foreign list writes 0 membership (`test_m032_suite_entity_api.py:372-387`). |
| SEC-M032-04 | backend | **CLOSED.** Browser allow-list `{pytest,playwright,pages,re}` (`pom_codegen.py:21,274-298`); all 7 kinds rendered via `!r` (`assertions.py:232-257`); `count` `int()` after `[0-9]+`; `import re` only for regex (`pom_codegen.py:255-260`; `assertions.py:356-359`); hostile values stay literal (`test_m032_assertion_library.py:305-310`). |
| SEC-M032-05 | backend | **CLOSED (re-checked at `8ca7ac875`).** `_json_path` pure dict/list walk, dunder and depth>16 refused (`assertions.py:79-88,110-118,368-388`); allow-list parameterised (`pom_codegen.py:274-281`); API family frozen vocabulary `API_ALLOWED_IMPORTS` (`api_test.py:37`) and **`render_api_test_file` now runs `assert_no_injected_nodes(ast.parse(source), allowed_imports=API_ALLOWED_IMPORTS)` on every output (`api_test.py:150-151`)**; `getattr` forbidden (`pom_codegen.py:29`, subtracted only for allowed roots `:281`). Oracle proves the renderer itself refuses injected `getattr`/`eval`/`import subprocess` lines (`test_assertion_library.py:163-195`). Residual Low: none open. |
| SEC-M032-06 | backend + M-013 | **CLOSED-AS-ACCEPTED (residual).** ≤1024 chars, compiled at render (`assertions.py:16,102-109`), `re.search` via `!r` (`assertions.py:252-253,277-278`); backtracking residual owned by M-013 per-test timeout. |
| SEC-M032-07 | backend | **CLOSED.** Static class-mapped `{code, message}` (+`field` on 422) refusals (`router.py:31-52`; `service.py:21-75`); no `str(exc)`/value echo; oracle asserts detail shape, no `Traceback`, no echoed name/foreign id (`test_m032_suite_entity_api.py:78-82,305,385,628-630,665`). |
