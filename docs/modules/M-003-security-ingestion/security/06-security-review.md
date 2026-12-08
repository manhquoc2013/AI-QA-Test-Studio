---
feature-id: M-003-security-ingestion
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-08
---
# Security Review — M-003, realised diff on a231d87aa (rework 1, after evidence audit)

## Scope
Surface: `app/ingestion/parsers/__init__.py` (+34/−0, hunk `[265.1]`) and `app/security/secret_masker.py` (+19/−5, hunk `[266.1]`), diffed `b3af67322^..a231d87aa` — the only 2 source files the module changed. Method: OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) for the model surface; ASVS 5.0 L2 not reached — GĐ1 exposes no HTTP route (`app/main.py:1`), single local user. Boundaries: B1 prompt/retry→provider, B2 error text→log, B3 `source_type`→dispatch/persistence. Read-only cross-check of M-004-owned `app/agents/runtime.py` and `app/llm/adapter.py:112-118`. Out of scope here, routed not fixed: AC-19/AC-24 ledger routing (`qa/acceptance-map.json`, QA-owned) and the M-002/M-004 code their fixes belong to — my write grant is this artifact only.
Evidence limit: this seat holds no command-execution tool (capability_status `tools` carries no shell), so pytest was **not** run here; the re-run is additionally blocked one level up — the module suite is undeclared in `docs/intel/_gates.json` (grep `test_secret_masker|test_ingestion` in `docs/intel` = 0 `_gates.json` hits), so no gate can execute it. QA wave-1 receipt on this tree: `exit 0, 93 passed / 0 skipped`.

