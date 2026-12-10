# M-015 Configuration Core — QA wave 2 (validation)

- **Build validated:** revision `23bd0a5bb2493ff88d29d5713e0b26284c63e45` ("test(M-015): declare the module's white-box suite and re-verify at 5a4b4fe85"), the validation revision of this dispatch.
- **Why not `50e046e72`:** the work order named `50e046e72` ("chore(candidate): M-015 validation candidate") as the build. It is an ancestor. `git diff --name-only 50e046e72 HEAD` shows two **product** files moved after it — `app/settings/resolve.py` and `app/settings/store.py` (the `5a4b4fe85` fix that refuses `unknown_key` and an invalid workspace scope before any transaction) — plus the five QA/security/review artifacts, `docs/intel/_gates.json`, and three test files. A receipt taken on `50e046e72` would therefore certify bytes that no longer exist, so every command below runs on `23bd0a5bb`. This is the only assumption this wave makes; `software-project-manager` can overturn it by naming a different revision.
- **The `50e046e72` criterion cannot be met green in a way that certifies anything** — a dispatcher-level conflict, not a QA choice. `git diff 50e046e72 5a4b4fe85 -- app/settings/store.py app/settings/resolve.py` shows exactly two hunks: `self._catalog.get(key)` added before `write_tx` in `put()` and `delete()`, and the `if not needle: raise ScopeError("invalid_scope_id", …)` guard at `resolve.py:180-189`. Consequences: today's suite at `50e046e72` is red on F-054-AC-4 (first statement there is `BEGIN IMMEDIATE`, the case asserts `statements == []`) and on F-055-AC-5's `workspace "/"` row (the v6 `scope_id=''` CHECK surfaces as a 500); that revision's own suite (32 cases, before the wave-2 oracles landed) is green but blind to both defects. Either receipt is honest and neither certifies the delivered build — the candidate's bytes are `5a4b4fe85`'s, and `23bd0a5bb` carries them unchanged. Recovery: accept this receipt for `23bd0a5bb`, or re-dispatch pinned to `23bd0a5bb`/`5a4b4fe85`.
- **Product bytes are the release candidate's:** `git diff --name-only 5a4b4fe85 HEAD` lists only `docs/intel/_gates.json`, `qa/07-qa-report-w2.md`, `reviewer/08-review-report.md`, `security/06-security-review.md`, `tests/test/test_settings_registry.py`, `tests/test/test_settings_resolve.py`. No product file differs between `5a4b4fe85` and `23bd0a5bb`.
- **Tree state:** `git status --porcelain -- services/ apps/` was empty when the receipts in §1.1–§1.4 were taken, so those runs measured revision `23bd0a5bb` byte for byte. The evidence-audit rework then changed **one test file only** — `tests/test/test_settings_registry.py` (§5.1–§5.2) — never a product file; §1.5 is the suite re-run on that test-strengthened tree.
- **Oracle inputs read:** `qa/07-qa-report-w1.md`, `qa/acceptance-map.json` (34 declarations, 21 AC ids), `design/00-design-plan.md` §6–§7, `security/03-threat-model.md` (TM-1…TM-6), `dev/05-dev-w1-configuration-core.md`, feature briefs `F-054`/`F-055`/`F-056` (AC texts), `apps/desktop-ui/src/types/sop.ts`, `app/api/events.py`, `app/storage/migrations.py`.

## 1. Command receipts (verbatim, current tree)

### 1.1 Settings acceptance suite — `cwd services/agent-orchestrator`

```
python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q
```
```
...................................                                      [100%]
35 passed in 2.05s
```
`Command exited with code 0.`

Re-run at the end of this pass on the same tree: `35 passed in 2.00s`, `Command exited with code 0.` A third confirmation run at the close of the pass: `35 passed in 2.04s`, `Command exited with code 0.` No progress mark `s`, `f` or `x` appears, so all 35 cases were executed and each is green. Verifier-tool receipt: `test_runner` run `run_call_00_6xJDg8abDdw0Id0jirof7216` → `35 passed, 35 total`, exit 0; ruff through `lint` → `All checks passed!`, exit 0; `check_layers.py` through `build` → exit 0.

