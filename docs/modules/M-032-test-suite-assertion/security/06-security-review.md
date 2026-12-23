---
feature-id: M-032
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-23
---
# Security Review — M-032 Test Suite & Assertion Library

## Scope
**Surface.** Realized diff of candidate revision `f549365b` (commits `adb550a4a`, `c2d9b1c8c`, `2873fccb8`): `app/suites/router.py`, `app/suites/service.py`, `app/api/server.py:541`, `app/repository/repository.py:1801-1872`, `app/generator/assertions.py`, `app/browser/pom_codegen.py:21-24,195-230,253-289`, `app/generator/api_test.py:106-149`, `app/generator/case.py:95-122`, `app/generator/script.py:50-93`; wave-1 oracles `tests/test/test_m032_suite_entity_api.py`, `tests/test/test_m032_assertion_library.py`.
**Checklist / level.** OWASP ASVS 5.0 Level 2 (V2, V4, V6, V8, V12, V16), re-run from `security/03-threat-model.md`; OWASP Top 10:2025 A01/A03/A04/A08/A09 coverage; model surface: LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) LLM05/LLM06 unchanged (scenario text is untrusted input into codegen only).
**Boundaries traced.** TB-1 token gate → bounded body → `SuiteService`; TB-2 `add_suite_cases` → single-writer tx → `suite_cases`/`campaigns`; TB-3 `kind/target/expected` → `ASSERTION_RENDERERS` → `ast.parse` → pytest exec; TB-4 refusals → operator/logs.
**Out of scope.** F-106 schema, F-121 UI, M-012/M-013 runner, token transport; no new dependency/build step (advisory feed not held); git-history secret scan not run (no shell). No canonical intel listed ⇒ intel-drift N/A. Confidence **medium** (source read and traced; nothing executed; closure oracles are the owner's to run).

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 vector and severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-M032-05 (residual) | TB-3 | API codegen path skips the family node check: `assert_no_injected_nodes(tree, allowed_imports=…)` is parameterised (`pom_codegen.py:264-271`) and applied to browser output (`pom_codegen.py:168,229`) but **`render_api_test_file` calls only `ast.parse(source)` (`api_test.py:148`)**; the oracle applies the check itself (`tests/test/test_m032_assertion_library.py:400-402`), masking the gap (CWE-94, defence-in-depth) | `CVSS:4.0/AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:L/SA:N` — Low (no downgrade; same as design). Not exploitable today: every API splice is `{…!r}`/fixed template (`api_test.py:129-144`), status/count are `int()` after regex validation (`assertions.py:94-101`), schema lines interpolate only `repr` keys and the fixed `_PY_TYPE` map (`assertions.py:171-228`), `JSON_PATH_HELPER` is constant (`assertions.py:369-388`) | Add `from app.browser.pom_codegen import assert_no_injected_nodes` and `assert_no_injected_nodes(ast.parse(source), allowed_imports={"os","httpx","re"})` at `api_test.py:148`; add one test that removes the external oracle (or asserts a monkeypatched `assert_no_injected_nodes` is called) | engineering-backend-developer |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Unbounded JSON nesting → `RecursionError` in `_read_body` | Body capped 256 KiB before parse; FastAPI default 500 carries no traceback; token-holder only (same local domain). Robustness gap for code reviewer, no boundary crossed | `router.py:65-97`; `test_m032_suite_entity_api.py:635-648` |
| `count` with >4300-digit expected → `ValueError` in `int()` at render | Token-holder's own scenario text; raises during generation with 0 lines written; no execution path | `assertions.py:40,94-97,257,288` |
| `DELETE /suites/{id}/cases/{case_id}` removal without project predicate | Service re-checks suite ownership first (`service.py:182`); membership can only be created in-project by `_add_suite_cases_tx` | `service.py:179-187`; `repository.py:1843-1852` |
| Stored `criteria_json` echoed in suite view | Returned as JSON data only; identical to pre-existing F-106 read path; HTML escaping is F-121 boundary | `service.py:77-93` |

## Must-fix items
| ID | Owner | Closure oracle / result |
|---|---|---|
| SEC-M032-01 | backend + QA w2 | **CLOSED.** One mount, `Depends(_require_settings_token)` (`server.py:541`; grep finds no other `include_router(suites_router…)`); gate runs before handler/body (`server.py:262-266`); oracle proves 401 + `WWW-Authenticate: Bearer` + `traced == []` + 0 rows (`test_m032_suite_entity_api.py:571-598`). |
| SEC-M032-02 | backend | **CLOSED.** 256 KiB cap on declared and streamed bodies → 413 `payload_too_large` before parse (`router.py:19,31-38,65-97`); `case_ids` ≤ 1000 (`router.py:20,155-169`); `name` 200, `description` 2000, `criteria_json` 16 KiB on `json.dumps` (`router.py:21-23,105-134`); oracle at cap/+1, 413 both modes, >1000 → 422 0 rows (`test_m032_suite_entity_api.py:600-657`). |
| SEC-M032-03 | backend | **CLOSED.** `_add_suite_cases_tx` selects suite project, checks `project_id` match, checks every case's `st.project_id == suite_project` and duplicates, then inserts — all inside one `_queue.submit` unit with rollback on any raise (`repository.py:1801-1872`); service maps typed errors (`service.py:162-177`); valid-then-foreign list leaves membership unchanged (`test_m032_suite_entity_api.py:372-387`). |
| SEC-M032-04 | backend | **CLOSED.** Browser allow-list `{pytest, playwright, pages, re}` (`pom_codegen.py:21`); all 7 kinds render via `!r` (`assertions.py:232-257`); `count` `int()` after `[0-9]+`; `import re` only when `kind=="regex"` (`pom_codegen.py:195-203`; `assertions.py:356-359`); hostile values stay literal and AST check passes (`test_m032_assertion_library.py:305-310,397-456`). |
| SEC-M032-05 | backend | **PARTIAL — open Low (non-exploitable).** Closed: `_json_path` pure dict/list walk, no `eval/exec/getattr/__import__` (`assertions.py:368-388`); dunder `__` and depth > 16 refused (`assertions.py:79-88,110-118`); allow-list parameter exists (`pom_codegen.py:264-271`). Open: `render_api_test_file` never calls it (`api_test.py:148`). Closure oracle: `render_api_test_file` invokes the parameterised check on every output; a test asserts the call on the renderer itself, not only on its return value. |
| SEC-M032-06 | backend + M-013 | **CLOSED-AS-ACCEPTED (residual).** ≤1024 chars and compiled at render (`assertions.py:16,102-109`), `re.search` emitted via `!r` (`assertions.py:252-253,277-278`); catastrophic-backtracking residual documented and owned by M-013 per-test timeout; no new mitigation observed (as designed). |
| SEC-M032-07 | backend | **CLOSED.** Refusals are class-mapped static `{code, message}` (`router.py:31-52`; `service.py:21-75`); no `str(exc)`/value interpolation anywhere in router/service; oracle asserts detail shape, no `Traceback`, no echoed name/foreign id (`test_m032_suite_entity_api.py:78-82,305,385,628-630,665`). |
