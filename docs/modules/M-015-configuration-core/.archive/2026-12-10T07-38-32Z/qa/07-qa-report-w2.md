# M-015 Configuration Core — QA wave 2 (validation)

- **Build under test:** revision `5a4b4fe85d10465fd77e6138de2d617a7fced192` ("fix(M-015): refuse unknown_key and invalid workspace scope before any transaction").
- **Supersedes:** the same report pinned to `50e046e72`; the product fix landed in `5a4b4fe85` after that receipt, so every command below was re-run on the new revision.
- **Tree state:** `git status --porcelain -- services/` was empty at the start. The only files this wave changed afterwards are `tests/test/test_settings_registry.py` and `tests/test/test_settings_resolve.py` (oracle assertions, §3); no product byte changed.
- **Oracle inputs:** `qa/07-qa-report-w1.md`, `qa/acceptance-map.json`, `design/00-design-plan.md` §6, `security/03-threat-model.md`, `security/06-security-review.md`, `dev/05-dev-w1-configuration-core.md`, `reviewer/08-review-report.md`.

## 1. Command receipts (verbatim, current tree)

### 1.1 Settings acceptance suite — `cwd services/agent-orchestrator`

```
python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q
```
```
...................................                                      [100%]
35 passed in 2.19s
```
`Command exited with code 0.`

The same suite reported `35 passed in 2.13s`, exit 0, on `5a4b4fe85` before the two assertions of §3 were added, so the fix did not change the case count or any verdict; the assertions only tightened two existing cases.

### 1.2 Ruff on the M-015 product files — `cwd services/agent-orchestrator`

```
python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py
```
```
All checks passed!
```
`Command exited with code 0.` The same command with the two edited test files appended also exits 0 (`All checks passed!`).

### 1.3 Layer invariants — `cwd` repo root

```
python scripts/check_layers.py
```
```
check_layers: OK � 103 file(s) scanned, imports clean
```
`Command exited with code 0.` The byte between `OK` and `103` is an em dash rendered as U+FFFD by the Windows console code page; the process output is the `check_layers: OK — …` line.

### 1.4 The two foreign files the developer adapted — `cwd services/agent-orchestrator`

```
python -m pytest tests/test/api/test_ws_bridge.py tests/test/test_ext_migration_v4.py -q
```
```
....F..........                                                          [100%]
================================== FAILURES ===================================
_________________ test_event_names_match_the_desktop_contract _________________

    def test_event_names_match_the_desktop_contract():
        if not SOP_TS.exists():  # monorepo split: the UI file is not in this checkout
            pytest.skip(f"UI contract not found at {SOP_TS}")
        source = SOP_TS.read_text(encoding="utf-8")
        block = re.search(
            r"WS_EVENT_NAMES\s*=\s*\[(.*?)\]\s*as\s+const", source, re.DOTALL
        )
        assert block, "sop.ts must declare WS_EVENT_NAMES as const"
        names = re.findall(r'"([^"]+)"', block.group(1))
>       assert names == list(WS_EVENT_NAMES)
E       AssertionError: assert ['session.sta...mpleted', ...] == ['session.sta...mpleted', ...]
E
E         Right contains one more item: 'settings.changed'
E
E         Full diff: (-: missing in left side, +: extra in left side)
E           [
E               'session.started',
E               'agent.status',
E               'sop.updated',
E               'test.progress',
E               'healing.diff_ready',
E               'session.completed',
E               'session.error',
E         -     'settings.changed',
E           ]

D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\tests\test\api\test_ws_bridge.py:102: AssertionError
=========================== short test summary info ============================
FAILED D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\tests\test\api\test_ws_bridge.py::test_event_names_match_the_desktop_contract - AssertionError: assert ['session.sta...mpleted', ...] == ['session.sta...mpleted', ...]

  Right contains one more item: 'settings.changed'
```
```
1 failed, 14 passed in 1.32s
```
`Command exited with code 1.`

