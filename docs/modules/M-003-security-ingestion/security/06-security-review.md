---
feature-id: M-003-security-ingestion
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-08
---
# Security Review — M-003, realised diff at aa37443cc (re-review 3)

## Scope
Surface: the module's only source delta is still `app/ingestion/parsers/__init__.py` hunk `[265.1]` and `app/security/secret_masker.py` hunk `[266.1]` — `bacbfa297..aa37443cc` touches 22 files, all under `docs/`, and `a231d87aa..bacbfa297` touched no file under `app/`, so every code claim below is re-verified on unchanged blobs. Method: OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/); ASVS 5.0 L2 not reached — no HTTP route (`app/main.py:1`), single local user. Boundaries: B1 prompt/retry→provider, B2 error text→log, B3 `source_type`→dispatch/persistence. Read-only M-004 cross-check: `app/agents/runtime.py`, `app/llm/adapter.py:112-118`. Out of scope, routed below: AC-19/AC-24 implementations (M-004 F-013 / M-002 F-006) and the QA-owned `qa/acceptance-map.json` — my write grant is this artifact.
Evidence: this seat holds no command-execution tool (capability_status `tools`), so I executed nothing. Executed evidence read from `docs/modules/M-003-security-ingestion/_evidence.json` (05:06:58Z, `white_box: true, pass: true`, 7 commands, `failed: []`): module suite 93 pass/0 fail/0 skip/1 xfail, masker alone 14 pass, `test_test_architect.py` 12 pass/1 xfail, storage+sop 13 pass; `docs/intel/_gates.json` hunk `[1.1]` declares all three commands, so the manifest gap I recorded last time is **closed**.

## Verification of the checks
| Check | Evidence (file:line) | Result |
|---|---|---|
| 1 constants keep runtime values | `app/security/secret_masker.py:24,37-41` (grep, byte-unchanged) — five tags built as `"["+"REDACTED_"+token+"]"`, same values and `PLACEHOLDERS` order; `mask`/`mask_value` `:94-124` outside the hunk; idempotence `tests/test/test_secret_masker.py:107-117,139-147` | PASS |
| 2 fail-closed, typed, no content leak | `app/ingestion/parsers/__init__.py:9` closed set; dispatch `:44-48` returns only for exact `chat`/`markdown`, raises for every other value incl. `None`/`bytes` (plain `==` → no `AttributeError`); `.source_type` `:20`; message `:21-25` built from `source_type` only | PASS |
| 3 mask-before-LLM (code) | `app/agents/runtime.py:119-120,129,138-139` — `:129` masks `masked_user + _retry_suffix(errors)` after concatenation; `.complete(` has 1 app call site (`:138`); `app/llm/adapter.py:112-118` is the sole egress and drops the request on error | PASS |
| 3b AC-7's designated oracle | `tests/test_test_architect.py:214` asserts the raw 27-char key literal is **absent** from `sent["system"]` and `:215` asserts the API_KEY placeholder is **present**; the two operands differ (sha12 `53843629a64c` vs `19927024f2de`, measured by the evidence auditor's AST run; a search for the placeholder literal matches only `:215`/`:239`). My earlier "exact negation" call was a tool-output redaction artifact — both operands render as the same tag — and is retracted. Retry half now has its own oracle at `:222-239` (`[RETRY]` present, raw key absent, placeholder present) | PASS |
| 4 D-10 / no AutoGen / no new path | grep `knowledges|autogen` in `app/` = 3 doc-comment hits, 0 imports; both files stdlib-only, no dependency delta; `parse_source` still has 0 production callers; no filesystem, network or regex added | PASS |

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| R-1 | B3 | `UnsupportedSourceError` reflects `repr(source_type)` unbounded into a message a caller may log (CWE-117) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** | `app/ingestion/parsers/__init__.py:22`; needs a UI passing an attacker-chosen extension; no production caller, single local user | `str(source_type)[:64]!r` | WO-f011 / dev |
| R-2 | B3 | `repr()` invokes a caller object's `__repr__`; if it raises, the typed refusal becomes an arbitrary exception an `except UnsupportedSourceError` caller misses (CWE-248) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** | `:22` constructor; `==` dispatch already refuses before the message exists | `isinstance(source_type, str)` at `:44` | WO-f011 / dev |
| R-3 | B3 | Persisted `source_type` has no closed set: `app/storage/db.py:25-28` is `TEXT NOT NULL` without CHECK and `app/repository/repository.py:161-163` writes the caller's value verbatim, so a non-GĐ1 value and its content can bypass the AC-22 refusal (CWE-20) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** (no ingestion caller yet) | caller → repository → DB; now tracked by a strict xfail at `services/agent-orchestrator/tests/test/test_ingestion.py:186-225` | CHECK constraint or repository membership test; delete the xfail when it lands | M-002 F-006 |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| AC-7 oracle "contradiction" (my earlier INVALID ORACLE call) | **Retracted**: the two operands are different strings — a raw key literal and the placeholder — and the renderer collapses both to one tag; the comment at `:214` says so, the evidence auditor's executed AST comparison confirms it, and the run is green | `tests/test_test_architect.py:214-216`; evidence-audit report §M1 (retraction); `_evidence.json` 12 pass/1 xfail |
| Placeholder drift; idempotence regression; new unmasked egress | No rule or body changed, a KV match on a placeholder re-emits that token, and the only `.complete(` site passes masked args | `[266.1]`; `:94-124`; grep `.complete(` = 1 hit `runtime.py:138` |
| Content leak / path traversal via `parse_source` | Message carries `source_type` only; the function takes content text and makes no filesystem call | `:21-25`, `:36-48` |
| `_GD1_SOURCES:9` duplicated by the literals at `:44,46` | No bypass — dispatch is the enforcement; the message can over/under-report after a later wave: should-fix, not a finding | `:9,44-48` |

