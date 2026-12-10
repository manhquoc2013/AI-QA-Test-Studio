---
feature-id: M-015
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-10T10:05:00Z
---
# Security review — M-015 Configuration Core, release candidate `23bd0a5bb`
## Scope
Surface: `app/settings/{registry,resolve,store}.py`, `app/api/settings_router.py` (7 routes), `app/api/server.py`, `app/api/events.py`, `app/storage/migrations.py` (v6), `tests/test/test_settings_*.py`. Checklist: OWASP ASVS 5.0 **Level 2** (V2/V4/V6/V8/V13/V14/V16); Top 10:2025 as a coverage check. GenAI LLM Top 10 2026 — no category reached: M-015 stores refs and never resolves them (`resolve_secret` has no call site in `app/settings/**` or `settings_router.py`).
Product at this HEAD is identical to `5a4b4fe85`; the two later commits are tests, reports and the gate declaration, so every line citation below was re-checked against the tree at `23bd0a5bb`. Boundaries: TB-1 operator→`/settings*`→store→SQLite; TB-2 row→`$secret`→credential store (never crossed); TB-3 process↔DB file; TB-4 v6 DDL over a live DB.
Out of scope, stated not fixed: `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` is red because `apps/desktop-ui/src/types/sop.ts` (M-020) still lists 7 event names while `events.py` carries 8; design §7(a) makes it a release-gate item owned by `software-project-manager`. Also out: M-016 keyring, RBAC (Q-04), OS file permissions, `apps/**`. Supply chain: no dependency or build change — **unverified, not clean** (no advisory feed in this seat).
## Verification
**This seat holds no command-execution tool** (`tool_search` for shell/terminal/pytest returns none), so nothing below was executed by me — the runs are quoted: `docs/intel/_gates.json:48-51` declares exactly `pytest …/test_settings_registry.py …/test_settings_resolve.py …/test_settings_api.py` plus `test_ext_migration_v4.py`, recorded green as **35 + 5**; `qa/07-qa-report-w2.md` records `35 passed` (exit 0) and `check_layers: OK — 103 file(s)`. The static cross-check I could perform reconciles both: 33 `def test_` across the three settings files plus 1 `parametrize` (+2 cases) = 35, and 5 `def test_` in `test_ext_migration_v4.py`. Closure oracle for the owner: re-run both commands at `23bd0a5bb`.
## Controls (a)–(e)
- **(a) Gate.** One mount, `server.py:253` `include_router(settings_router, dependencies=[Depends(_require_settings_token)])`; fail-closed 401 + `WWW-Authenticate` at `:160-181` (no DB touch); `auth_required` `:244`. Seven routes `settings_router.py:190-196`; `test_settings_api.py:787-837` drives 7 routes × 3 header shapes to 401 with `statements == []`, positive control `:841-843`. No second `include_router` in `app/`, so nothing routes around it.
- **(b) No raw secret.** Secret keys accept only `{"$secret": …}` refs (`registry.py:143-164`) and every write passes the pre-write gate (`:225-245`); reads mask at `store.py:291-300`, `resolve.py:304`, `registry.py:323`; the event carries key/scope/revision only (`store.py:273-287`); `RAW_SECRET not in caplog.text` (`test_settings_api.py:607`). Audit is append-only by trigger (`migrations.py:348-351`), proven on a **separate** `sqlite3.connect` with appends still allowed (`test_settings_api.py:477-506`).
- **(c) Scope isolation.** `rows = conn.execute(_LAYER_ROWS, (ctx.workspace_id, ctx.project_id))` (`resolve.py:214`) — a bound predicate, preceded by the project-existence check (`:156-166`); a caller presenting `P1` cannot read `P2`.
- **(d) v6 DDL.** Static tuple `migrations.py:325-354`; the only interpolation is `PRAGMA user_version = {target}` over our own int (`:415`, with the reason in the comment at `:414`); newer-DB guard `:400-403`; `projects_clear_app_settings` `:352-353` runs inside `_delete_project_tx`'s transaction (`repository.py:1003-1013`), and `app_settings` has no DELETE trigger while `recursive_triggers` is never set (`db.py:11-16`).
- **(e) ETag/If-Match.** Read-compare and write live in one callback (`store.py:180-186`) executed under `BEGIN IMMEDIATE` on the single writer (`repository.py:1171-1179`), so concurrent PUTs serialize and at most one sees `wanted == current_revision`; `_publish` fires only after commit (`store.py:214,257`).
## Threat model — TM-1..TM-6 on this revision
| TM | State | Evidence |
|---|---|---|
| TM-1 gate | **closed** | `server.py:160-181,244,253`; `settings_router.py:190-196`; `test_settings_api.py:787-837` |
| TM-2 deny-list | **closed** | AC amended (`_features/F-056-settings-api-audit/feature-brief.md:41`); refusal via `parse_secret_ref` (`registry.py:152-161`); `secrets.py:26-27` unchanged |
| TM-3 literal defaults | **closed** for `secret=True` | `registry.py:291-298` refuses at build, `:323` masks; `resolve.py:304` masks the default branch — bounded by F-3 |
| TM-4 project delete | **closed** | `migrations.py:352-353`; `repository.py:1003-1013`; `db.py:11-16` — bounded by F-2 |
| TM-5 `secret_literal` | **closed** | `registry.py:225-245` → 422 (`settings_router.py:238-239`); `_show` masks (`:220-222`); `sid = … str(scope_id)` (`resolve.py:136`) keeps a non-string body value from raising |
| TM-6 actor | **closed** | Router never passes `actor` (`settings_router.py:149-155,184`); `DEFAULT_ACTOR` (`store.py:37,162`) |
## Known Low findings — re-derived, all still open
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| F-1 **open** | TB-3 | Audit masking keyed to the current catalog; a `$secret` row whose key left the registry returns its locator. (CWE-200) | `AV:L/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N` — **Low** | `store.py:291-300`, `except UnknownSettingKey: secret = False` (`:294-295`); needs a registry edit plus the token; locator, not credential. Oracle: `GET /settings/audit` returns `{"$secret":"&lt;scheme&gt;://***"}` for a removed key. | Mask whenever the row **is** a `{"$secret": …}` object | backend-developer |
| F-2 **open** | TB-3 | Cleanup trigger deletes project settings with no audit row. (CWE-778) | `AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N` — **Low** | `migrations.py:353` vs the audited path `store.py:243-254`; same local operator (Q-04). Oracle: delete a project with one project-scope row ⇒ 1 audit row, `new_value_json IS NULL`. | `INSERT … SELECT` into the audit inside the trigger | backend-developer |
| F-3 **open** | TB-2 | Boot refusal covers only `secret=True`; a non-secret `default` shaped like a credential is emitted by `schema()`. (CWE-200) | `AV:N/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N` — **Low** (downgraded from `VC:H`: needs a code change to exist) | `registry.py:291-298` guard, `:323` unmasked branch; `/settings/schema` is behind the token. Oracle: `SettingKey(key="x", type="string", default="sk-live-…")` raises at `create_app`. | `assert_clean_text(canonical_json(default))` on every default | backend-developer |
| F-4 **open** | TB-1 | `auth_required` derives from a lifetime fact, so an embedder injecting a connection without a token serves `/settings*` open. (CWE-1188) | as-is **Low**; if reachable `AV:L/AC:L/AT:P/PR:N/UI:N/VC:H/VI:H/VA:L` — **High**, downgraded on unreachability: every `create_app(` call site is under `tests/` except `server.py:373`, which injects nothing | `server.py:244`. Oracle: `create_app(connection=c)` without a token ⇒ 401 on all 7 routes. | `allow_unauthenticated: bool = False` | backend-developer |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Weak/bare `If-Match` accepted (`W/"3"`, `3`) where RFC 9110 §13.1.1 wants strong comparison | The value must still equal the stored revision and no intermediary rewrites validators on loopback; worst case a 204/409, never a lost update. Strict `"<n>"` only is the recommendation. | `settings_router.py:219-233`; `store.py:183-185` |
| A read can observe the writer's uncommitted row on the shared connection | One local user, no privilege boundary; worst case a 409 against a revision that rolls back — availability, not confidentiality; flagged for the code reviewer. | `db.py:124`; `repository.py:1171-1179` |
| CSRF / DNS rebinding, or SQL injection through `key`/`scope`/`scope_id`/`before`/`limit` | Bearer is mandatory on all seven routes with no CORS middleware registered; every predicate is bound and only our own int is interpolated. | `server.py:160-181`; `store.py:180-181`; `resolve.py:214`; `migrations.py:414-415` |
| Audit mutation through a direct `sqlite3` connection | `BEFORE UPDATE/DELETE … RAISE(ABORT)` proven on a separate connection. Limit: the DB-file owner can `DROP TRIGGER` — same OS user, accepted. | `migrations.py:348-351`; `test_settings_api.py:477-506` |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — | — | None: no Critical/High open; F-1..F-4 are Low, each with an owner and an oracle above, and carry as `should-fix`. |
## Residual risk accepted
Non-secret keys may still hold a credential shape no masker rule recognises (ADR-006 is pattern-based — key typing is the real control); the workspace layer survives a project delete by OD-1; audit rows vanish only if the DB-file owner issues DDL.