## 2. Every red in the battery, classified

| Red | Assertion text | Inside or outside M-015 gates | Owner |
|---|---|---|---|
| `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` | `assert names == list(WS_EVENT_NAMES)` → `Right contains one more item: 'settings.changed'`; left side lists 7 names, right side 8 | **Outside.** The failing side is `apps/desktop-ui/src/types/sop.ts` (M-020), still declaring 7 names. M-015's side — 8 `WS_EVENT_NAMES` including `settings.changed`, unknown name refused, one delivery after commit — is green in `test_settings_changed_fires_once_after_commit_and_never_on_rollback`. Design §7 (a) makes the stale desktop list a release blocker owned outside M-015, not a wave-2 gate. | M-020 / release gate |

No other red. `14 passed` is 8/9 in `test_ws_bridge.py` plus 6/6 in `test_ext_migration_v4.py`. The test does not skip: `sop.ts` exists here and the two lists were compared.

## 3. What changed since the previous receipt, and the oracles that pin it

### 3.1 Product change in `5a4b4fe85` (backend-developer, reviewed by code-reviewer and security-auditor)

1. `SettingsStore.put` / `SettingsStore.delete` resolve the catalog **before** `write_tx` (`app/settings/store.py:169,227`), so `PUT`/`DELETE /settings/{unregistered}` answer 422 `unknown_key` with no transaction opened. The in-transaction lookup remains, so the pre-check can only refuse, never authorise.
2. `check_scope` raises `ScopeError("invalid_scope_id")` for a workspace `scope_id` that normalizes to empty (`app/settings/resolve.py:180-190`), instead of surfacing the v6 `scope_id=''` CHECK as a 500.

### 3.2 Oracles added in this wave (test scope only)

| Case | Assertion added | Why |
|---|---|---|
| `test_an_unregistered_key_is_422_unknown_key_and_writes_nothing` (F-054-AC-4) | `sqlite3.Connection.set_trace_callback` records the unknown-key PUT and DELETE: `assert statements == []`, plus a control valid PUT whose first statement is `BEGIN`, then `_rows(conn) == (1, 1)` | The fix is about statement ordering. A case that asserts only "422 and no rows" stays green if a transaction quietly opens first — the trace is the only observation of the rule. |
| `test_scope_identity_is_validated_before_any_write` (F-055-AC-5) | `(("workspace", "/"), {"invalid_scope_id"})` added to the invalid-identity table | The AC says an invalid identity is 422; before the fix this path was a 500 through the CHECK, and no earlier case used a normalizing-to-empty id. |

Re-run after the additions: §1.1 (`35 passed in 2.19s`, exit 0), ruff over the three files (§1.2 note, exit 0), `check_layers` (§1.3, exit 0). The case count is unchanged because both assertions live in existing cases.

### 3.3 Oracle work committed in `a7726a7a5` (previous wave-2 pass, kept)

The AC-5 masked-read check now pins the ref actually in the row (the earlier check searched a locator the twenty writes had overwritten — it passed vacuously); `scan_db` asserts `scanned > 0`; AC-4 asserts the `append-only` message; AC-7 covers the absent `key`; AC-3 asserts `actor == "local:operator"`; and the design-§6 security oracles **TM-3**, **TM-5**, **TM-6**, which had no test in the tree, exist and are declared in `qa/acceptance-map.json`. The reported AC-5 amendment (`invalid_secret_ref` for `env://OPENAI_API_KEY`) is asserted against its named code.

## 4. Acceptance coverage — 21 ACs, each on a passing case

35/35 cases executed; no `s` in the progress line, so nothing skipped or xfailed.

