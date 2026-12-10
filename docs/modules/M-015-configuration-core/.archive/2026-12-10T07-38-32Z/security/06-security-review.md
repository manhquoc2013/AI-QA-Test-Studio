---
feature-id: M-015
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-10T09:12:00Z
---
# Security review — M-015 Configuration Core (realised code at rev `5a4b4fe85`, re-review)
## Scope
Surface: `app/settings/{registry,resolve,store}.py`, `app/api/settings_router.py` (7 routes), `app/api/server.py`, `app/api/events.py`, `app/storage/migrations.py` v6. OWASP ASVS 5.0 **Level 2** (V2/V4/V6/V8/V13/V14/V16); Top 10:2025 as a coverage check. GenAI LLM Top 10 2026 — no category reached: M-015 stores refs and never resolves them (`resolve_secret` has no call site in `app/settings/**` or `settings_router.py`).
Delta since `50e046e72`: `store.py:169,227` (key resolved before `write_tx`), `resolve.py:180-190` (empty workspace id refused), tests. Re-read in full this pass: `store.py`, `resolve.py`, the gate (`server.py:160-181,238-253`), the route table (`settings_router.py:190-196`) and `SEVEN_ROUTES` (`test_settings_api.py:787-837`). Boundaries: TB-1 operator→`/settings*`→store→SQLite; TB-2 row→`$secret`→credential store (never crossed); TB-3 process↔DB file; TB-4 v6 DDL on a live DB. Out of scope: M-016 keyring, M-020, RBAC (Q-04), OS file permissions, `apps/**`. Supply chain: no dependency or build change in this diff — **unverified, not clean** (no advisory feed available here). I hold no shell: quoted test outcomes are from `qa/07-qa-report-w2.md` or test bodies I read, not executed by me. KB query (`architecture`, write ordering) returned no relevant entry; claims below are source-traced.
## TM disposition on this revision (TM-1..TM-4 carry the F-item that bounds them)
| TM | State | Evidence |
|---|---|---|
| TM-1 gate | **closed** | `server.py:160-181` fail-closed 401 + `WWW-Authenticate: Bearer` before any handler; `:244` `auth_required`; single mount `:253`; all 7 routes `settings_router.py:190-196`; `test_settings_api.py:787-837` drives 7 × 3 header shapes to 401 with `statements == []` on the traced connection, then a positive control at `:841-843`. No second `include_router` in `app/`, no route re-registers `/settings*`. |
| TM-2 deny-list | **closed** | AC amended (`_features/F-056-settings-api-audit/feature-brief.md:41`); refusal is `parse_secret_ref`'s (`registry.py:152-161`); `secrets.py:26-27` unchanged. |
| TM-3 literal secrets | **closed** for `secret=True` | `registry.py:291-298` refuses a non-ref default at build, `:323` masks; `resolve.py:304` masks the default branch. Bounded by F-3 (non-secret defaults). |
| TM-4 project delete | **closed** | `migrations.py:352-353` runs inside `_delete_project_tx`'s transaction (`repository.py:1003-1013`); no DELETE trigger on `app_settings`; `recursive_triggers` never set (`db.py:11-16`). Bounded by F-2 (no audit row). |
| TM-5 `secret_literal` | **closed** | `registry.py:225-245` → `SettingValueError("secret_literal")` → 422 (`settings_router.py:238-239`); `_show` masks echoes (`:220-222`). The new refusal is also a 422, and `sid = "" if scope_id is None else str(scope_id)` (`resolve.py:136`) means a non-string body `scope_id` cannot raise `AttributeError` → no new 500. |
| TM-6 actor | **closed** | Router never passes `actor` (`settings_router.py:149-155,184`); store stamps `DEFAULT_ACTOR` (`store.py:37,162`). |
## The ordering change (b), and why it opens nothing
The key is resolved before `write_tx` (`store.py:169,227`) **and still inside** the callback (`:173,232`): the pre-check is a refusal path only, so it can yield a false 422 but never a write for an unregistered key. `RegistryCatalog` is immutable and built once (`registry.py:266-267`; `server.py:200`), and the store holds that reference (`:248`), so a stale-allow is not constructible. Nothing a caller could skip moved out: `check_scope`, `_require_scope` and `validate_value` stay inside `_tx` (`store.py:174-176,233`), so an unlisted or unknown scope still cannot commit. Audit stays one row per change in the same transaction (`:197-210,249-254`), and `_publish` still runs only after `write_tx` returns (`:214,257`).
## Findings — F-1..F-4 on this revision
| ID | State | Boundary | Finding (CWE) | CVSS v4.0 | Evidence, preconditions, compensating controls | Owner / remediation |
|---|---|---|---|---|---|---|
| F-1 | **open** | TB-3 | Audit masking is keyed to the current catalog; a `$secret` row whose key left the registry returns its locator in clear. (CWE-200) | `CVSS:4.0/AV:L/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low** | `store.py:291-300`, `except UnknownSettingKey: secret = False` (`:294-295`); needs a registry edit plus the token; locator, not credential; live secret keys stay masked. | mask whenever the row **is** a `{"$secret": …}` object — backend-developer |
| F-2 | **open** | TB-3 | The cleanup trigger deletes settings rows with no audit row. (CWE-778) | `CVSS:4.0/AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — **Low** | `migrations.py:353` vs the audited store path `store.py:243-248`; same local operator (Q-04), nothing removed from the audit table itself. | audit `INSERT … SELECT` before the DELETE in the same trigger — backend-developer |
| F-3 | **open** | TB-2 | Boot refusal covers only `secret=True`; a non-secret `default` shaped like a credential is emitted by `schema()`. (CWE-200) | `CVSS:4.0/AV:N/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low** (downgraded from `VC:H`: needs a code change to exist) | `registry.py:291-298` guard, `:323` unmasked branch; `/settings/schema` is behind the token. | `assert_clean_text(canonical_json(default))` on every default at build — backend-developer |
| F-4 | **open** | TB-1 | `auth_required` derives from a lifetime fact, not a security one, so an embedder injecting a connection without a token serves `/settings*` open. (CWE-1188) | as-is **Low**; if reachable `CVSS:4.0/AV:L/AC:L/AT:P/PR:N/UI:N/VC:H/VI:H/VA:L/SC:N/SI:N/SA:N` — **High**, downgraded on unreachability: every `create_app(` call site is under `tests/` except `server.py:373`, which injects nothing. | `server.py:244`; add `allow_unauthenticated: bool = False` — backend-developer |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Weak/bare `If-Match` accepted (`W/"3"`, `3`) where RFC 9110 §13.1.1 wants strong comparison | The value must still equal the stored revision and no intermediary rewrites validators on loopback, so the worst case is a 204/409, never a lost update. Recommend strict `"<n>"`. | `settings_router.py:219-233`; `store.py:237-238` |
| A read can observe the writer's uncommitted row on the shared connection | One local user, no privilege boundary; worst case a 409 against a revision that rolls back — availability, not confidentiality; flagged for the code reviewer. | `db.py:124`; `repository.py:1166-1185` |
| CSRF / DNS rebinding on `/settings*` | Bearer mandatory on all seven routes, no CORS middleware registered, so a browser cannot attach the header and a preflight is refused. | `grep add_middleware` over `app/` = 0; `server.py:160-181` |
| SQL injection through `key`/`scope`/`scope_id`/`before`/`limit` | Every predicate bound; the only interpolated SQL is `PRAGMA user_version = {target}` over our own int. | `store.py:120-134`; `resolve.py:156-157,214`; `migrations.py:415` |
| Cross-project read by presenting a guessed `scope_id` | Existence check for projects plus a bound entry in `_LAYER_ROWS`: presenting `P1` cannot read `P2`. | `resolve.py:156-166,214` |
| Raw secret in a row, audit, log or response | Secret keys accept only refs; the pre-write gate runs on every write; the event carries key/scope/revision only. | `registry.py:143-164,225-245`; `store.py:273-287`; `test_settings_api.py:607` |
| Audit mutation through a direct `sqlite3` connection | `BEFORE UPDATE/DELETE … RAISE(ABORT)` proven on a **separate** `sqlite3.connect` (appends still allowed). Limit: the file owner can `DROP TRIGGER` — same OS user, accepted. | `migrations.py:348-351`; `test_settings_api.py:477-506` |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — | — | None: no Critical/High is open and F-1..F-4 are Low with owners; they carry as `should-fix`. |