### 1.2 Ruff on the M-015 product files — `cwd services/agent-orchestrator`

```
python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py
```
```
All checks passed!
```
`Command exited with code 0.`

### 1.3 Layer invariants — `cwd` repo root

```
python scripts/check_layers.py
```
```
check_layers: OK � 103 file(s) scanned, imports clean
```
`Command exited with code 0.` The byte between `OK` and `103` is an em dash that the Windows console code page renders as U+FFFD; the process prints `check_layers: OK — 103 file(s) scanned, imports clean`.

### 1.4 The foreign file the developer adapted to schema v6 — `cwd services/agent-orchestrator`

```
python -m pytest tests/test/test_ext_migration_v4.py -q
```
```
.....                                                                    [100%]
5 passed in 0.38s
```
`Command exited with code 0.` This is the migration suite the developer re-pointed at `SCHEMA_VERSION = 6`; it is green on this revision. Verifier-tool receipt: `test_runner` run `run_call_00_yyiymBxKqIomjlLL73yp3027` → `5 passed, 5 total`, exit 0.

### 1.5 Post-rework suite run (the two strengthened oracles) — `cwd services/agent-orchestrator`

After §5.1–§5.2 changed `tests/test/test_settings_registry.py` and nothing else:

```
pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q
```
```
...................................                                      [100%]
35 passed in 2.91s
```
Verifier-tool receipt: `test_runner` run `run_call_00_wNgfRvoJlfCugjZDdH9a9304` → `35 passed, 35 total`, exit 0. The count is unchanged because both changes strengthened assertions inside existing cases, not cases themselves. Final receipt across the whole declared white-box gate (these three files plus `test_ext_migration_v4.py`): `test_runner` run `run_call_00_ET_8ERUhemMoJvxgdqfJM1B7029` → `40 passed, 40 total`, exit 0 (`40 passed in 2.71s`); `ruff check tests/test/test_settings_registry.py` → `All checks passed!`, exit 0.

## 2. Every red in the battery, classified

| Red | Assertion text | Inside or outside M-015's gates | Owner |
|---|---|---|---|
| `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` | `>       assert names == list(WS_EVENT_NAMES)` → `E  AssertionError: assert ['session.sta...mpleted', ...] == ['session.sta...mpleted', ...]` / `E    Right contains one more item: 'settings.changed'` / `E  -     'settings.changed',`; summary `1 failed, 14 passed in 1.32s`, exit 1 | **Outside.** The failing side is `apps/desktop-ui/src/types/sop.ts` (M-020), whose `WS_EVENT_NAMES` still lists 7 names (`sop.ts:154-162`); the left side is M-015's 8-name tuple (`app/api/events.py:31-40`, `settings.changed` last). Design §7 F2 decision (a) makes that stale desktop list a **release blocker owned outside M-015**, not a wave-2 gate. | M-020 / release gate |

**Provenance of that block, stated rather than implied.** The dispatch note for this pass directs that the file not be re-run ("State it; do not fix it and do not run that file"), so the output above is the recorded run of the same battery on inputs that are byte-identical to this build, not a fresh execution in this pass. The identity is checkable, not asserted:

| Input | Blob at `5a4b4fe85` | Blob at `23bd0a5bb` |
|---|---|---|
| `services/agent-orchestrator/tests/test/api/test_ws_bridge.py` | `174740fc9b3e94f96033cc6ff22a1351a150abcd` | `174740fc9b3e94f96033cc6ff22a1351a150abcd` |
| `apps/desktop-ui/src/types/sop.ts` | `d236eae1d03911643eb2cedefaf68b076e85875a` | `d236eae1d03911643eb2cedefaf68b076e85875a` |
| `services/agent-orchestrator/app/api/events.py` | `1d3893c1ab3264571725985c40d540f8b0739044` | `1d3893c1ab3264571725985c40d540f8b0739044` |

None of the three appears in `git diff --name-only 5a4b4fe85 HEAD`, so the comparison, the skipped-import path (`SOP_TS.exists()` is true in this checkout) and the outcome cannot differ on this tree. The red is reproducible by `python -m pytest tests/test/api/test_ws_bridge.py -q` and clears only when M-020 adds `settings.changed` to `sop.ts`.