| AC | Case(s) | Result | Oracle note |
|---|---|---|---|
| F-054-AC-1 | `test_schema_returns_every_registered_key_once_with_a_closed_type_set` | pass | Exact key set; closed type set read from `SETTING_TYPES`. |
| F-054-AC-2 | `test_a_duplicate_key_fails_fast_naming_the_key_and_no_app_serves` | pass | Partial oracle: `create_app` raising in-process; "process exits non-zero" follows because `run()` calls it unguarded (`app/api/server.py:372`). |
| F-054-AC-3 | `test_a_key_without_type_missing_scopes_or_an_open_type_is_refused` (3 params) | pass | The three invalid shapes. |
| F-054-AC-4 | `test_an_unregistered_key_is_422_unknown_key_and_writes_nothing` | pass | 422 + code + **zero statements before the refusal** + zero rows/audit on PUT, DELETE and validate. |
| F-054-AC-5 | `test_the_type_gate_refuses_422_and_stores_one_canonical_value` | pass | Canonical JSON byte-compared. |
| F-054-AC-6 | `test_the_default_is_a_registry_property_and_reading_creates_no_row` | pass | Revision `None`, zero rows. |
| F-054-AC-7 | `test_schema_v6_is_one_additive_step_with_the_documented_table_shape`, `test_a_database_newer_than_this_build_is_refused_before_any_ddl` | pass | Prior-step DDL compared byte-for-byte; re-run is a no-op. The literal "a v5 build opens a v6 DB" cannot be run by this build; the generic newer-than-build refusal is the substituted oracle. |
| F-055-AC-1 | `test_the_ladder_prefers_project_over_workspace_over_global`, `test_the_ladder_result_does_not_depend_on_write_order` | pass | Order-independence is the metamorphic half. |
| F-055-AC-2 | `test_explain_lists_three_layers_in_order_with_exactly_one_effective` | pass | Exactly one `effective`. |
| F-055-AC-3 | `test_removing_an_override_returns_the_inherited_value_and_one_audit_row` | pass | One audit row per delete, counted. |
| F-055-AC-4 | `test_two_projects_sharing_a_workspace_never_read_each_others_values` | pass | Other project's value absent from GET and every explain layer. |
| F-055-AC-5 | `test_scope_identity_is_validated_before_any_write` | pass | Six invalid identities now, including `workspace "/"` ⇒ `invalid_scope_id`; zero rows; the CHECK proven by a direct INSERT. |
| F-055-AC-6 | `test_a_key_allowed_scopes_restricts_where_it_may_be_written` | pass | `scope_not_allowed` on the refused path, 200 on the allowed one. |
| F-055-AC-7 | `test_an_unset_key_with_a_null_default_resolves_null_and_source_none` | pass | `source="none"`, all layers `present=false`, no row. |
| F-056-AC-1 | `test_the_etag_tracks_the_revision_and_a_stale_write_is_409`, `test_a_missing_negative_or_fractional_if_revision_is_422`, `test_if_revision_zero_creates_a_row_and_then_conflicts` | pass | ETag on 200 and 409; 422 boundary values. |
| F-056-AC-2 | `test_delete_answers_204_on_match_409_when_stale_428_without_a_header_and_404` | pass | Four statuses; row proven unchanged on refusal. |
| F-056-AC-3 | `test_every_change_appends_one_audit_row_with_old_and_new_values`, `test_refusals_and_reads_append_no_audit_row`, `test_an_audit_write_failure_rolls_the_change_back` | pass | old/new null patterns; rollback case injects a failing audit write; `actor == "local:operator"`. |
| F-056-AC-4 | `test_the_audit_table_refuses_update_and_delete_from_any_connection`, `test_deleting_a_project_clears_its_settings_rows_and_a_recreated_project_resolves_none` | pass | 40 attempts on a second connection + 2 on the app connection; `append-only` message asserted; rows compared before/after; INSERT still allowed; index present. |
| F-056-AC-5 | `test_secret_refs_are_stored_as_refs_and_a_literal_is_refused` | pass | Amended AC's `invalid_secret_ref`; stored ref equality; masked read of the row actually present (`env://***`); `scan_db` with `scanned > 0`; `caplog`; zero keyring calls. |
| F-056-AC-6 | `test_settings_changed_fires_once_after_commit_and_never_on_rollback` | pass | Delivery, payload, after-commit visibility, exactly once, zero subscribers, none on rollback, 8 names, unknown name refused. |
| F-056-AC-7 | `test_validate_is_a_dry_run_that_reports_instead_of_writing` | pass | Valid, four invalid shapes, unknown key, absent `key`, absent `value`; counts unchanged; keyring not opened. |
| BR-F056-7 / TM-1 | `test_all_seven_settings_routes_are_401_before_any_statement` | pass | 3 header variants × 7 routes, zero statements, then an authorised read traced non-empty. |
| NFR-1 | `test_one_read_of_fifty_keys_stays_within_four_statements` | pass | 50 items; SELECT count ≤ 4 from a traced list. |
| NFR-5 | carried by AC-3/AC-4 cases | pass | 20 changes ⇒ 20 audit rows. |
| TM-3 / TM-5 / TM-6 | `test_a_secret_default_must_be_a_ref_and_a_legal_one_leaves_masked`, `test_a_maskable_literal_on_a_non_secret_key_is_refused_as_secret_literal`, `test_the_request_cannot_choose_the_audit_actor` | pass | Design §6 security-gate oracles that were absent; controls are real in the product, nothing relaxed. |

