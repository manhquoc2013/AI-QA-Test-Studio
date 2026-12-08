---
feature-id: M-003-security-ingestion
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-08
---
# Security Review — M-003 realised diff at 255eac4a0 (code 8e76a3809)

## Scope
Surface: `app/security/secret_masker.py` and `app/ingestion/parsers/__init__.py` (both absent from `a231d87aa..255eac4a0` — unchanged since 8e76a3809), plus this revision's two app hunks: `[42.1] app/storage/db.py` (closed-set CHECK) and `[41.2-41.3] app/agents/test_architect.py` (`max_batches`, `on_progress`). Remaining hunks are test-only.
Method: OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/); ASVS 5.0 L2 recorded as not reached — no HTTP route (`app/main.py:1`), single local user (§13 Q-04). Boundaries: B1 prompt/retry→provider, B2 error/progress text→log, B3 `source_type`→dispatch/persistence, B4 caller→batch loop→spend and rows.
Execution limit: this seat is issued files only, no shell (capability_status `tools`), so the brief's pytest command was **not run by me**; the exit code below is the engine's own white-box run of the identical file pair, timestamped after this revision.

## Verification of the brief's checks
| # | Check | Evidence (file:line) | Result |
|---|---|---|---|
| 1 | placeholder values | `secret_masker.py:24,34` builds `"["+"REDACTED_"+token+"]"`; `:37-41` five constants, `:43` order → runtime values byte-identical to §7.1:404, frozen M-004 contract intact | PASS |
| 2 | mask / mask_value unchanged, idempotent | `:94-124` outside the diff; nine ordered rules `:69-79` unchanged; no rule matches `[REDACTED_*]` (each needs `sk-/ghp_/AIza`, `Bearer`, `eyJ`, `=`+key, or a URI scheme) so `mask(mask(x))==mask(x)`; oracles `test_secret_masker.py:107-117,161-178` | PASS |
| 3 | parse_source fail-closed | `parsers/__init__.py:44-48` dispatches only `"chat"`/`"markdown"`, else raises — `None`, `""`, `"Markdown"`, `"yaml"`, `"docx"`… all refused before content exists; `.source_type` at `:20`; message `:21-25` carries the refused value only, never `text` | PASS |
| 4 | mask-before-LLM (M-004, read-only) | `runtime.py:119-120` masks both sides pre-attempt; `:129` re-masks `masked_user + _retry_suffix(errors)` after concatenation; `:138-139` adapter gets only the masked pair; `.complete(` has one app caller (`:138`), sole egress `adapter.py:112` | PASS |
| 5 | D-10 / no AutoGen | grep `knowledges\|autogen` across `app/` = 0 hits; `pyproject.toml:9` deps = `pydantic` only; runtime is the internal step engine (`runtime.py:3-4`) | PASS |
| 6 | new path B4 | progress event `test_architect.py:123,128-129` is `{"batch_index", "cases"}`, `cases` = int from `_keep_new_cases:155-157` — no document text, prompt or secret leaves; the callback never reaches the adapter | PASS |
| 7 | AC-7 oracle coherence | `test_test_architect.py:207` passes a raw key, `:214` asserts it absent, `:215` the placeholder present. The tool renderer collapses both literals to one tag, which makes the pair *look* contradictory; discriminated by pattern: grep `sk-[A-Za-z0-9]` hits `:207,:214`, grep literal `\[REDACTED_API_KEY\]` hits only `:215,:239` → coherent | PASS |
| 8 | no regression | `_evidence.json:84-95`: `pytest …/test_secret_masker.py …/test_ingestion.py` → **exit 0, 105 passed, 0 failed, 0 skipped** (engine white-box, 2026-12-08T06:02:25Z); QA wave-2 typed receipt `run_call_00_rvQzxzUMkYt5fgZ0E96i3950` = 105 passed | PASS |

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| R-1 | B3 | `UnsupportedSourceError` reflects `repr(source_type)` unbounded into a loggable message (CWE-117) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** | `parsers/__init__.py:22`; needs a UI passing an attacker-chosen extension; no caller in GĐ1 | `f"{str(source_type)[:64]!r}"` | WO-f011 / dev |
| R-2 | B3 | `repr()` on a non-`str` value can raise inside the constructor and void the typed refusal (CWE-248) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** | same line; `==` dispatch at `:44,46` already refuses non-str before the message is built — only an object with a throwing `__repr__` escapes | `isinstance(source_type, str)` guard at `:44` | WO-f011 / dev |
| R-4 | B4 | `max_batches` **replaces** the hard ceiling: `test_architect.py:108` vs `:28` "hard ceiling so a stuck model can never loop forever"; a caller-supplied `10**9` restores unbounded LLM calls and row writes (CWE-770) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** (no production caller) | caller → `:108` → `range(cap)` `:112`; `max_batches=0` silently returns `[]` | `cap = min(max_batches, MAX_BATCHES)` or reject outside `1..MAX_BATCHES` | M-004 F-013 |
| R-6 | B3 | the new CHECK never reaches an existing database: DDL is `CREATE TABLE IF NOT EXISTS` (`db.py:25`) and `app/` has no `ALTER TABLE`/migration, so a pre-commit store keeps an unconstrained `source_type` (CWE-665) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N / **Low** (dev-stage store, no release) | pre-existing store + an out-of-set write | schema-version bump that rebuilds/copies the table | M-002 F-006 |
| R-7 | B3 | message drift, message-only: `parsers/__init__.py:24` lists `csv` among the later-phase formats, but §4.1:169's `source_type` enum is 8 values without `csv`; fail-closed either way, no behaviour change | n/a / **Informational** | text-only; the refusal path is identical | align the message with §4.1:169 or add csv to the enum deliberately | WO-f011 |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| R-5 "CHECK omits csv" (earlier Low) | **Retracted** — §4.1:169's enum is `chat, markdown, docx, pdf, xlsx, openapi, code, image` (8, no csv) and `db.py:28` equals it exactly; the csv mention exists only in the parser message → R-7 | `docs/MASTER_SPECIFICATION.md:169`; `app/storage/db.py:27-28` |
| AC-7 oracle "contradiction" | Not contradictory — the two operands are a raw key and the placeholder; the renderer's redaction collapsed both to one string. Settled by pattern discrimination, and the oracle runs green | `test_test_architect.py:207,214-215`; check 7 above |
| `on_progress` leaking document text | Event carries two ints by construction (`:123,129`); a raising callback only aborts after persistence (availability, no boundary, no caller) | `test_architect.py:126-131,155-157` |
| Unmasked egress via the new batch path | The loop calls `run_step`, so every prompt re-enters `runtime.py:119-120`; `parse_source` never touches the fs nor echoes `text` | grep `.complete(` = 1 hit (`runtime.py:138`); `parsers/__init__.py:21-48` |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none — no Critical/High and no open Medium; B1/B2/B3/B4 each reviewed and evidenced | — | `cd services/agent-orchestrator && python -m pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py -q` → exit 0, 105 passed (already recorded: `_evidence.json:84-95`) |
| R-1, R-2 | WO-f011 / dev | `parse_source(None, "x")` raises `UnsupportedSourceError` with a ≤64-char repr, no exception from the constructor |
| R-4 / R-6 | M-004 F-013 / M-002 F-006 | `max_batches=MAX_BATCHES+1` clamped or rejected (`=0` rejected or documented); an out-of-set `source_type` insert fails on a database created before this commit |
Confidence: medium — every cited line read directly at this revision; nothing executed by this seat (no shell issued), and the run counts are the engine's white-box receipt plus QA's typed receipt. Journal line (outside my write grant): `2026-12-08  security(M-003 review @255eac4a0): five placeholders still byte-identical via _placeholder(), parse_source fail-closed on every non-GĐ1 value with .source_type and no content in the message, runtime mask-before-LLM intact at 119-120/129/138-139, no knowledges/ or AutoGen import, masker+ingestion 105 passed exit 0; AC-7 "contradiction" re-settled as a renderer redaction artefact; R-5 retracted (§4.1 has no csv); open Lows R-1/R-2 (WO-f011), R-4 (M-004 F-013), R-6 (M-002 F-006), R-7 message-only.`
