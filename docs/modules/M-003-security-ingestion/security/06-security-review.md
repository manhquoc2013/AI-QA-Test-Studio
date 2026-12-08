---
feature-id: M-003-security-ingestion
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-08
---
# Security Review — M-003, realised diff at 8e76a3809 (re-review 4)

## Scope
Surface: the two earlier hunks (`[265.1]` parsers, `[266.1]` masker) plus this revision's new code — `[22.1-22.3] app/agents/test_architect.py` (+19/−4: `max_batches`, `on_progress`), `[23.1] app/storage/db.py` (+3/−1: CHECK on `source_type`), and the two xfail markers deleted from the tests. Method: OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/); ASVS 5.0 L2 not reached (no HTTP route, `app/main.py:1`, single local user). Boundaries: B1 prompt/retry→provider, B2 error/progress text→log, B3 `source_type`→dispatch/persistence, B4 caller→batch loop→spend and rows.
Evidence: this seat holds no shell (capability_status `tools`), so I executed nothing; the run counts below are upstream receipts (QA wave-2: full suite exit 0, 93 passed / 0 xfailed; backend-developer scoped run 2 passed / 93 deselected), not my own run.

## Verification of the checks
| Check | Evidence (file:line) | Result |
|---|---|---|
| 1 placeholders | `app/security/secret_masker.py:24,37-43` unchanged — same five values and order; `mask`/`mask_value` `:94-124` outside the diff | PASS |
| 2 parser fail-closed | `app/ingestion/parsers/__init__.py:9,44-48` unchanged; raises for every non-`chat`/`markdown` value; `.source_type` `:20`; message `:21-25` carries `source_type` only | PASS |
| 3 mask-before-LLM | `app/agents/runtime.py:119-120,129,138-139` unchanged; single `.complete(` site (`:138`); `app/llm/adapter.py:112-118` sole egress | PASS |
| 4 D-10 / AutoGen / new path | grep `knowledges|autogen` in `app/` = 3 doc-comment hits, 0 imports; no dependency delta; `max_batches` has no production caller (tests only) | PASS |
| 5 AC-7 oracle | `tests/test_test_architect.py:214-219` coherent (raw key absent, placeholder present, benign text survives); my earlier "exact negation" call stays retracted | PASS |
| 6 progress event leaks nothing (B2) | `app/agents/test_architect.py:123,126-129` — the event is `{"batch_index": index, "cases": kept}` and `kept` is the `int` returned by `_keep_new_cases` (`:155`), so no document text, prompt or secret leaves; the callback is downstream of `save_artifact` and is not sent to the LLM | PASS |
| 7 closed set enforced (B3) | `app/storage/db.py:27-28` CHECK on `source_type`; the AC-24 oracle now runs un-xfailed and rejects `'yaml'` (`tests/test/test_ingestion.py:199,209-217`) | PASS (membership defect = R-5, migration = R-6) |

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| R-1 | B3 | `UnsupportedSourceError` reflects `repr(source_type)` unbounded into a loggable message (CWE-117) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** | `app/ingestion/parsers/__init__.py:22`; needs a UI passing an attacker-chosen extension; no caller yet | `str(source_type)[:64]!r` | WO-f011 / dev |
| R-2 | B3 | `repr()` on a non-`str` value can raise in the constructor and void the typed refusal (CWE-248) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** | same line; `==` dispatch refuses before the message exists | `isinstance(source_type, str)` at `:44` | WO-f011 / dev |
| R-4 | B4 | `max_batches` **replaces** the hard ceiling: `app/agents/test_architect.py:108` sets `cap = MAX_BATCHES if max_batches is None else max_batches` while `:28` documents `MAX_BATCHES = 100` as "hard ceiling so a stuck model can never loop forever" — a caller-supplied `10**9` restores unbounded LLM calls and row writes (CWE-770) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** (no caller yet; single local user) | caller → `:108` → `range(cap)` `:112`; negative/0 silently yields `[]` | `cap = MAX_BATCHES if max_batches is None else min(max_batches, MAX_BATCHES)`, or reject outside `1..MAX_BATCHES` | M-004 F-013 |
| R-5 | B3 | CHECK membership diverges from the §4.1 closed set: `app/storage/db.py:28` lists `chat, markdown, docx, pdf, xlsx, openapi, code, image` and **omits `csv`**, which §4.1 imports include (`docs/MASTER_SPECIFICATION.md:112`), the parser names (`parsers/__init__.py:24`) and the AC-22 test enumerates (`tests/test/test_ingestion.py:176`) — a future csv document cannot be persisted, and the oracle only asserts the string `CHECK` exists (`:199`), so the divergence is invisible | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** (fail-closed; no csv parser yet) | row write → CHECK; no attacker gain, integrity of the AC-24 contract at stake | add `csv` (or build the SQL list from one module constant) and assert membership, not just presence | M-002 F-006 |
| R-6 | B3 | The constraint never reaches an existing database: the DDL is `CREATE TABLE IF NOT EXISTS` (`app/storage/db.py:25`) and `app/` contains no `ALTER TABLE` or migration (grep), so a store created before this commit keeps an unconstrained `source_type` and AC-24 silently does not apply (CWE-665) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N / **Low** (dev-stage store, no release yet) | pre-existing `~/.ai-qa-test-studio` DB + a caller writing an out-of-set value | migration: rebuild table + copy, or a schema-version bump that does so | M-002 F-006 |

