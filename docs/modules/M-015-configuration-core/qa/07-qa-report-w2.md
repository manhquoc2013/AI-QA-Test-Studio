# M-015 Configuration Core — QA wave 2 (validation)

- **Build under test:** revision `50e046e72ce48c04461c1f3d26f9ff906a914f95` ("chore(candidate): M-015 validation candidate"). `git rev-parse HEAD` at the time of every run below returned that sha; `git status --porcelain -- services/` was empty before wave 2 touched anything, so no product byte differs from the revision.
- **Triaged by:** `docs/intel/_intake/TRI-1796882447492-3793.json`. **Lane:** L.
- **Oracle inputs:** `qa/07-qa-report-w1.md`, `qa/acceptance-map.json` (wave 1), `design/00-design-plan.md` §6, `security/03-threat-model.md`, `dev/05-dev-w1-configuration-core.md`.
- **Verdicts are of the delivered build**, not of the plan. A red below is a red on `50e046e72`.

## 1. Command receipts (verbatim)

All commands were executed in this wave on the revision above. Working directory is named per command.

### 1.1 Settings acceptance suite — `cwd services/agent-orchestrator`

```
python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q
```
```
................................                                         [100%]
32 passed in 2.18s
```
`Command exited with code 0.`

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
`Command exited with code 0.` The byte between `OK` and `103` is an em dash rendered as U+FFFD by the Windows console code page; the process output itself is the `check_layers: OK — …` line.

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
1 failed, 14 passed in 1.68s
```
`Command exited with code 1.`

### 1.5 Full battery re-run on the current working tree (after the oracle deltas of §3)

The four assigned commands were executed again once the test files and map reached their final state, so the receipt matches the bytes on disk (`cwd services/agent-orchestrator` unless noted):

```
python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q
→ 35 passed in 2.05s        (Command exited with code 0)

python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py \
    tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py
→ All checks passed!        (Command exited with code 0)

python scripts/check_layers.py            # cwd repo root
→ check_layers: OK — 103 file(s) scanned, imports clean      (Command exited with code 0)