## Verification of the checks
| Check | Evidence (file:line) | Result |
|---|---|---|
| 1 constants keep runtime values | `secret_masker.py:34` builds each tag as `"[" + "REDACTED_" + token + "]"`, so `:37-41` yields the same five `[REDACTED_*]` tokens byte-for-byte as the literals removed in `[266.1]`; `PLACEHOLDERS` order `:43` unchanged; `mask`/`mask_value` `:94-124` lie outside the hunk (zero diff); idempotence `test_secret_masker.py:107-117,139-147` | PASS |
| 2 fail-closed, typed, no content leak | `parsers/__init__.py:44-48` returns only for exact `chat`/`markdown`, raises for everything else incl. `None`/`bytes` (plain `==`, no `.strip()` → design F-3 closed); `.source_type` set `:20`; message `:21-25` built from `source_type` only, `text` never appears | PASS |
| 3 mask-before-LLM (code) | `runtime.py:119-120` both sides, `:129` masks `masked_user + _retry_suffix(errors)` after concatenation, `:138-139` the adapter gets only masked args; `.complete(` = 1 app call site (`:138`); `adapter.py:112-118` drops the request on error | PASS |
| 3b AC-7's designated oracle | `tests/test_test_architect.py:214` asserts the API_KEY placeholder is **not** in `sent["system"]`, `:215` asserts it **is** in the same string — exact negation, red by construction (unchanged since 7f3e79038); the code path above is the evidence, that test is not | INVALID ORACLE |
| 4 D-10 / no AutoGen / no new path | grep `knowledges|autogen` in `app/` = 3 doc-comment hits, 0 imports; both files import stdlib only (masker `re`,`typing`; parsers none) — no dependency delta; `parse_source` has 0 production callers (tests only, `test_ingestion.py:173-181`); no filesystem, network or regex added | PASS |
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| R-1 | B3 | `UnsupportedSourceError` reflects `repr(source_type)` unbounded into a message a caller may log (CWE-117); design F-4 open | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** | `source_type` → `:22` → caller log/UI; needs a UI passing an attacker-chosen extension; no production caller, single local user | bound it: `str(source_type)[:64]!r` | WO-f011 / dev |
| R-2 | B3 | `repr()` invokes a caller object's `__repr__`; if it raises, the typed refusal becomes an arbitrary exception an `except UnsupportedSourceError` caller misses (CWE-248) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** | caller object → `:22` → constructor raises; compensating: `==` dispatch already refuses before the message exists | `isinstance(source_type, str)` guard at `:44` | WO-f011 / dev |
| R-3 | B3 | AC-24's closed set is unenforced at persistence: `source_documents.source_type` is `TEXT NOT NULL` with no CHECK and the repository writes the caller's value verbatim, so a non-GĐ1 value and its content can be stored and re-chunked without passing `parse_source` (CWE-20; the AC-22 refusal is not on this path) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** (no ingestion caller yet; single local user) | caller → `repository.py:161-163` `doc["source_type"]` → `db.py:25-28` | CHECK constraint or a repository-side membership test, plus a rejecting oracle | M-002 F-006 |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Placeholder drift breaking M-004; idempotence regression | Concatenation reproduces the exact literals (M-004 imports the names, not the source form); no rule body changed, and a KV rule matching a placeholder re-emits that same token | `[266.1]`; `:34,37-43`; `:69-79` outside the hunk; `:107-117,139-147` |
| New unmasked egress | The only `.complete(` call site passes masked arguments | grep `.complete(` = 1 hit, `runtime.py:138` |
| Exception leaks document content / path traversal | Message built from `source_type` only; `parse_source` takes content text, makes no filesystem call | `:21-25`, `:36-48` |
| `_GD1_SOURCES:9` duplicated by the literal comparisons `:44,46` | No bypass (dispatch is the enforcement); the message can over/under-report after a later wave — should-fix, not a finding | `:9,44-48` |
## Rework after evidence audit — every return addressed
| Return | Disposition | Evidence |
|---|---|---|
| Blocker AC-19 (max_batches stop + per-batch event) | **Out of security scope**: pure batch-completeness, no trust boundary; I cannot fix it — the fix is M-004 F-013 and the `due_stage` field is QA-owned (`qa/acceptance-map.json:20`) | grep `max_batches|sop.updated` in `app/` = 0 hits — confirmed; nothing on this surface to review |
| Blocker AC-24 (persisted closed set) | **Accepted**, reclassified into my surface as **R-3** above; the enforcement (CHECK / repository guard) is M-002 F-006 code outside M-003 and the `due_stage` line (`qa/acceptance-map.json:25`) is QA-owned | `db.py:25-28`, `repository.py:161-163` read by me |
| Contradicted AC-7 oracle; corroborated C6 claims | **Confirmed** by my own read: check 3 is now split (code path PASS, oracle INVALID) instead of implying the mapped test proves the control; owner qa-engineer/M-004. C6 claims re-verified unchanged | `test_test_architect.py:214` vs `:215`; `secret_masker.py:34,37-43`, `parsers/__init__.py:44-48` |
| Manifest gap (module suite not gate-declared) | **Confirmed and folded into my evidence limit**; my closure oracle is not gate-executable until `white_box` declares it — owner qa-engineer | 0 `_gates.json` hits; evidence-audit R1 `MCP_E_INVALID_INPUT` |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none — no Critical/High; threat-model C1/C3/C4 hold on this tree (C1 through its code path, not its mapped test) | — | `cd services/agent-orchestrator && python -m pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py -q` → exit 0, 93 passed / 0 skipped (QA receipt; rerun owed by a shell-holding seat, gate-declarable only after the manifest fix) |
| R-1, R-2 | WO-f011 / dev | that suite plus `parse_source(None, …)` and a 1 KiB `source_type` case asserting `UnsupportedSourceError` with a bounded message |
| R-3 | M-002 F-006 | an out-of-set `source_type` write is refused (`IntegrityError` or a typed repository error), with the rejecting test case |

Confidence: medium — both changed files, the persistence path and the read-only runtime read line by line; no check executed by this seat. Journal line (outside my grant): `2026-12-08  security(M-003 w1 rework): diff [265.1]/[266.1] re-verified — placeholder values byte-identical, parse_source fail-closed with .source_type and no content in the message, runtime.py:119-120/129/138-139 the single masked egress. Evidence audit addressed: AC-19 routed to M-004 F-013 (0 hits in app/), AC-24 reclassified as R-3 (db.py:25-28 + repository.py:161-163, owner M-002 F-006), AC-7 oracle test_test_architect.py:214/215 contradictory and no longer cited as my evidence, module suite undeclared in _gates.json. 3 Low open; no Critical/High.`