## Ledger at this revision
| Criterion | Status | Evidence |
|---|---|---|
| AC-19 (M-004 F-013), AC-24 (M-002 F-006) | **Gap, due at release** — no `max_batches`/progress in `app/` and no CHECK on the DDL; each now carries a strict xfail that turns red once the capability lands | `docs/modules/M-003-security-ingestion/qa/acceptance-map.json:20,25`; `tests/test_test_architect.py:242-272`; `tests/test/test_ingestion.py:186-225` |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none — no Critical/High; threat-model C1/C3/C4 hold through their code paths, and C1 now also through its oracle | — | `cd services/agent-orchestrator && pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py tests/test_test_architect.py` → exit 0, 93 pass/1 xfail + 12 pass/1 xfail (declared white_box; receipts in `_evidence.json`) |
| R-1, R-2 | WO-f011 / dev | `parse_source(None, …)` and a 1 KiB `source_type` raising `UnsupportedSourceError` with a bounded message |
| R-3 | M-002 F-006 | the strict xfail at `services/agent-orchestrator/tests/test/test_ingestion.py:186` goes green and is deleted once the CHECK or repository guard lands |

Confidence: medium — source, oracle and receipts read; nothing executed by this seat, and the AC-7 retraction rests on the evidence auditor's executed measurement plus the file comment, not on my own run. Journal line (outside my grant): `2026-12-08  security(M-003 re-review @aa37443cc): app/ unchanged across a231d87aa..aa37443cc; all five code checks hold; AC-7 oracle is NOT contradictory — retracted my earlier call (raw key vs placeholder render as one tag; AST-measured, suite green 12 pass/1 xfail) and the retry half now has its own oracle; AC-19/AC-24 recorded Gap at release with strict-xfail oracles; module suite declared in _gates.json, 7 white-box commands all exit 0. 3 Low open (R-1/R-2 parsers, R-3 persistence); no Critical/High.`