python -m pytest tests/test/api/test_ws_bridge.py tests/test/test_ext_migration_v4.py -q
→ 1 failed, 14 passed in 2.00s       (Command exited with code 1)
```

Same red, same assertion text as §1.4. The 35-vs-32 difference is §3's three added security oracles, not a change in the product.

## 2. Every red in the battery, classified

| Red | Assertion text | Inside or outside M-015 gates | Owner |
|---|---|---|---|
| `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` | `assert names == list(WS_EVENT_NAMES)` → `Right contains one more item: 'settings.changed'`; left side lists 7 names, right side 8 | **Outside.** The failing side is `apps/desktop-ui/src/types/sop.ts` (M-020), which still declares 7 names. The M-015 side of the same contract — `WS_EVENT_NAMES` with 8 names including `settings.changed`, refused on `publish()` of an unknown name and delivered once after commit — is green in `test_settings_changed_fires_once_after_commit_and_never_on_rollback`. Design §7 decision (a) makes the stale desktop list a release blocker owned outside M-015, not a wave-2 gate. | M-020 / release gate |

No other red exists in the battery. `14 passed` in that run is 8/9 in `test_ws_bridge.py` plus 6/6 in `test_ext_migration_v4.py`; the v6 migration step and the 8th event name are green on the foreign files' own terms. The test does **not** skip: `apps/desktop-ui/src/types/sop.ts` exists in this checkout, so the oracle actually compared the two lists.

## 3. Oracle deltas applied in wave 2 (test scope only)

No product file was edited. Two acceptance test files and the map changed; `git diff --stat HEAD -- services/` shows only `tests/test/test_settings_api.py` and `tests/test/test_settings_registry.py`.

| # | Change | Why |
|---|---|---|
| 1 | `test_settings_api.py` module docstring: the "AC-5 contradicts the frozen reuse rule / open decision" paragraph is replaced with the amended AC. | `_features/F-056-settings-api-audit/feature-brief.md:41` now **orders** `env://OPENAI_API_KEY` ⇒ 422 `invalid_secret_ref` and forbids loosening the deny list. The contradiction wave 1 carried is closed; the docstring said otherwise. |
| 2 | AC-5: `assert _code(denied) == "invalid_secret_ref"` and `_row_count == 1 and len(_audit) == 1` after the refusal; stored-value equality after the legal env write. | The amended AC names the code and "không ghi"; wave 1 asserted only the status, so any 422 satisfied it. |
| 3 | AC-5: the masked-read check now pins the ref that is **in the row after the twenty writes** (`env://QA_STUDIO_MODEL_19`) and asserts `env://***` is present. | The wave-1 check looked for `qa-studio/openai`, a locator the twenty writes had already overwritten — it passed vacuously. |
| 4 | AC-5: `assert receipt.scanned > 0`. | A `scan_db` that walked no TEXT column is "clean" for the wrong reason. |
| 5 | AC-4: the `RAISE(ABORT, …)` text is asserted to contain `append-only` on both UPDATE and DELETE, on both connections. | AC-4 names the message; wave 1 asserted only `IntegrityError`. |
| 6 | AC-7: `POST /settings/validate` with no `key` ⇒ 422. | AC-7 names both absent fields; wave 1 covered only the absent `value`. |
| 7 | AC-3 audit rows: `actor == "local:operator"` instead of truthiness. | TM-6 names the literal. |
| 8 | New `test_the_request_cannot_choose_the_audit_actor` (TM-6), `test_a_maskable_literal_on_a_non_secret_key_is_refused_as_secret_literal` (TM-5), `test_a_secret_default_must_be_a_ref_and_a_legal_one_leaves_masked` (TM-3). | Design §6 names these oracles under "Security-gate oracles"; none existed in the tree, so the threat model's "closed" rows for TM-3/TM-5/TM-6 rested on controls with no test. |
| 9 | `qa/acceptance-map.json`: three entries `TM-3`, `TM-5`, `TM-6`. | Every authored case stays declared in the map. |

Re-run after the deltas, same build (`cwd services/agent-orchestrator`):

```
python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q
```
```
...................................                                      [100%]
35 passed in 2.79s
```
`Command exited with code 0.`

```
python -m ruff check tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py
```
```
All checks passed!
```
`Command exited with code 0.`

The three added security oracles pass against `50e046e72` without a product change: the controls are real (`app/settings/registry.py:291-298` for TM-3, `:225-245` for TM-5, `app/settings/store.py:37` for TM-6). Nothing was relaxed to make them green.

## 4. Acceptance coverage — 21 ACs, each on a passing case

All 21 ACs have at least one case in the wave-2 run and all 35 cases executed (no `s` in the progress line: nothing skipped, nothing xfailed).

