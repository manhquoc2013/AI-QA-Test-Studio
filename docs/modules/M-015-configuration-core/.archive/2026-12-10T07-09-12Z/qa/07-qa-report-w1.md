---
module: M-015
stage: engineering-qa-engineer-wave-1
status: complete
verdict: pass
authored: 2026-12-10
inputs:
  - module-brief.md
  - ba/00-lean-spec.md
  - _features/F-054-typed-settings-registry/feature-brief.md
  - _features/F-055-scope-precedence/feature-brief.md
  - _features/F-056-settings-api-audit/feature-brief.md
  - design/00-design-plan.md (§3 contracts, §6 acceptance mapping)
  - docs/intel/_intake/TRI-1796882447492-3793.json
test-files:
  - services/agent-orchestrator/tests/test/test_settings_registry.py
  - services/agent-orchestrator/tests/test/test_settings_resolve.py
  - services/agent-orchestrator/tests/test/test_settings_api.py
acceptance-map: qa/acceptance-map.json
---

# M-015 QA report — wave 1 (acceptance map + red oracle)

## 1. Result in one paragraph

All 21 acceptance criteria of F-054/F-055/F-056 are mapped to executable tests in the
three files the BA spec names (28 map entries, 30 test cases). The suite is **red as
designed**: 29 failed, 1 passed — every red fails on the missing product (`No module
named 'app.settings'`) or on the missing schema-v6 step, not on a broken test. The one
green is reused M-009 behaviour: a database newer than this build is already refused
before any DDL. Product code is not this stage's deliverable; the oracle is.

## 2. Acceptance map (see `qa/acceptance-map.json`)

| Feature | AC | Oracle (test) | Level |
|---|---|---|---|
| F-054 | AC-1 | `test_schema_returns_every_registered_key_once_with_a_closed_type_set` | HTTP `/settings/schema` + row count |
| F-054 | AC-2 | `test_a_duplicate_key_fails_fast_naming_the_key_and_no_app_serves` | catalog + `create_app` |
| F-054 | AC-3 | `test_a_key_without_type_missing_scopes_or_an_open_type_is_refused` (3 cases) | catalog + `create_app` |
| F-054 | AC-4 | `test_an_unregistered_key_is_422_unknown_key_and_writes_nothing` | HTTP 422 + 0 rows/audit |
| F-054 | AC-5 | `test_the_type_gate_refuses_422_and_stores_one_canonical_value` | HTTP 422 + stored `value_json` |
| F-054 | AC-6 | `test_the_default_is_a_registry_property_and_reading_creates_no_row` | HTTP read + 0 rows |
| F-054 | AC-7 | `test_schema_v6_is_one_additive_step_with_the_documented_table_shape`; `test_a_database_newer_than_this_build_is_refused_before_any_ddl` | `migrate()` + `sqlite_master` + CHECK probes |
| F-055 | AC-1 | `test_the_ladder_prefers_project_over_workspace_over_global`; `..._does_not_depend_on_write_order` | HTTP read after each delete |
| F-055 | AC-2 | `test_explain_lists_three_layers_in_order_with_exactly_one_effective` | `/settings/explain` + `GET` |
| F-055 | AC-3 | `test_removing_an_override_returns_the_inherited_value_and_one_audit_row` | HTTP + audit count |
| F-055 | AC-4 | `test_two_projects_sharing_a_workspace_never_read_each_others_values` | HTTP + SQL row filter |
| F-055 | AC-5 | `test_scope_identity_is_validated_before_any_write` | HTTP 422 codes + CHECK |
| F-055 | AC-6 | `test_a_key_allowed_scopes_restricts_where_it_may_be_written` | HTTP 422 + 0 rows |
| F-055 | AC-7 | `test_an_unset_key_with_a_null_default_resolves_null_and_source_none` | HTTP read + explain |
| F-056 | AC-1 | `test_the_etag_tracks_the_revision_and_a_stale_write_is_409`; `..._if_revision_is_422`; `..._zero_creates_a_row_and_then_conflicts` | `ETag` + row revision |
| F-056 | AC-2 | `test_delete_answers_204_on_match_409_when_stale_428_without_a_header_and_404` | 204/409/428/404 + row |
| F-056 | AC-3 | `test_every_change_appends_one_audit_row_with_old_and_new_values`; `test_refusals_and_reads_append_no_audit_row`; `test_an_audit_write_failure_rolls_the_change_back` | audit rows + rollback |
| F-056 | AC-4 | `test_the_audit_table_refuses_update_and_delete_from_any_connection` | triggers, two connections, 20 changes |
| F-056 | AC-5 | `test_secret_refs_are_stored_as_refs_and_a_literal_is_refused` | 21 writes, `scan_db`, `caplog`, responses |
| F-056 | AC-6 | `test_settings_changed_fires_once_after_commit_and_never_on_rollback` | real `EventBus` subscriber |
| F-056 | AC-7 | `test_validate_is_a_dry_run_that_reports_instead_of_writing` | 200 `valid:false` + 0 rows |
| NFR-1 | — | `test_one_read_of_fifty_keys_stays_within_four_statements` | `set_trace_callback` |

