---
feature-id: F-106
stage: utility-security-auditor-design
agent: security-auditor
verdict: Pass
last-updated: 2026-12-22
---
# Threat Model — F-106 TestSuite Storage & Schema v10 (M-002, design)
## Scope
Method: OWASP ASVS 5.0 **Level 2** (no level named; default for a surface holding project data), chapters **V1 Encoding and Sanitization, V2 Validation and Business Logic, V8 Authorization, V13 Data Protection, V14 Configuration, V15 Secure Coding and Architecture** — cited by chapter name only; the ASVS text is not held offline, so requirement IDs are deferred to review (named gap). OWASP Top 10:2025 coverage check: A01 Broken Access Control (TM-1), A05 Injection (dismissed), A08 Software or Data Integrity Failures (B-2, dismissed), A06 Insecure Design (TM-2). OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) checked and not reached: F-106 creates no prompt, retrieval, tool-call or generated-output path; the stored-text consumer seam is deferred to M-032/F-108.
Surface: SQLite storage layer only — `app/storage/migrations.py` (ladder `v9→v10`), `Repository` suite methods in `app/repository/repository.py`, `TestSuite`/`SuiteCase` in `app/schemas/sop_models.py`. No HTTP route is added (AC-25/BR-7).
Trust boundaries (STRIDE), one traced path each (design-plan lines 20-24; `migrations.py:653-704`; `repository.py:166-175,1241-1246`; `db.py:12-17,219-228`; boot callers `server.py:303-311`, `main.py:43-46`, `extensions/hooks.py:301-303`):
- B-1 (T,I,E) repository caller → `Repository` suite methods → SQLite: future M-032 service/caller → `create_suite`/`add_suite_case`/`reorder_suite_cases`/`list_suites` → `SingleWriterQueue.submit` → one transaction → bound SQL; project ownership resolved through `test_cases → test_scenarios → test_stories` in the same transaction.
- B-2 (T,D,E) existing DB file (`user_version=9`, legacy or wrong-shaped) → boot caller → `open_connection` (PRAGMAs incl. `foreign_keys=ON`) → `initialize_schema` → `migrate()` → `BEGIN IMMEDIATE` → `_LADDER[10]` (`_v10_test_suites`, `_V10_DDL` plain CREATE) → `PRAGMA user_version=10` → `COMMIT`; `user_version > 10` refused before any step.
- B-3 (I,T) stored `name`/`description`/`criteria_json` → future consumer (M-032 API/UI/report/LLM): written and read verbatim only in F-106; consumer boundary deferred.
Out of scope: `/suites*` route, campaign, UI, LLM/generator, export (M-032/M-020/M-033, frozen by AC-25/BR-7); auth/RBAC (single local user, §13 Q-04); OS-level SQLite file ACL; supply chain — no package added, no advisory feed held (named gap), secrets in git history not checked (no shell). Design-stage, documentation-only evidence → confidence low.
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 + severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-1 | B-1 | **Open (design).** The `project_id` guard on suite read/update/delete is optional (`project_id=None`), so an in-process caller that omits it reads or mutates another project's suite by id; `suite_cases` FKs reference only `suite_id`/`case_id`, so same-project membership has no DB constraint and `add_suite_case` is the sole enforcement point (CWE-639, CWE-863) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:L — **Low** at design; rises to Medium once M-032 serves `/suites*` over HTTP with the optional guard | Path: M-032 route/repository caller → `get_suite(id)`, `update_suite(id)`, `delete_suite(id)` with `project_id=None` → row of project P from project Q's context. Precondition: in-process repository access; no API route exists yet (AC-25). Compensating: `add_suite_case` resolves both projects inside one transaction (BR-3), `foreign_keys=ON` on every connect | Make `project_id` a required guard on `update_suite`/`delete_suite`/`remove_suite_case`/`reorder_suite_cases` (or add explicit `*_for_project` methods) and state the M-032 caller contract "always pass project_id" | backend-developer (WO-f106-suite-repo) |
| TM-2 | B-3 | **Open (design).** `criteria_json`, `name`, `description` are accepted unbounded and stored verbatim with no size/depth cap and no secret-literal scan (design defers it to callers) → DB bloat, read amplification on every `list_suites`, and credentials placed in criteria persist in the DB (CWE-400, CWE-770; CWE-312 exposure) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:L — **Low** | Path: caller → `create_suite(criteria_json=…)`/`update_suite` → `json.dumps` → stored → every `get_suite`/`list_suites` decodes it. Precondition: in-process caller supplies the payload; single local user; no LLM/export path in F-106 (AC-25). Compensating: non-Mapping rejected with `ValueError` and 0 rows | Keep the Mapping check; add a documented serialized-size cap (→ `ValueError`, 0 rows) or record caller duty for M-032/F-108 (no credentials in criteria, output encoding at render) | backend-developer + M-032/F-108 design |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| SQL injection via ids, `name`, `order_no`, `case_ids` | Every statement uses DB-API bound parameters; the only interpolation is `PRAGMA user_version = {target}` over a computed int and constant `_V10_DDL` strings; F-106 adds no dynamic identifier | design-plan:13,21-23; `migrations.py:694-698` |
| Partial v10 schema on a failed or malformed step | Plain `CREATE` (no `IF NOT EXISTS`) inside `migrate()`'s `BEGIN IMMEDIATE`: a wrong-shaped pre-existing `test_suites` raises and rolls DDL + version back to 9; fixed by AC-20 oracle | design-plan:14,21; `migrations.py:692-702` |
| Tampered `user_version=10` with no v10 tables, or `user_version=11` | A local actor able to write the DB file already owns its contents (no privilege gain); `user_version > SCHEMA_VERSION` is refused with RuntimeError before any step | `migrations.py:680-686` |
| Duplicate/cross-project membership bypassing the schema | PK `(suite_id, case_id)` rejects duplicates; SQLite cannot express a same-project composite FK, so equality is enforced in `add_suite_case` in one transaction and proven by the AC-22 oracle | design-plan:21-23; `db.py:12-17` |
| `criteria_json` → LLM prompt injection or stored HTML | No LLM call, generator or UI render is added or changed by F-106 (AC-25/BR-7); the consumer seam is M-032/F-108's to model | design-plan:14,27; brief AC-25 |
| `TestSuite` collected by pytest as a test class | Test-tooling, not a trust boundary; `__test__ = False` is designed | design-plan:24; brief AC-23 |
| `PINNED_MIGRATIONS_BLOB` recompute | An integrity pin of scheme bytes, not an input path; no untrusted data reaches it | design-plan:26 |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| TM-1 (verify at review) | backend-developer (WO-f106-suite-repo) | `test_suite_storage.py`: `add_suite_case` with a foreign-project case → `KeyError` and 0 rows changed; `get_suite`/`update_suite`/`delete_suite` with a mismatched `project_id` → `KeyError` and 0 rows changed; the mutating methods carry a mandatory project guard (or an explicit documented oracle proves isolation) |
| TM-2 (verify at review) | backend-developer + M-032/F-108 design | `test_suite_storage.py`: non-Mapping `criteria_json` → `ValueError`, 0 rows; either a size-cap oracle or a recorded caller-duty note (no credentials in criteria, output encoding) in the M-032/F-108 design |
## key_findings
- note: no Critical or High open; boundaries B-1 and B-2 reviewed in full and B-3 reviewed as a deferred consumer seam. TM-1 and TM-2 are Low design-stage estimates, to be closed by the oracles above at `utility-security-auditor-review`.
- risk: TM-1 (Low at design, owner backend-developer) becomes Medium when M-032 exposes `/suites*` over HTTP while the `project_id` guard stays optional — pass it on the M-032 design.
- deferred: B-3 consumer boundary (stored suite text/JSON → UI/report/LLM) and the secret-scan/escaping duty to M-032/F-108; OWASP GenAI LLM Top 10 2026 categories are not reached in this change.
- gap: ASVS 5.0 requirement IDs are not cited (chapter names only; text not held offline), and no advisory feed was held for the supply-chain check (no package added).
- intel-drift: false — no canonical intel (`actor-registry`, `permission-matrix`, `sitemap`, `integrations`, `data-model`) is named in this brief; nothing to check against.