| AC | Case(s) | Result | Note on oracle strength |
|---|---|---|---|
| F-054-AC-1 | `test_schema_returns_every_registered_key_once_with_a_closed_type_set` | pass | N asserted as exact key set; closed type set read from `SETTING_TYPES`. |
| F-054-AC-2 | `test_a_duplicate_key_fails_fast_naming_the_key_and_no_app_serves` | pass | Partial oracle: `create_app` raising is in-process; "process exits non-zero" follows because `run()` calls `create_app()` unguarded (`app/api/server.py:372`), so the exception is uncaught. Not executed as a subprocess. |
| F-054-AC-3 | `test_a_key_without_type_missing_scopes_or_an_open_type_is_refused` (3 params) | pass | The three invalid shapes are the three parameters. |
| F-054-AC-4 | `test_an_unregistered_key_is_422_unknown_key_and_writes_nothing` | pass | HTTP code + persisted row/audit counts. |
| F-054-AC-5 | `test_the_type_gate_refuses_422_and_stores_one_canonical_value` | pass | Canonical JSON is byte-compared, so "one representation" is observable. |
| F-054-AC-6 | `test_the_default_is_a_registry_property_and_reading_creates_no_row` | pass | Revision `None` plus zero rows. |
| F-054-AC-7 | `test_schema_v6_is_one_additive_step_with_the_documented_table_shape`, `test_a_database_newer_than_this_build_is_refused_before_any_ddl` | pass | Prior-step DDL compared byte-for-byte, re-run is a no-op. The AC's literal "a v5 build opens a v6 DB" cannot be run by this build; the generic newer-than-build refusal (v7 vs v6) is the substituted oracle and subsumes the rule. The test's own `_migrate_to` helper replays steps 1..5, so the additive claim is measured against the product's ladder, not a copy. |
| F-055-AC-1 | `test_the_ladder_prefers_project_over_workspace_over_global`, `test_the_ladder_result_does_not_depend_on_write_order` | pass | Order-independence is the metamorphic half. |
| F-055-AC-2 | `test_explain_lists_three_layers_in_order_with_exactly_one_effective` | pass | Exactly one `effective`; GET and explain agree on the value. |
| F-055-AC-3 | `test_removing_an_override_returns_the_inherited_value_and_one_audit_row` | pass | One audit row per delete, counted. |
| F-055-AC-4 | `test_two_projects_sharing_a_workspace_never_read_each_others_values` | pass | The other project's value is absent from GET and from every explain layer. |
| F-055-AC-5 | `test_scope_identity_is_validated_before_any_write` | pass | Five invalid identities ⇒ 422; zero rows; the table's own CHECK is proven by a direct INSERT. |
| F-055-AC-6 | `test_a_key_allowed_scopes_restricts_where_it_may_be_written` | pass | `scope_not_allowed` on the refused path, 200 on the allowed one. |
| F-055-AC-7 | `test_an_unset_key_with_a_null_default_resolves_null_and_source_none` | pass | `source="none"`, all three layers `present=false`, no row. |
| F-056-AC-1 | `test_the_etag_tracks_the_revision_and_a_stale_write_is_409`, `test_a_missing_negative_or_fractional_if_revision_is_422`, `test_if_revision_zero_creates_a_row_and_then_conflicts` | pass | ETag on both 200 and 409; the 422 boundary values are the AC's risk shape. |
| F-056-AC-2 | `test_delete_answers_204_on_match_409_when_stale_428_without_a_header_and_404` | pass | Four statuses; the row is proven unchanged on refusal. |
| F-056-AC-3 | `test_every_change_appends_one_audit_row_with_old_and_new_values`, `test_refusals_and_reads_append_no_audit_row`, `test_an_audit_write_failure_rolls_the_change_back` | pass | old/new null patterns per operation; the rollback case injects a failing audit write. |
| F-056-AC-4 | `test_the_audit_table_refuses_update_and_delete_from_any_connection`, `test_deleting_a_project_clears_its_settings_rows_and_a_recreated_project_resolves_none` | pass | 20 UPDATE + 20 DELETE attempts on a second connection, 2 on the app connection, message `append-only` asserted, rows compared before/after, INSERT still allowed, index present. |
| F-056-AC-5 | `test_secret_refs_are_stored_as_refs_and_a_literal_is_refused` | pass | Now covers the amended `invalid_secret_ref` code, the stored ref, the masked read of the row actually present, `scan_db` with `scanned > 0`, the `caplog` scan and the zero keyring calls. |
| F-056-AC-6 | `test_settings_changed_fires_once_after_commit_and_never_on_rollback` | pass | Delivery, payload, after-commit visibility (the subscriber reads the new row), exactly once, zero subscribers, no event on rollback, 8 names, unknown name refused. |
| F-056-AC-7 | `test_validate_is_a_dry_run_that_reports_instead_of_writing` | pass | Valid, four invalid shapes, unknown key, absent key, absent value; row and audit counts unchanged; keyring not opened. |
| BR-F056-7 / TM-1 | `test_all_seven_settings_routes_are_401_before_any_statement` | pass | 3 header variants × 7 routes, zero SQL statements traced, then an authorised read traced non-empty — the anti-vacuity control is in the test. |
| NFR-1 | `test_one_read_of_fifty_keys_stays_within_four_statements` | pass | 50 items asserted; SELECT count ≤ 4 from a traced statement list. |
| NFR-5 | carried by the AC-4/AC-3 cases | pass | 20 changes ⇒ exactly 20 audit rows. |

