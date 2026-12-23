---
feature-id: F-106
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-23
---
# Security Review — F-106 TestSuite Storage & Schema v10 (M-002, review)
Rollback re-emit 2026-12-23 (r10): report restored verbatim after stage_rollback; realized-diff review and TM-1/TM-2 closure unchanged.
## Scope
Surface: realized F-106 diff at HEAD `13b709be8` (code equals rework `0d3ca18b1` + `67391f2aa`; docs-only commits since) — `app/storage/migrations.py` (step 10), `app/repository/repository.py` (suite helpers/methods), `app/schemas/sop_models.py`, `app/models/sop.py`, `tests/test/test_suite_migration_v10.py`, `tests/test/test_suite_storage.py`. Method: OWASP ASVS 5.0 **Level 2** (default for project-data surface), chapters V1 Encoding/Sanitization, V2 Validation/Business Logic, V8 Authorization, V15 Secure Coding — chapter names only; ASVS requirement IDs deferred (text not held offline, named gap). OWASP Top 10:2025 coverage check: A01 (TM-1), A05 (dismissed), A08 (B-2, dismissed), A06 (TM-2). OWASP GenAI LLM Top 10 2026 (`https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/`): not reached — F-106 adds no prompt, retrieval, tool-call or generated-output path. Boundaries: B-1 caller → `Repository` suite methods → SQLite; B-2 v9 DB → `migrate()` step 10; B-3 stored suite text/JSON → deferred consumer seam. Out of scope: M-032/F-108 `/suites*` router/service (other lane; analysed only as TM-1 residual context), auth/RBAC (single local user), OS file ACL, supply chain (no package added; no advisory feed held; git history not checked — no shell).
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-1 | B-1 | **Closed at F-106 layer (residual Low).** `project_id` guard is optional on `get_suite`/`update_suite`/`delete_suite`; foreign-project reads/writes and cross-project `add_suite_case` refused (CWE-639/CWE-863) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:L — Low | `get_suite` compares stored project then raises KeyError (repository.py:1640-1646); `_update_suite_tx`/`_delete_suite_tx` bind `AND project_id = ?` and raise KeyError when rowcount 0 (1705-1712, 1733-1741); `add_suite_case` resolves suite and case projects via `test_cases→test_scenarios→test_stories` in-tx and refuses mismatch (1765-1781); oracles prove KeyError + 0 rows (test_suite_storage.py:448-458, 545-547, 742-744). Precondition: in-process caller; compensating: guard honoured, FKs + `foreign_keys=ON` | Keep "callers always pass project_id"; M-032/F-108's `/suites` HTTP router still takes `project_id` optionally on GET and PATCH (other module, M-032/F-108 — outside F-106) — hand to the M-032/F-108 review | backend-developer / M-032 |
| TM-2 | B-3 | **Closed at F-106 layer (residual Low).** `criteria_json`/`name`/`description` stored verbatim and unbounded, no secret scan; non-Mapping criteria rejected (CWE-400/CWE-770/CWE-312) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:L — Low | `_suite_details` raises ValueError on non-Mapping/non-serialisable before any submit (repository.py:256-271; test:302-306, 460-466, 0 rows); `_suite_row` raises ValueError on corrupt/non-object JSON (274-291); `_update_suite_tx` decodes before commit so a corrupt row rolls the UPDATE back, oracle at test:481-513; caller duty recorded at design-plan:53 and dev-report:25; M-032/F-108 router caps name/description/criteria at the HTTP layer (other module, M-032/F-108) | Carry caller duty (no credentials in criteria, output encoding at render) into M-032/F-108 design | backend-developer + M-032/F-108 |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| SQL injection in new suite code | All statements use bound `?` parameters; the only dynamic SET clause keys come from `values`, filtered against `_SUITE_MUTABLE_FIELDS = (name, description, criteria_json)` (repository.py:1682-1684, 1705-1712); `PRAGMA user_version = {target}` uses a computed int (migrations.py:724-739) | repository.py:1622-1628,1640-1642,1733-1739,1791-1794,1881-1884,1923-1927; migrations.py:659-686,717-740 |
| Failed/malformed v10 step leaves partial schema | Plain `CREATE` (no `IF NOT EXISTS`) inside `migrate()`'s `BEGIN IMMEDIATE`; failure rolls DDL + version back to 9; `user_version > 10` refused before any step | migrations.py:659-686,717-740; test_suite_migration_v10.py AC-20/AC-25 |
| Stored `criteria_json` reflected into errors/HTML/LLM | Decoded via `json.loads` and returned as dict only; error text carries suite id, not stored text; no LLM/render path in F-106 | repository.py:274-291,1643-1647 |
| `suite_id` type/path issues | `suite_id` trimmed + non-empty, no filesystem use (oracle test:314-331); every query bound | repository.py:1592-1601; test:314-331 |
| `reorder_suite_cases` mass-update abuse | One bound UPDATE per supplied id only after `set(case_ids) == current` membership equality; bad sets → ValueError + rollback | repository.py:1900-1937; test:660-696 |
| Pydantic `TestSuite` collected by pytest | Test tooling, not a trust boundary; `__test__ = False` present | sop_models.py:77-93 |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — | — | No Critical/High open; TM-1 and TM-2 verified against their oracles; no new finding in the rework |
## Verdict — Pass (medium confidence: source, config and traced paths read at HEAD 13b709be8; no test execution or write this seat; residual TM-1/TM-2 risk and M-032 optional `project_id` on GET/PATCH handed to M-032/F-108)

Re-certified 2026-12-23 (r12): Pass re-asserted against the current candidate (HEAD f9f2c8680); TM-1/TM-2 closure unchanged.