No other red exists in this battery. The `14 passed` of that recorded run decompose as 9/10 in `test_ws_bridge.py` (10 test functions: one red, nine green) plus 5/5 in `test_ext_migration_v4.py` (5 test functions); that is the 15-case total, and the earlier "8/9 plus 6/6" split in this report was arithmetically wrong — corrected here.

## 3. The oracles the dispatch named, checked in the delivered tests

1. **F-054-AC-4 — no transaction before the `unknown_key` refusal** (`test_settings_registry.py:284-339`). The oracle is a statement trace on the app's own connection: `connection.set_trace_callback(statements.append)` (`:295`), then `assert _code(changed) == "unknown_key"` and `assert statements == [], f"a statement ran before the 422: {statements}"` (`:299-301`) for PUT, the same emptiness after the DELETE (`:308-310`), and `assert _rows(conn) == (0, 0)` after the `validate` refusal (`:325`). The control is live, so emptiness cannot be a dead probe: `accepted = _put(client, "svc.int", 1)` → `assert statements, "the trace saw nothing: the probe is dead"` → `assert statements[0].lstrip().upper().startswith("BEGIN")` (`:329-334`). This is the shape that failed before `5a4b4fe85` and passes now; it is not vacuous because the control proves the same callback records statements on that connection.
2. **F-055-AC-5 — `workspace "/"` ⇒ `invalid_scope_id`** (`test_settings_resolve.py:385-395`). The invalid-identity table now carries `(("workspace", "/"), {"invalid_scope_id"})` (`:393`) beside `("global","not-empty")`, `("project","")`, `("project","P-missing")`, `("workspace","d:/ws/not-a-project-path")` and `("tenant","")`. Before the fix this path surfaced the v6 `scope_id=''` CHECK as a 500; the case would be red on the old behaviour and is green here.
3. **TM-1 — 401 before any statement** (`test_settings_api.py`, `test_all_seven_settings_routes_are_401_before_any_statement`). Seven routes × three header variants (absent, wrong, non-ASCII) all answer `401` with `www-authenticate == "Bearer"` (`:835-836`), then `assert statements == []` (`:837`), then the trace is re-armed for an authorised `/settings/schema` and a resolve, ending `assert statements, "the authorised read must reach the database"` (`:856`). The control again keeps the empties honest. This closes the TM-1 closure oracle's substance (TM-1 must-fix row, `03-threat-model.md:35`).
4. **TM-4 / F-056-AC-4 — project delete clears the settings rows** (`test_settings_api.py:874-882`). After a written project row, `cast(Any, client).app.state.repository.delete_project("P1")` → `assert conn.execute(project_rows).fetchone()[0] == 0, "the v6 projects_clear_app_settings trigger must clear the rows"`, then `_seed_project(conn, "P1")` → `assert entry["source"] == "none"` and `assert entry["value"] is None`. The `source="none"` half distinguishes "row gone" from "row cleared but inherited from the workspace", so the trigger, not the ladder, is what the case pins.

## 4. Acceptance coverage — 21 ACs, each on a passing case

35 executed cases (the AC-3 case is one function with three parameters), 34 declarations in `qa/acceptance-map.json`; every declaration resolves to a case in the run of §1.1.

