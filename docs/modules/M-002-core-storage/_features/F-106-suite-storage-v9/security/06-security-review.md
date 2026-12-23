---
feature-id: F-106
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-23
---
# Security Review — F-106 TestSuite Storage & Schema v10 (M-002, review)
## Scope
Surface: realized diff at revision `913082837` (commits `3855b480b` migrations v10 + repo/models, `8251f78ac`/`176797335` tests + `app/models/sop.py`) — `app/storage/migrations.py:39,656-700,709-741`, `app/repository/repository.py:109-119,229-265,1516-1801`, `app/schemas/sop_models.py:77-92`, `app/models/sop.py:7-27`, `tests/test/test_suite_storage.py`, `tests/test/test_suite_migration_v10.py`. Working tree has no F-106 source hunks (only other lanes' docs/state; `[1.1]-[9.3]` none in scope).
Method: threat model `security/03-threat-model.md` (ASVS 5.0 Level 2 chapters V1,V2,V8,V13,V14,V15; Top 10:2025 A01/A05/A06/A08; GenAI LLM Top 10 2026 not reached — no prompt/retrieval/tool/output path). Boundaries re-traced: B-1 repository caller → `Repository` suite methods → SQLite; B-2 v9 DB file → `migrate()` step 10; B-3 stored text/JSON → deferred consumer seam. No caller of the suite methods exists in `app/` besides `repository.py` (grep) — no `/suites*` route, AC-25 holds.
Out of scope: HTTP/UI/LLM/export consumer (M-032/F-108), auth/RBAC (single local user), OS file ACL, supply chain (no package added, no advisory feed held), git history secrets (no shell). Evidence: source + oracle tests read, not executed (execution is the owner's closure run) → confidence medium.
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 + severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-1 (verified, residual) | B-1 | **Open Low.** `project_id` guard honored on mismatch, but optional (`project_id=None`) on `get_suite`/`update_suite`/`delete_suite` (`repository.py:1576-1587,1618-1662,1664-1683`) and absent from `list_suite_cases`/`remove_suite_case`/`reorder_suite_cases` (:1603-1616,1738-1801): an in-process caller omitting it (or calling the unguarded mutators) reaches a foreign project's suite by id (CWE-639, CWE-863). `add_suite_case` re-resolves both projects in one tx (:1697-1736) — enforced | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:L — **Low**; unchanged at this layer (no HTTP route; suite ids are `SUITE-<uuid4 hex>`). Precondition: in-process access + known id. Rises to **Medium** when M-032 serves `/suites*` over HTTP with the guard still optional | Landed contract is optional guard + documented oracle (design-plan:22; `repository.py:1519-1522`). Carry "always pass `project_id`" and add required guard / `*_for_project` for `remove_suite_case`/`reorder_suite_cases`/`list_suite_cases` in M-032 design | M-032/F-108 design (and its backend WO) |
| TM-2 (verified, residual) | B-3 | **Open Low.** `criteria_json`/`name`/`description` stored verbatim and unbounded — no size/depth cap, no secret-literal scan (`repository.py:236-251` → `json.dumps`; DDL `TEXT` unbounded, `migrations.py:660-668`) (CWE-400/CWE-770, CWE-312). Non-Mapping criteria rejected with `ValueError` before submit (0 rows) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:L — **Low** (same preconditions; no consumer/LLM/export in F-106) | Precondition: in-process caller supplies payload; storage only. Compensating: Mapping check, `sort_keys` canonical JSON, `_suite_row` decodes malformed text to `{}` fail-safe (:254-265); `name` trimmed non-empty (:229-233); `description` str/None (:238-239) | Recorded caller duty (design-plan:53, owner M-032/F-108); still add size cap or render-side encoding/secret duty in M-032/F-108 design before any HTTP/UI consumer | M-032/F-108 design |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| SQL injection via `update_suite(**fields)` dynamic SET clause | Column keys come only from literal assignments after `set(fields) - _SUITE_MUTABLE_FIELDS` rejection; every value and id bound as `?` | `repository.py:1622-1638,1645-1652` |
| SQL injection via ids/name/order_no/case_ids/PRAGMA | All statements parameterised; only interpolation is `PRAGMA user_version = {target}` over a computed int; `_V10_DDL` is constant SQL | `migrations.py:659-675,731-735`; grep of suite methods |
| Partial v10 schema / dead ladder on failure | Plain `CREATE` (no `IF NOT EXISTS`) inside `BEGIN IMMEDIATE`; exception rolls DDL + version back to 9; oracle present | `migrations.py:656-686,731-740`; `test_suite_migration_v10.py:248-261` |
| Tampered `user_version=11`/over-version DB | Refused with RuntimeError before any step; local file write already owns contents | `migrations.py:719-723`; `test_suite_migration_v10.py:356` |
| Cross-project membership bypass | `add_suite_case` joins `test_cases→test_scenarios→test_stories` in one tx and compares to the suite project; PK rejects duplicates | `repository.py:1701-1731`; `test_suite_storage.py:488-493,689-690` |
| `criteria_json` stored-HTML / prompt-injection | No UI render, LLM, generator or export added; consumer seam deferred | grep `app/` callers: only `repository.py` |
| Secrets in new code / dependency supply chain | No credential, key or new dependency in the diff; blob re-pin remains an integrity pin only | `migrations.py:656-700`; dev summary files list |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| TM-1 mismatch isolation (verified) | backend-developer (WO-f106-suite-repo) | `test_suite_storage.py:428-449,687-691`: `get_suite`/`update_suite`/`delete_suite` with mismatched `project_id` → `KeyError`, row count and `name` unchanged; `add_suite_case(sa, D1)` → `KeyError`; `list_suites` project-isolated. **Met in source; owner runs** `pytest tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py -q` (dev receipt `run_call_01_6eTW0FMrDCi6seoNLkUP1153`: 16 passed) |
| TM-2 non-Mapping criteria (verified) | backend-developer + M-032/F-108 design | `test_suite_storage.py:302-306,444-448`: non-Mapping `criteria_json` → `ValueError`, 0 rows changed. Caller-duty note recorded at design-plan:53; size-cap/secret duty carried to M-032/F-108 design (open) |
## key_findings
- note: no Critical or High open; B-1, B-2 and B-3 (as deferred seam) reviewed; TM-1/TM-2 remain **Low** with owner M-032/F-108 design. `Changes-requested` not triggered.
- risk: TM-1 (Low, owner M-032/F-108 design) — optional `project_id` guard on get/update/delete and no guard on `list_suite_cases`/`remove_suite_case`/`reorder_suite_cases` becomes Medium once M-032 exposes `/suites*`; must be closed in the M-032 design (required guard or `*_for_project`).
- risk: TM-2 (Low, owner M-032/F-108 design) — verbatim unbounded `criteria_json`/`name`/`description`, no secret scan; add serialized-size cap and "no credentials in criteria / output encoding" duty at the consumer.
- Note: I did not execute pytest; closure relies on the oracles read at the cited lines and the dev receipt.
- intel-drift: false — no canonical intel named in the brief.