**Conclusion:** 21/21 ACs are covered by a passing case on `5a4b4fe85`.

## 5. Vacuity findings

| Finding | Status |
|---|---|
| AC-5 masked-read check searched `qa-studio/openai` after twenty writes had replaced it — it could not appear. | Fixed in `a7726a7a5`: pins the stored ref and asserts its absence plus `env://***`. |
| `scan_db` could be clean with zero columns scanned. | Fixed: `receipt.scanned > 0`. |
| AC-4 asserted only `IntegrityError`, so any constraint failure satisfied "the trigger fired". | Fixed: `append-only` message asserted. |
| AC-4 asserted "no write" but not "no statement", so the `5a4b4fe85` ordering fix had no oracle. | Fixed here: trace-callback emptiness plus a live `BEGIN` control. |
| F-055-AC-5 had no normalizing-to-empty workspace id, so the 500 → 422 fix had no oracle. | Fixed here: `("workspace", "/")` ⇒ `invalid_scope_id`. |
| F-054-AC-2's "process exit non-zero" is not observed as an exit code; F-054-AC-7's "v5 build opens a v6 DB" is not run literally. | Accepted partial/substituted oracles, named in §4. |

## 6. Findings for the next seats (non-blocking)

1. **`DEFAULT_SETTING_KEYS = ()` (OD-3 open).** The shipped registry is empty; `/settings/schema` is `[]` until `software-project-manager` answers the seed list. Every AC is green on the injected-catalog seam the design chose.
2. **F-1 (Low, security review `06-security-review.md`)**: audit masking is keyed to the current catalog (`store.py:291-300`, `except UnknownSettingKey: secret = False`), so a key removed from the registry could show its locator unmasked in `GET /settings/audit`. Owned by backend-developer; not an AC and not a gate for this wave.
3. **`test_ws_bridge.py` red** is the only cross-module coupling left; it clears when M-020 adds `settings.changed` to `sop.ts`, with no change on either side of M-015.
4. **Reviewer's deferred item is closed:** `reviewer/08-review-report.md` deferred the settings-suite run on `5a4b4fe85` to this seat; §1.1 is that run (`35 passed`, exit 0) on the post-fix revision.

## 7. Summary

- Four commands executed on `5a4b4fe85`: suite 35 passed (exit 0), ruff clean (exit 0), `check_layers` clean (exit 0), foreign files 1 failed / 14 passed (exit 1).
- The one red is M-020's stale desktop event list, outside M-015's gates per design §7 (a).
- 21/21 ACs have a passing case; the two behaviours the `5a4b4fe85` fix changed now each have an oracle that fails if they regress.
- No product code was edited by this wave; the diff against the revision is two test files.