| AC | Case(s) | Result | Oracle note |
|---|---|---|---|
| F-054-AC-1 | `test_schema_returns_every_registered_key_once_with_a_closed_type_set` | pass | Exact four-key set, one entry per key; the eight-name type set now pinned literally (§5.1, reworked). |
| F-054-AC-2 | `test_a_duplicate_key_fails_fast_naming_the_key_and_no_app_serves` | pass | `RegistryCatalog` raises naming `dup.key`; `create_app` raises too. **Partial oracle** — no `/healthz` probe and no `main()` exit code (§5.3). |
| F-054-AC-3 | `test_a_key_without_type_missing_scopes_or_an_open_type_is_refused` (3 params) | pass | Empty type, empty scopes, open type (`decimal`). |
| F-054-AC-4 | `test_an_unregistered_key_is_422_unknown_key_and_writes_nothing` | pass | 422 + `unknown_key` + zero statements before the refusal on PUT, DELETE and validate; live `BEGIN` control (§3.1). |
| F-054-AC-5 | `test_the_type_gate_refuses_422_and_stores_one_canonical_value` | pass | Canonical JSON compared byte-wise; enum/field/expected-type refusals. |
| F-054-AC-6 | `test_the_default_is_a_registry_property_and_reading_creates_no_row` | pass | `revision is None`, zero rows. |
| F-054-AC-7 | `test_schema_v6_is_one_additive_step_with_the_documented_table_shape`, `test_a_database_newer_than_this_build_is_refused_before_any_ddl` | pass | Prior-step DDL byte-identical, 7 columns, PK order, 3 CHECKs by refusal plus an accepted control, 2 append-only triggers, re-run no-op; `migrate()` traced — exactly one `BEGIN IMMEDIATE`, before the `CREATE TABLE app_settings` (§5.2, reworked). The literal v5-build case stays substituted (§5.4). |
| F-055-AC-1 | `test_the_ladder_prefers_project_over_workspace_over_global`, `test_the_ladder_result_does_not_depend_on_write_order` | pass | Order-independence is the metamorphic half. |
| F-055-AC-2 | `test_explain_lists_three_layers_in_order_with_exactly_one_effective` | pass | Exactly one `effective`; secret locator absent from explain. |
| F-055-AC-3 | `test_removing_an_override_returns_the_inherited_value_and_one_audit_row` | pass | One audit row per delete. |
| F-055-AC-4 | `test_two_projects_sharing_a_workspace_never_read_each_others_values` | pass | Other project's value absent from GET and every explain layer. |
| F-055-AC-5 | `test_scope_identity_is_validated_before_any_write` | pass | Six invalid identities including `workspace "/"`; zero rows; CHECK proven by a direct INSERT. |
| F-055-AC-6 | `test_a_key_allowed_scopes_restricts_where_it_may_be_written` | pass | `scope_not_allowed` on refusal, 200 on the allowed scope. |
| F-055-AC-7 | `test_an_unset_key_with_a_null_default_resolves_null_and_source_none` | pass | `source="none"`, all layers `present=false`, no row. |
| F-056-AC-1 | `test_the_etag_tracks_the_revision_and_a_stale_write_is_409`, `test_a_missing_negative_or_fractional_if_revision_is_422`, `test_if_revision_zero_creates_a_row_and_then_conflicts` | pass | ETag on 200 and 409; 422 boundary values around `if_revision`. |
| F-056-AC-2 | `test_delete_answers_204_on_match_409_when_stale_428_without_a_header_and_404` | pass | Four statuses; row proven unchanged on refusal. |
| F-056-AC-3 | `test_every_change_appends_one_audit_row_with_old_and_new_values`, `test_refusals_and_reads_append_no_audit_row`, `test_an_audit_write_failure_rolls_the_change_back` | pass | old/new `null` patterns; injected audit failure rolls the row back; `actor == "local:operator"`. |
| F-056-AC-4 | `test_the_audit_table_refuses_update_and_delete_from_any_connection`, `test_deleting_a_project_clears_its_settings_rows_and_a_recreated_project_resolves_none` | pass | 40 attempts on a second connection + 2 on the app connection; `append-only` message asserted; INSERT still allowed; project delete → 0 rows → re-created project resolves `none`. |
| F-056-AC-5 | `test_secret_refs_are_stored_as_refs_and_a_literal_is_refused` | pass | Amended AC's `invalid_secret_ref`; stored ref equality; masked read of the row actually present (`env://***`); `scan_db` with `scanned > 0`; zero keyring calls. |
| F-056-AC-6 | `test_settings_changed_fires_once_after_commit_and_never_on_rollback` | pass | Delivery after commit, exactly once, payload, zero subscribers, none on rollback, 8 names, unknown name refused. |
| F-056-AC-7 | `test_validate_is_a_dry_run_that_reports_instead_of_writing` | pass | Valid, four invalid shapes, unknown key, absent `key`, absent `value`; counts unchanged. |
| BR-F056-7 / TM-1 | `test_all_seven_settings_routes_are_401_before_any_statement` | pass | 7 routes × 3 header variants, zero statements, then an authorised read traced non-empty (§3.3). |
| NFR-1 | `test_one_read_of_fifty_keys_stays_within_four_statements` | pass | 50 items, `SELECT` count ≤ 4 from a traced list. |
| NFR-5 | carried by the AC-4/AC-3 cases | pass | 20 changes ⇒ 20 audit rows. |
| TM-3 / TM-5 / TM-6 | `test_a_secret_default_must_be_a_ref_and_a_legal_one_leaves_masked`, `test_a_maskable_literal_on_a_non_secret_key_is_refused_as_secret_literal`, `test_the_request_cannot_choose_the_audit_actor` | pass | Design §6 security-gate oracles present and green. |