Depth follows risk: every Must AC has two oracles where two exist (HTTP answer **and**
the persisted row / `sqlite_master` / audit count). Boundaries covered: `if_revision`
`0/1/2/3`, `revision>=1`, `stale/current`, `DELETE` before/after, `0` and `50` keys,
`20` and `21` audit rows, absent vs null default, empty vs unknown `scope_id`.

## 3. Executed evidence (this revision, workspace root)

Command (the stage verify command, executed as given — shell form, cwd `services/agent-orchestrator`):

`cd services/agent-orchestrator && python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q`

Result: **29 failed, 1 passed in 1.05 s**, exit code 1 — red as expected (same run also
recorded through the runner as `run_call_00_DHRx87n3wjLmrX9PYT7i9778`). The per-file
receipts below split the same 30 cases by file:

| File | Receipt | Result |
|---|---|---|
| `test_settings_registry.py` | `run_call_00_lyOkLbnl2YO8CHM1LYpJ9563` | **1 passed, 9 failed, 10 total** |
| `test_settings_resolve.py` | `run_call_00_NCZ1QLlQrw2L8kbhSonI3656` | **8 failed, 8 total** |
| `test_settings_api.py` | `run_call_00_ET_rKmaSdByRHp3CGezjb8C7276` | **12 failed, 12 total** |

Failure text, verbatim (26 of 29):

```
missing implementation seam app.settings.registry (No module named 'app.settings')
```

The remaining reds are the schema step:

```
tests\test\test_settings_registry.py:402: AssertionError
E   assert 'app_settings' in {'projects': "CREATE TABLE projects ...", ...}
```

The single green is `test_a_database_newer_than_this_build_is_refused_before_any_ddl`
— M-009 behaviour, reused rather than re-derived (`SCHEMA_VERSION = 5` at
`app/storage/migrations.py:36`).

Coverage is *collected*, not silently skipped: `1 + 9 + 8 + 12 = 30` cases ran, and a
red run of 30 is distinguishable from a run that collected nothing.

A superseded run (`run_call_00_qMQaBYRQ5KaFbqiqz99C6684`, 1 passed / 28 failed of 29)
was taken before `design/00-design-plan.md` landed; the oracle was then aligned to the
ratified contract (§5) and the three runs above supersede it.

## 4. Gates

| Gate | Command | Outcome |
|---|---|---|
| Lint (new tests) | `python -m ruff check tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py` (cwd `services/agent-orchestrator`) | **exit 0** — "All checks passed!" |
| Lint (product paths, brief) | `python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py` | **exit 1, expected**: `E902 The system cannot find the file specified` on `app/api/settings_router.py` and `app/settings` — those are the developer's deliverables and do not exist yet. `server.py` and `migrations.py` themselves lint clean. |
| Layer invariant | `python scripts/check_layers.py` | **exit 0** — "check_layers: OK — 98 file(s) scanned, imports clean" |
| Combined suite run (stage verify command) | `pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q` | **exit 1 as expected** — `29 failed, 1 passed in 1.05s` (shell form) and `1 passed, 29 failed, 30 total in 1.23s` through the runner (`run_call_00_DHRx87n3wjLmrX9PYT7i9778`); the union of the three per-file receipts. An earlier attempt was refused before start (`waited 600 s, the admission wait bound, for free host memory`); the runs above are the executed ones. |

## 5. Contract the oracle holds (design §3, ratified after this wave started)

