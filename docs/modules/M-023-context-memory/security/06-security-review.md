---
feature-id: M-023
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-21
---
## Scope
Mode: review of the realized **F-081 Project Memory** change at revision `484e4a39c0e62d3dfb86db7f6e6603439060b285` (commits `08e442494` + `484e4a39c`): `changes_walkthrough` hunks `[27.1]`, `[28.1]-[28.4]`, `[29.1]-[34.3]`, `[40.1]-[43.1]`; new files read in full: `app/memory/{__init__,errors,settings,store,recall}.py`, `app/api/memory_router.py`; `app/storage/migrations.py:440-704`, `app/api/server.py:236-260`, `app/security/secret_masker.py:1873-1910`. Inputs: `security/03-threat-model.md` (T1–T7, SR-1..SR-8, 2026-12-21), `design/00-design-plan.md`, `dev/05-dev-w1-context-memory.md`, `qa/07-qa-report-w1.md`. Baseline F-080 unchanged (`context_compression.mode=off`).
Checklist: **OWASP ASVS 5.0 Level 2** (V1 encoding/SQLi, V2 validation, V4 API, V8 authorization/project isolation, V13 config, V14 data protection, V16 errors); **OWASP GenAI LLM Top 10 2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) — `.memory` has no production caller (`recall` not wired into `AgentRuntime`/`context_compression`), model surface not crossed; **OWASP Top 10:2025** coverage only (A01/A03/A05 reached; no new deserializer, dependency or network boundary). STRIDE re-checked per boundary B1–B6.
Trust boundaries traced: **B1** HTTP loopback → `include_router(memory_router, dependencies=[Depends(_require_settings_token)])` (`server.py:452`) → `_require_settings_token` (`server.py:240-260`, 401 before handler body) → per-route guard chain (`memory_router.py:89-92,119-122,131-132,141-143`); **B2** body → SQL/FTS5 (every value `?`-bound: `store.py:182-212,254-316,342-367,377-395,411-430`; `recall.py:61-71`; `_fts_query` `store.py:136-139`); **B3** secrets `mask()` → fingerprint/INSERT/FTS (`store.py:91-105,244-248,280-296,320,368,433`; `recall.py:77`); **B4** settings/caps (`settings.py:26-102`; `server.py:148-150`; `registry.py:371` `DEFAULT_SETTING_KEYS == ()`); **B5** migration (`migrations.py:36,588-663,694-702`); **B6** recall output (`recall.py:30-83`, no caller in `app/`).
Out of scope: F-080 compression internals (unchanged; oracles green), M-003 masker pattern completeness (frozen), desktop UI/Rust (no change), provider retention, SQLite at-rest encryption (Q-07 posture), git-history secret scan (no shell — **not checked**). Brief lists no canonical intel → no intel-drift.
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 vector and severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| L-1 | B1/B2 | Deeply nested JSON body raises `RecursionError` inside `json.loads` and is not caught, answering 500 instead of 422 (CWE-674, CWE-400) | AV:L/AC:L/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:L — **Low** | `memory_router.py:63-68` catches only `UnicodeDecodeError/ValueError`; a ~4 KB body `"["*2000+"]"*2000` is under the 256 KiB cap and hits the stdlib scanner. Preconditions: valid bearer token + `memory.enabled=true`; no state change, no echo, no leak; parsed provenance is still depth-bounded (`store.py:80-88`, `RecursionError`→422 at `store.py:103-104`). Threat model T6 is Low; non-blocking. | Add `RecursionError` to the parse `except` at `memory_router.py:65` → `MemoryError("INVALID_ARGS")` (422). | backend dev wave 1 |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Raw secret reaches DB/FTS/response (T1) | Closed: content and provenance pass `mask()` before fingerprint, INSERT and FTS; every returned row re-passes `mask_value`; errors are content-free | `store.py:91-105,244-248,280-296,320,368,433`; `recall.py:77`; `errors.py:17-23`; `test_memory_zero_leak.py:386-609` (response, row, FTS, SQLite/WAL bytes) |
| SQL / FTS5 injection (T2) | Closed: every value bound `?`; `q` tokens double-quoted with `"`→`""`; `OperationalError` → 422; `kind` checked against `KINDS` before SQL | `store.py:136-139,233-234,333-334,342-367`; `recall.py:50,61-73` |
| Ungated / fail-open routes (T3) | Closed: mounted once behind the dependency; disabled 403 before body/DB; empty catalog fails closed | `server.py:452,240-260`; `memory_router.py:81-83,89,119,131,141`; `settings.py:83-86`; `registry.py:371` |
| Cross-project read/write (T4) | Closed: every SELECT/UPDATE carries `project_id = ?`; `supersedes` resolved `id = ? AND project_id = ?` → 404; DELETE/feedback touch only the addressed id (+ its FTS doc) in one tx | `store.py:254-267,309-313,342-367,377-395,411-430`; `recall.py:62-69` |
| Opt-in / cap bypass (T5) | Closed: 3 non-secret keys (bool false; int 5 min 1; int 800 min 1), fail-closed ladder, ceiling `min(max_tokens, recall_max_tokens)`, confidence clamp, non-bool `helpful` → 422 | `settings.py:26-102`; `server.py:148-150`; `recall.py:39-58,74-82`; `store.py:406-407,419-420` |
| Migration half-state / duplicate FTS (T7) | Closed: `SCHEMA_VERSION=9`, step only in `_LADDER[9]`, inside `BEGIN IMMEDIATE` with rollback; column/tokenizer guards + `IF NOT EXISTS`; steps 1..8 unchanged | `migrations.py:36,588-663,694-702`; `test_memory_migration_v9.py:215-498` |
| Recall poisoning into an LLM prompt | `recall` has no production caller; `app.memory` is imported only by `memory_router.py` and `server.py` | grep over `app/` (12 matches, none in `runtime.py`/`context_compression.py`) |
| Existence oracle on DELETE/feedback | Single bearer token authorizes every project; disabled returns 403 for any id | `memory_router.py:131,141` |
| F-080 oracle edited in this diff | Additive composition assertion only (adds `MEMORY_SETTING_KEYS` to expected set); no assertion weakened | `test_context_compression.py:954-998` |
| Literal secrets in git history / `knowledges/` | No shell this seat holds — **not checked** | declared gap |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| SR-1 | backend dev wave 1 | **Closed** — evidence row T1; 4 tests in `test_memory_zero_leak.py` incl. DB/FTS/WAL raw-literal scan and mask-stable responses. |
| SR-2 | backend dev wave 1 | **Closed** — bound `?` everywhere, quoted-token MATCH, `OperationalError`→422, `kind` pre-check (`store.py:136-139,233-234,333-334,356-359`; `recall.py:50,72-73`). |
| SR-3 | backend dev wave 1 | **Closed** — `server.py:452` mount, 401 before body, guard order 403→404→413→422 in all four handlers; default app 403/0 rows. |
| SR-4 | backend dev wave 1 | **Closed** — project predicate on every statement; cross-project `supersedes` 404; DELETE nulls `superseded_by` referrers in the same tx (`store.py:385-394`). |
| SR-5 | backend dev wave 1 | **Closed** — `MEMORY_SETTING_KEYS` (`settings.py:26-58`), shipped once (`server.py:148-150`), `DEFAULT_SETTING_KEYS == ()`, reader defaults on None/unknown/error, disabled `recall` returns `[]` before touching the connection (`recall.py:39-40`). |
| SR-6 | backend dev wave 1 | **Closed for design scope** — 256 KiB streamed cap → 413 (`memory_router.py:51-58`), JSON-object check, `KINDS`, content ≤16 000, confidence 1..10 non-bool, tz-aware ISO-8601 normalized to `Z`, provenance object + depth ≤8 + `RecursionError`→422; remaining pre-parse case tracked as L-1 (Low). |
| SR-7 | backend dev wave 1 | **Closed** — `migrations.py:615-650` inside `migrate()` `BEGIN IMMEDIATE`/rollback (`:694-702`); 5 tests in `test_memory_migration_v9.py` incl. rollback to v8 and retry. |
| SR-8 | backend dev wave 1 | **Closed** — imports limited to stdlib + `app.security.secret_masker` + `app.settings.registry` + `app.memory`; no dependency, no ML/vector table, no runtime wiring; dev receipts: oracle trio 37/37, 12-file pin 86/86, F-080/settings 60/60, `check_layers.py` OK (202 files), `ruff` exit 0; F-081 brief still `status: proposed` (`feature-brief.md:6`). |
| L-1 | backend dev wave 1 | Add `RecursionError` to `memory_router.py:65`; check: authenticated POST with body `"[" * 2000 + "]" * 2000` on an enabled memory app returns 422 `INVALID_ARGS` with 0 rows changed (not 500). |

Carry-forward: no Critical/High/Medium open; every in-scope boundary B1–B6 reviewed; only open item is Low L-1 (residual risk: an authenticated loopback caller holding the per-launch token can elicit a 500 on a 4 KB body; no state change, no disclosure). Non-security note for designer/BA: DELETE/feedback gate on the global `memory.enabled` layer only (dev-summary assumption; fails closed). F-080 and M-017 untouched.