**Conclusion: 21/21 ACs are covered by a passing case on `23bd0a5bb`.**

## 5. Oracles that pass without pinning their clause

Two of these were **closed in this rework** (audit findings M-1 and M-2, both `ORACLE_NOT_DISCRIMINATING`); the rest are partial or substituted oracles. None is a defect in the delivered build — each was checked at the source the missing clause names, and what remains stays green if the product regresses there, which is why it is listed rather than left to look complete.

1. **F-054-AC-1 — closed in this rework.** The case used to compare each `type` against `set(_registry().SETTING_TYPES)`, the product's own tuple, so a narrowed or reordered set stayed green (audit C-09 / M-1). It now pins the literal before the membership loop: `assert declared == ("string","int","number","bool","enum","object","list","secret"), declared`, then `closed_types = set(declared)`. Green here, and red on any narrowing or reordering — which is the point. The shipped tuple is unchanged (`app/settings/registry.py:25-34`), so no client-observable behaviour moved.
2. **F-054-AC-7 — the one-`BEGIN IMMEDIATE` clause, closed in this rework.** `_migrate_to` opens its own transaction for steps 1–5, so only a trace of the product could tell a transaction-less step 6 from a correct one (audit C-10 / M-2). The case now traces `migrations.migrate(conn)` and asserts exactly one statement starting `BEGIN IMMEDIATE`, positioned before the `CREATE TABLE … app_settings`; DDL preservation, shape, the 3 CHECKs, the triggers and the no-op re-run stay as they were. Green here; red if step 6 opened two transactions, a deferred one, or none. `migrations.py:404-419` already opens one, so no product change was needed or made.
3. **F-054-AC-2 — "`main()` thoát mã khác 0" is never observed as an exit code.** The case asserts `RegistryCatalog` raises and `create_app(connection=…, settings_keys=…)` raises (`:239-246`); "no app serves `/healthz`" follows from no app object existing rather than from a probe. `app/api/server.py:372-377` calls `create_app()` unguarded inside `run()`, so a duplicate catalog does escape as a non-zero process, but `app/main.py:38-77` — the function literally named `main()` — never constructs the catalog and returns 0 for it. The clause is therefore unobserved and, as written, unobservable through `main()`. Owner of the wording: `business-analyst`; when it moves, the oracle is a subprocess on `run()` or a direct `main()` that builds the catalog.
4. **F-054-AC-7 — "a `SCHEMA_VERSION=5` build opens this DB" is substituted.** `test_a_database_newer_than_this_build_is_refused_before_any_ddl` sets `user_version` to `SCHEMA_VERSION + 1` and asserts `RuntimeError` naming the version, then compares `_schema_objects` before/after. That is the generic newer-than-build refusal, not a v5 binary; no v5 build exists in this tree to run. Accepted substitution, named here so the release note does not claim the literal case ran.
5. **Helper leniency in list assertions.** `_items()` (`test_settings_registry.py:119-127`) accepts an array under any of `items`, `settings`, `results`, `values`. A response-shape rename therefore keeps several listing cases green. Not an AC clause, but it is the one place where a contract break would pass silently; remedy: pin `response.json()["items"]` in the cases whose AC names the envelope.