**Conclusion:** 21/21 ACs are covered by a passing case on `50e046e72`.

## 5. Vacuity findings and what was done

| Finding | Status |
|---|---|
| **F-056-AC-5 masked-read check was vacuous.** It asserted `"qa-studio/openai" not in response.text` *after* twenty writes had replaced the keyring ref with `env://QA_STUDIO_MODEL_19`; the string could not appear because it was no longer stored. | Fixed: the check now pins the ref present in the row and asserts both its absence and the `env://***` mask. |
| **`scan_db` could be clean with zero columns scanned.** | Fixed: `receipt.scanned > 0`. |
| **F-056-AC-4 asserted only `IntegrityError`**, so any constraint failure would satisfy "the append-only trigger fired". | Fixed: the `append-only` message is asserted. |
| **F-056-AC-5's refusal asserted only 422**, so an unrelated validation error satisfied the deny-namespace clause. | Fixed: the named code is asserted. |
| **F-054-AC-2's "process exit non-zero" is not observed as an exit code.** | Accepted partial oracle: the in-process raise is the cause; `run()` does not catch it (`app/api/server.py:372`). Named here rather than asserted twice. |
| **F-054-AC-7's literal "v5 build opens a v6 DB" is not run.** | Accepted substituted oracle: the generic newer-than-build refusal. Named in §4. |
| AC-5 fixtures use `env://QA_STUDIO_MODEL`, not the AC's `env://QA_STUDIO_MODEL_KEY`; both are allowed env refs under `ENV_KEY_PREFIXES`/`ENV_KEY_DENY`. | Left as is (equivalence class), recorded here so a reader does not read it as a gap. |

## 6. Findings for the next seats (non-blocking for this wave)

1. **`DEFAULT_SETTING_KEYS = ()` (OD-3, open).** The registry the service ships is empty; `/settings/schema` is `[]` in production until `software-project-manager`/product answers the seed list. Every AC is green with an injected catalog, which is the seam the design chose (`create_app(settings_keys=...)`). This is a product decision, not a test defect.
2. **`test_settings_api.py` keeps a `cast`/tolerant helpers** (`_items` accepts `items`/`settings`/`results`/`values`; `_item` etc.). Tolerances are deliberate so a wire-shape change reports a failure instead of an error; no action.
3. **The desktop event-list red is the only cross-module coupling left.** It is a release blocker per design §7 (a), owned by M-020. When M-020 lands `settings.changed` in `sop.ts`, this test becomes green with no change on either side of M-015.
4. **`test_ws_bridge.py` and `test_ext_migration_v4.py` carry adapted assertions** (schema v6, the 8th name). They are green; no drift found against the current product.

## 7. Summary for the verdict

- Four assigned commands executed on `50e046e72`; three green, one red, and the red is the known M-020 desktop contract, outside M-015's gates.
- 21/21 ACs have a passing case; the amended AC-5 is now checked against its named code.
- Three design-§6 security oracles that did not exist (TM-3, TM-5, TM-6) were authored in the assigned test scope and pass against the unchanged build; the acceptance map declares them.
- Two vacuous half-oracles in the handed-over suite were closed (AC-5 masked read, `scan_db` scan count).
- No product code was edited.