## Closed / dismissed
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| R-3, no closed set on persisted `source_type` (my earlier Low) | **Closed** — the CHECK now rejects an out-of-set value at write time and the oracle runs green; residual caveats are R-5/R-6 | `app/storage/db.py:27-28`; `tests/test/test_ingestion.py:209-217` |
| AC-7 oracle contradiction (my earlier INVALID call) | Retracted: the operands are a raw key and the placeholder, which the renderer collapses to one tag; measured out of the AST, and the run is green | `tests/test_test_architect.py:214-219` |
| Placeholder drift, idempotence, new unmasked egress, content leak, path traversal | No rule or body changed, a KV match re-emits its own token, the single `.complete(` site is masked, and `parse_source` never touches the filesystem or the message body's text | `[266.1]`; `runtime.py:138`; `parsers/__init__.py:21-48` |
## Ledger at this revision
| Criterion | Status | Evidence |
|---|---|---|
| AC-19 / AC-24 | **Covered** — both xfail markers deleted and the oracles run: cap stops the loop with one event per persisted batch (`tests/test_test_architect.py:242-272`) and an out-of-set `source_type` raises `IntegrityError` with zero rows persisted (`tests/test/test_ingestion.py:186-217`); residual caveats R-4/R-5/R-6 | upstream receipts above; QA wave-2 reports 24 Covered / 0 Partial / 0 Gap |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none — no Critical/High; the new B4 path adds no leak, and B3 gained a real constraint | — | `cd services/agent-orchestrator && pytest tests/test_test_architect.py tests/test/test_ingestion.py tests/test/test_secret_masker.py` → exit 0, 93 passed / 0 xfailed (declared white_box) |
| R-4 | M-004 F-013 | a test passing `max_batches=MAX_BATCHES + 1` gets the loop clamped (or a `ValueError`), and `max_batches=0` is rejected or documented |
| R-5, R-6 | M-002 F-006 | the CHECK text contains every §4.1 type including `csv`, an insert of each succeeds, an out-of-set insert fails, and the same holds on a database created before this commit |
Confidence: medium — every cited line read directly; no check executed by this seat, and the run counts are upstream receipts. Journal line (outside my grant): `2026-12-08  security(M-003 re-review @8e76a3809): AC-19/AC-24 implemented and green; new-code review found the progress event carries counts only, the CHECK is real, but max_batches overrides the MAX_BATCHES hard ceiling (test_architect.py:108 vs :28), the CHECK omits csv from the §4.1 set (db.py:28), and CREATE TABLE IF NOT EXISTS means no migration for existing stores (R-4/R-5/R-6, all Low); R-3 closed. No Critical/High.`
