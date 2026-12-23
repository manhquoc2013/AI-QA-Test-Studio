---
feature-id: F-106
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-23
---
# Security Review — F-106 TestSuite Storage & Schema v10 (M-002, review)
## Scope
Surface: realized F-106 commit `3855b480b` (plus tests `8251f78ac`/`176797335` and round-2 rework at candidate `a14bbb6d`) — `app/storage/migrations.py` (step 10), `app/repository/repository.py` (suite helpers + methods), `app/schemas/sop_models.py`, `app/models/sop.py`, `tests/test/test_suite_storage.py`, `tests/test/test_suite_migration_v10.py`. Method: OWASP ASVS 5.0 **Level 2** (default; project data surface), chapters V1 Encoding/Sanitization, V2 Validation/Business Logic, V8 Authorization, V15 Secure Coding — chapter names only (ASVS text not held offline; IDs deferred, named gap). OWASP Top 10:2025 coverage check: A01 (TM-1), A05 (dismissed), A08 (B-2, dismissed), A06 (TM-2). OWASP GenAI LLM Top 10 2026 (`https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/`): not reached — F-106 adds no prompt/retrieval/tool-call/output path. Boundaries: B-1 caller → Repository → SQLite; B-2 v9 DB → `migrate()` step 10; B-3 stored suite text/JSON → deferred consumer. Out of scope: M-032/F-108 `/suites*` route and suite service (separate lane; reviewed only as TM-1 residual context); auth/RBAC (single local user); OS file ACL; supply chain (no package added, no advisory feed held; git history not checked — no shell).
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-1 | B-1 | **Verified closed at F-106 layer (residual Low).** `project_id` guard on `get_suite`/`update_suite`/`delete_suite` is optional (`project_id=None`); foreign-project `add_suite_case` is refused in one tx (CWE-639/CWE-863) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:L — Low (unchanged; Medium if an HTTP route omits it) | `get_suite` compares stored project (repository.py:1644-1645); `_update_suite_tx`/`_delete_suite_tx` apply `AND project_id = ?` (1708-1710, 1735-1737); oracle test_suite_storage.py:428-439,687-690 proves KeyError + 0 rows; `add_suite_case` joins `test_cases→test_scenarios→test_stories` in-tx and raises KeyError on mismatch (1765-1781; test:488-493,689-690); `add_suite_cases` batch (repository.py:1822-1872) does the same with typed errors. Precondition: in-process caller; compensating: optional guard honoured, FKs + `foreign_keys=ON` | Keep contract "callers always pass project_id"; M-032/F-108 `app/suites/router.py:212-255` makes `project_id` optional on GET and PATCH (`required=False` / body optional) — pass to M-032 review (not F-106 code) | backend-developer / M-032 |
| TM-2 | B-3 | **Verified closed at F-106 layer (residual Low).** `criteria_json`/`name`/`description` stored verbatim and unbounded, no secret scan; non-Mapping criteria rejected (CWE-400/CWE-770/CWE-312) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:L — Low | Non-Mapping/`Non-serialisable` → `ValueError` before any submit (`_suite_details` repository.py:256-271; test:302-306,444-448, 0 rows); stored canonical JSON; `_suite_row` raises `ValueError` on corrupt/non-object row (274-291) and `_update_suite_tx` decodes before commit so a corrupt row rolls the UPDATE back (1718-1724); caller duty recorded design-plan:53 and dev report:25; M-032 router caps name/description length and criteria shape (router.py:187,191,198) | Carry caller duty (no credentials in criteria, output encoding at render) into M-032/F-108 design; add size cap if storage used without M-032 | backend-developer + M-032/F-108 |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| SQL injection in new code | All suite statements use bound `?` params; the only dynamic SQL is `UPDATE ... SET {cols}` where `cols` keys come from `values`, whose keys are filtered against `_SUITE_MUTABLE_FIELDS = (name, description, criteria_json)` (repository.py:1682-1684,1705-1712); `PRAGMA user_version = {target}` is a computed int | repository.py:1622-1628,1640-1642,1705-1712,1733-1739,1791-1794,1881-1884,1923-1927; migrations.py:724-739 |
| v10 DDL partial/failed step | Plain `CREATE` (no `IF NOT EXISTS`) inside `migrate()`'s `BEGIN IMMEDIATE`; any failure rolls DDL + `user_version` back to 9; `user_version > 10` refused before any step | migrations.py:659-686,717-740; test_suite_migration_v10.py AC-20/AC-25 |
| Stored `criteria_json` interpolated into SQL/LOG | Decoded with `json.loads` and returned as dict only; no query string interpolation; error messages echo suite id only, not stored text | repository.py:274-291,1643-1647 |
| Suite `id`/`project_id` path traversal or type confusion | `suite_id` trimmed and non-empty; no filesystem use; `project_id` validated non-empty on create and bound on every predicate | repository.py:1592-1601,1640-1645,1705-1712 |
| `reorder_suite_cases` mass-update abuse | Executes one bound UPDATE per supplied id only after `set(case_ids) == current` membership equality; duplicates/missing/foreign → `ValueError`, rollback | repository.py:1900-1937; test:605-644 |
| Missing `criteria_json` corrupt row leaves partial write | Round-2 decode-before-commit closes it; exception path rolls back | repository.py:1711-1725; dev report round 2 |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — | — | No Critical/High open; TM-1 and TM-2 verified against their oracles at this layer (Low, residual passed to M-032/F-108) |
## Verdict — Pass (medium confidence: source + traced paths read; no test execution this seat; residual TM-1/TM-2 risk and M-032 optional `project_id` on GET/PATCH handed to M-032/F-108)
