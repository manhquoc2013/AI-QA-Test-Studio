---
feature-id: M-003-security-ingestion
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-08
---
# Security Review — M-003, realised diff at bacbfa297 (re-review 2)
## Scope
Surface: the module's source delta is unchanged — `app/ingestion/parsers/__init__.py` hunk `[265.1]`, `app/security/secret_masker.py` hunk `[266.1]` (`b3af67322^..a231d87aa`); `a231d87aa..bacbfa297` touches 18 files, **none under `app/`** (walkthrough), so every code claim below was re-verified by grep on the same blobs. Method: OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/); ASVS 5.0 L2 not reached — no HTTP route (`app/main.py:1`), single local user. Boundaries: B1 prompt/retry→provider, B2 error text→log, B3 `source_type`→dispatch/persistence. Read-only M-004 cross-check: `app/agents/runtime.py`, `app/llm/adapter.py:112-118`.
Out of scope, routed below: `tests/test_test_architect.py` (M-004-owned oracle) and the `qa/acceptance-map.json` ledger lines — my write grant is this artifact.
Evidence: this seat holds no command-execution tool (capability_status `tools`), so I executed nothing. Executed evidence read from `docs/modules/M-003-security-ingestion/_evidence.json` (typed white_box receipts, 04:48–04:52Z): module suite 93 pass/0 fail/0 skip/1 todo, `test_test_architect.py` 12 pass/0 fail/1 todo, M-002 entry 19 pass; `docs/intel/_gates.json` hunk `[1.1]` now declares all three commands.
## Verification of the checks
| Check | Evidence (file:line) | Result |
|---|---|---|
| 1 constants keep runtime values | `secret_masker.py:24,37-41` (grep, byte-unchanged since `[266.1]`) — five tags built as `"["+"REDACTED_"+token+"]"`, same values and `PLACEHOLDERS` order; `mask`/`mask_value` `:94-124` outside the hunk; idempotence `test_secret_masker.py:107-117,139-147` | PASS |
| 2 fail-closed, typed, no leak | `parsers/__init__.py:9` closed set, dispatch `:44-48` returns only for exact `chat`/`markdown`, raises for all else incl. `None`/`bytes` (plain `==` → no `AttributeError`); `.source_type` `:20`; message `:21-25` built from `source_type` only | PASS |
| 3 mask-before-LLM (code) | `runtime.py:119-120,129,138-139` unchanged — `:129` masks `masked_user + _retry_suffix(errors)` after concatenation; `.complete(` = 1 app call site (`:138`); `adapter.py:112-118` sole egress, request dropped on error | PASS |
| 3b AC-7's designated oracle | `tests/test_test_architect.py:214` and `:215` **still** assert `not in` and `in` for the same API_KEY placeholder on the same string — the new comment claims a raw literal but the code repeats the placeholder, so the pair is an exact negation and the test is red; the retry half is now genuinely covered by the added `:222-239` (raw key assembled from parts, `[RETRY]` + placeholder asserted) | INVALID ORACLE (unfixed) |
| 4 D-10 / no AutoGen / no new path | grep `knowledges|autogen` in `app/` = 3 doc-comment hits, 0 imports; both files stdlib-only; `parse_source` 0 production callers (tests only) | PASS |
| 5 no new exploitable path | no `app/` file in `a231d87aa..bacbfa297`; no filesystem, network or regex added; `adapter.py:112` still the only egress | PASS |
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| R-1 | B3 | `UnsupportedSourceError` reflects `repr(source_type)` unbounded into a message a caller may log (CWE-117) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** | `parsers/__init__.py:22`; needs a UI passing an attacker-chosen extension; no production caller | `str(source_type)[:64]!r` | WO-f011 / dev |
| R-2 | B3 | `repr()` invokes a caller object's `__repr__`; if it raises, the typed refusal becomes an arbitrary exception an `except UnsupportedSourceError` caller misses (CWE-248) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** | `:22` constructor; `==` dispatch already refuses before the message exists | `isinstance(source_type, str)` at `:44` | WO-f011 / dev |
| R-3 | B3 | Persisted `source_type` has no closed set: `db.py:25-28` is `TEXT NOT NULL` without CHECK and `repository.py:161-163` writes the caller's value verbatim, so a non-GĐ1 value and its content bypass the AC-22 refusal (CWE-20) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** (no ingestion caller yet) | caller → `repo` → DB; now tracked by a strict xfail at `services/agent-orchestrator/tests/test/test_ingestion.py:186-225` | CHECK constraint or repository membership test; delete the xfail when it lands | M-002 F-006 |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Placeholder drift; idempotence regression; new unmasked egress | No rule or body changed, a KV match on a placeholder re-emits that token, and the only `.complete(` site passes masked args | `[266.1]`; `:94-124`; grep `.complete(` = 1 hit `runtime.py:138` |
| Content leak / path traversal via `parse_source` | Message carries `source_type` only; the function takes content text and makes no filesystem call | `:21-25`, `:36-48` |
| `_GD1_SOURCES:9` duplicated by the literals at `:44,46` | No bypass — dispatch is the enforcement; the message can over/under-report after a later wave: should-fix, not a finding | `:9,44-48` |
## Evidence-audit returns — status at bacbfa297
| Return | Status now | Evidence |
|---|---|---|
| ORACLE_RED / M1 (AC-7 oracle) | **Not fixed**: the edit at `:214` added a comment, not a raw-literal assertion, so the negation stands. The receipt for that file (12 pass, 1 todo over 13 tests) therefore cannot describe this content — 13 accounted for means the impossible test is counted green | `test_test_architect.py:202-219`, `_evidence.json` |
| AC-19 (M2) | Ledger re-pointed: map `:20` names `test_generate_from_document_stops_at_max_batches_and_emits_progress` with `due_stage: release`; the oracle is a strict xfail (`:242-272`) — honest gap tracking, implementation still M-004 F-013 | `qa/acceptance-map.json:20`; grep `max_batches\|progress` in `app/` = 0 |
| AC-24 (M3) | Ledger re-pointed to the new strict xfail (`services/agent-orchestrator/tests/test/test_ingestion.py:184-225`); the underlying gap is R-3 above, unchanged in code | map `:25`; `db.py:25-28`, `repository.py:161-163` |
| Manifest gap (M4) | **Fixed**: `_gates.json` hunk `[1.1]` declares all three commands and `_evidence.json` records exit 0 for each — my closure oracle is now gate-executable | `_gates.json`, `_evidence.json` |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none — no Critical/High; threat-model C1/C3/C4 hold on the code paths (C1 not through its mapped test) | — | `pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py` and `pytest tests/test_test_architect.py` from `services/agent-orchestrator` → exit 0 with the AC-7 pair corrected and no xfail except the two declared Musts |
| R-1, R-2 | WO-f011 / dev | `parse_source(None, …)` and a 1 KiB `source_type` raising `UnsupportedSourceError` with a bounded message |
| R-3 | M-002 F-006 | the strict xfail at `services/agent-orchestrator/tests/test/test_ingestion.py:186` turns green and is deleted once the CHECK or repository guard lands |
Confidence: medium — source and receipts read, nothing executed by this seat. Journal line (outside my grant): `2026-12-08  security(M-003 re-review @bacbfa297): app/ unchanged, all five code checks hold; AC-7 oracle still red by construction (test_test_architect.py:214/215 both the placeholder — comment-only fix) and the 12-passed receipt cannot describe it; AC-24 gap tracked by a strict xfail (owner M-002 F-006); AC-19 xfail + due_stage release; module suite now declared in _gates.json. 3 Low open; no Critical/High.`