Two earlier vacuous passes are **closed** and verified closed in this tree, not carried on trust: the AC-5 masked-read check now pins the ref actually stored (`env://***`, `scanned > 0`) instead of a locator the earlier writes had overwritten, and the AC-4 audit refusal asserts the `append-only` message instead of any `IntegrityError` (`test_settings_api.py` F-056-AC-4 case).

## 6. Findings for the next seats (non-blocking)

1. **The `sop.ts` red is the only cross-module coupling left**, and it is outside this module's write boundary (`apps/**`). It clears when M-020 adds `settings.changed` to `WS_EVENT_NAMES`; no byte on M-015's side moves. Release-gate owner: M-020, per design §7 (a).
2. **Design §7 still says "settings slice 32/32 green".** The suite is 35 cases on this revision; the three extra runs are the parametrized AC-3 case, which was always one function. The design line is a stale count, not a stale verdict — §7's `8 passed / 1 failed` for `test_ws_bridge.py` is still exactly right. `solution-designer` owns the sentence.
3. **The threat model's TM-1 closure oracle names a case that does not exist by that spelling.** `security/03-threat-model.md:35` says `test_all_seven_settings_routes_are_401_without_a_token`; the executed case is `test_all_seven_settings_routes_are_401_before_any_statement`. Substance (7 routes × {none, wrong, non-ASCII} → 401 + `WWW-Authenticate: Bearer`, trace proving 0 statements) is green; the citation should use the executed name so the release record points at a real receipt.
4. **`DEFAULT_SETTING_KEYS = ()` (OD-3 open).** The shipped catalog is empty, so `/settings/schema` is `[]` until the seed list is answered. Every AC above is green on the injected-catalog seam the design chose; the release note should not claim a seeded registry.
5. **F-1 (Low, `security/06-security-review.md`):** audit masking is keyed to the current catalog (`store.py:291-300`), so a key deleted from the registry can show its locator unmasked on `GET /settings/audit`. Owned by `backend-developer`; not an AC and not a wave-2 gate.
6. **The white-box gate declares this suite** (`docs/intel/_gates.json:48-51`: the three files plus `test_ext_migration_v4.py`). §1.1 and §1.4 are that gate run by hand on this revision: 35 passed and 5 passed, both exit 0, matching its last green record.

## 7. Summary

- Three assigned commands are green on `23bd0a5bb`: 35 passed (exit 0), `All checks passed!` (exit 0), `check_layers: OK — 103 file(s) scanned` (exit 0).
- The fourth file the developer adapted is green: 5 passed (exit 0).
- **One red only**, stated with its assertion text: `test_event_names_match_the_desktop_contract`, `Right contains one more item: 'settings.changed'`, caused by `apps/desktop-ui/src/types/sop.ts` (M-020) — outside M-015's gates, a release blocker by design §7 (a).
- 21/21 ACs on passing cases; 35/35 cases executed with no skips.
- The audit's two oracle holes are **closed, not noted**: AC-1 pins the literal eight-name set and AC-7 traces the product's own `BEGIN IMMEDIATE` before the v6 `CREATE TABLE` (§5.1–§5.2). Two partial oracles and two substituted ones remain (§5.3–§5.5), each checked at the source it names, none hiding a behavioural gap in this build.
- This wave changed **no product byte**; it changed one test file — `tests/test/test_settings_registry.py`, the two assertions above — so `git status --porcelain -- services/` now shows exactly that file and the product remains the candidate's.
- **Rework of this attempt (evidence audit):** finding M-1 → literal type set pinned; M-2 → `migrate()` traced for its single `BEGIN IMMEDIATE`; the non-blocking split "8/9 plus 6/6" corrected to "9/10 plus 5/5" (§2). M-3 (`main()` vs `run()`) stays with `business-analyst` for wording; the probe follows the rewording. After the edits: `test_runner` run `run_call_00_wNgfRvoJlfCugjZDdH9a9304` → `35 passed, 35 total`, exit 0, and `ai-kit verify --as-gate --module M-015` reports `would_pass: true`.