The oracle was rewritten to the design plan's names rather than to a self-invented
seam; a developer building from the design sees no test asking for anything else.

* `create_app(..., settings_keys: Iterable[SettingKey])` — catalog built before any
  file is touched (`settings_keys`, not a pre-built registry object).
* `app.settings.registry` — `SettingKey`, `SETTING_TYPES`, `RegistryCatalog(keys)`,
  `RegistryError` / `DuplicateSettingKey` / `UntypedSettingKey`.
* Schema v6 — exactly 7 columns `key, scope, scope_id, value_json, revision,
  updated_at, updated_by`; PK `(key, scope, scope_id)` in that order; 3 CHECKs;
  `app_settings_audit` + index `app_settings_audit_key_at` + 2 abort triggers.
* Wire shape — `{"items":[...]}` on list routes, `ETag` header only when exactly one
  item (`/settings?...&key=`), top-level `code` on errors, `{revision}` + `ETag` on a
  successful write, `{valid,errors,normalized_value}` on validate, `{current_revision}`
  on 409.
* Workspace `scope_id` is the **normalized** `projects.workspace_path`
  (`normalize_workspace_id`: lower-case, one separator, no trailing slash) — hence
  fixtures seed `d:/ws/...`, and a response echoes the canonical form.

Container key tolerance: the oracle accepts `items` (and legacy aliases) on list
responses because the AC text does not name the envelope; every *value*, status code
and error `code` is asserted strictly.

## 6. Gaps, risks and assumptions

**Gap — design §6 security oracles are not yet authored (owner: QA wave-2 delta).**
The design's acceptance mapping names five security-gate tests this wave does not
contain: `test_all_seven_settings_routes_are_401_without_a_token` (TM-1, incl. "0
statements before the 401"), TM-3 (secret default literal refused at boot + masked
`/settings/schema` default), TM-4 (`delete_project` ⇒ 0 rows), TM-5 (`{"password": …}`
on a non-secret key ⇒ 422 `secret_literal`, no 500), TM-6 (`actor` in the body cannot
override `local:operator`). They are security claims, not ACs; the utility security
audit will require them. Wave 2 must add them or the audit will.

**Gap — NFR-2 and the latency halves of NFR-1 are not asserted.** A wall-clock p99
bound on a shared host is a flake generator; the deterministic statement-count oracle
(≤4 `SELECT` for 50 keys × 3 layers) is in place instead. Measure latency once on the
release host, not in CI.

**Risk — F-056-AC-5's env example cannot hold (owner: business-analyst, doc fix).**
The AC states `{"$secret": "env://OPENAI_API_KEY"}` ⇒ 200. BR-F056-4 orders the API to
reuse `parse_secret_ref`, whose `ENV_KEY_PREFIXES`/`ENV_KEY_DENY`
(`app/security/secrets.py:26-27`, M-012 security R3/T2) refuse any non-`QA_/TEST_/E2E_`
name and `OPENAI` outright; the design explicitly *rejected* widening it so the
example resolves (§2 "Rejected (d)"). The oracle therefore stores `env://QA_STUDIO_MODEL*`
and asserts the AC's literal is 422. **The AC text needs amending to a legal ref** —
no product change.

**Assumption — OD-3 stays open.** `DEFAULT_SETTING_KEYS = ()`, so a production app
serves an empty `/settings/schema`; only tests inject keys. Owner: project manager /
product owner.

**Out of scope for this stage (write scope).** The feature briefs still carry
`## Testing Strategy → (populated by qa stage)`; this stage's ticket names only the three
test files, the map and this report, so the briefs were not edited. Owner: QA at
finalize, or the BA on request.

**Brittleness to watch.** The v6 boundary test drives the ladder through
`migrations._LADDER[...]` to reach `SCHEMA_VERSION - 1`; a restructure of the private
ladder (not of `migrate()`) would need this helper updated. The AC itself only freezes
`migrate()` behaviour, so the helper is the test's business, not the product's.

## 7. What green means in wave 2

Wave 2 is green when the same three files pass 30/30 with no test edited. If a test has
to change, the change is a contract change and comes back through this seat. The suite
run for wave 2 belongs to the test seat (single combined command, §4); the red baseline
above is the reference for "expected before development, not a regression".
