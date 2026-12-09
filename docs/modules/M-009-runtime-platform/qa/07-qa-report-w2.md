# QA Wave 2 — M-009 Runtime Platform (F-026 … F-029)

**Verdict: PASS.** Every executed run is green on the delivered revision; all 24 acceptance
criteria in `qa/acceptance-map.json` read PASS against the current tree; defect
**M-009-F027-01 is closed**; the five hardening cases named in
`dev/05-dev-w1-runtime-platform.md` are green with nothing skipped. Residual gaps are
coverage-depth and environment limits with named owners (§7) — none of them is a red check and
none is a deferred acceptance criterion.

## 1. Revision and tree state

| Item | Value |
|---|---|
| Revision under test | `da8b767b8b3d71d0fc53ad0d8aa553428af26056` (`git rev-parse HEAD`) — the handed-over validation revision; the battery was executed from scratch on it in this pass (no wave-1 receipt was reused) |
| Previous releases of this tree | `831c486d2` (deepened F-027/F-028 oracles, junction-based F-029 symlink case), `1543a25d3` (docs/evidence/state only), then `da8b767b8` (docs only — `git diff --stat 1543a25d3..HEAD -- services crates apps` prints nothing, so no implementation byte changed between the two) |
| Source/test edits in the worktree | none — `git status --porcelain -- services crates apps` prints nothing, so every number below is the committed build |
| Worktree delta | only engine bookkeeping (`docs/intel/*`, `_evidence.json`, `_state.md`) and the archived wave-2 report; no file that any oracle reads is modified |
| Python | 3.12.3, pytest 9.2.0, rootdir `services/agent-orchestrator` (`configfile: pyproject.toml`) |
| Rust | cargo/rustc 1.96.0; the workspace root resolves through the engine's verifier mirror `…\verifier-isolation\d3defc73a0d303ca\v-mxfj332m-0be744`, and the mirror carries this revision's test files — `tools_list` ran its sixth case (`snapshot_fixture_through_a_symlink_out_of_the_root_is_refused`), which exists only after `831c486d2` |
| Battery window | `2026-12-09T02:47:50Z` → `2026-12-09T02:49:05Z` (`9:47:50`–`9:49:05` local, UTC+7). `git status --porcelain -- services crates apps docs/intel/_gates.json` was **empty before and after** the runs, `git status --porcelain -- …/security` was empty at both ends, and `git rev-parse HEAD` read `da8b767b8` at both ends. Every receipt below was produced inside this window |

## 2. Battery — verbatim commands and counts

### 2.1 Acceptance battery — 8 files, from `services/agent-orchestrator`

```
pytest tests/test/api/test_ws_bridge.py tests/test/api/test_f026_hardening.py tests/test/api/test_f026_oracle_gaps.py tests/test/acceptance/test_f027_project_lifecycle.py tests/test/acceptance/test_f027_migration_rollback.py tests/test/test_orchestrator_resume.py tests/test_ipc_contract.py tests/test/test_mcp_runner_client_snapshot.py -q
```

```
..........................................                               [100%]
42 passed in 1.39s
```

exit 0 at `2026-12-09T02:47:50Z`. Typed receipt `run_call_01_ET_6zgz36LZwrHezcF6vjxH0939`
(`total: 42, passed: 42, failed: 0`). The same eight files were also executed directly as
`python -m pytest <same eight files> -q` → `42 passed in 1.64s`, exit 0.
**0 failed, 0 xfailed, 0 skipped, 0 errors.**

### 2.2 Cargo targets — from the repo root

| # | Command (verbatim) | Result |
|---|---|---|
| 1 | `cargo test -p qa-runner-mcp --test tools_contract` | `test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 30.24s` — exit 0 |
| 2 | `cargo test -p qa-runner-mcp --test tools_list` | `test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.19s` — exit 0 |
| 3 | `cargo test -p qa-core-py --test contract_shape` | `test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s` — exit 0 |
| 4 | `cargo check --workspace --all-targets` | `Finished \`dev\` profile [unoptimized + debuginfo] target(s) in 1.05s` — exit 0, all five crates checked (`qa-core-py`, `qa-supervisor`, `qa-runner-mcp`, `qa-workspace-mcp`) |

Every target prints `0 ignored`: the contract-name cases are `#[test]` functions, not
`#[ignore]`d, and could not have passed silently without running.

`tools_list` test names as executed: `tools_list_returns_runner_tools_in_schema_order`,
`snapshot_fixture_outside_its_root_is_refused`,
`snapshot_fixture_through_a_symlink_out_of_the_root_is_refused`,
`snapshot_fixture_backend_returns_a_capped_content_dict`,
`snapshot_without_a_backend_is_a_typed_tool_error`,
`snapshot_without_url_is_invalid_params`.

### 2.3 Module white-box gate

```
ai-kit-gate --scope white_box --module M-009
```

exit 0, `white_box: true`, `measured: true`, `subjects: 5`, **11 commands**, `failed: []`,
`gateFindings: []`, `stale_expected_red: []`; diagnostics at `2026-12-09T02:48:57.513Z`,
`ran: true`, `pass: true`. Per command (all `ok: true`, `exit_code: 0`) — sum 42 pytest tests:

| Command | pass | fail | skip | todo |
|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test_ipc_contract.py` | 1 | 0 | 0 | 0 |
| `cargo test -p qa-runner-mcp --test tools_contract` | — | — | — | — (`runner: unparsed`, exit 0) |
| `cargo test -p qa-runner-mcp --test tools_list` | — | — | — | — (exit 0) |
| `cargo test -p qa-core-py --test contract_shape` | — | — | — | — (exit 0) |
| `pytest …/test/api/test_ws_bridge.py` | 10 | 0 | 0 | 0 |
| `pytest …/test/api/test_f026_hardening.py` | 5 | 0 | 0 | 0 |
| `pytest …/test/api/test_f026_oracle_gaps.py` | 3 | 0 | 0 | 0 |
| `pytest …/test/acceptance/test_f027_project_lifecycle.py` | 5 | 0 | 0 | 0 |
| `pytest …/test/acceptance/test_f027_migration_rollback.py` | 3 | 0 | 0 | 0 |
| `pytest …/test/test_orchestrator_resume.py` | 6 | 0 | 0 | 0 |
| `pytest …/test/test_mcp_runner_client_snapshot.py` | 9 | 0 | 0 | 0 |

The gate reports `white_box_reused: true`, `white_box_memo_age_ms: 1311967` — its memo was
computed ≈`2026-12-09T02:27:05Z`, i.e. after the last source/test commit (`831c486d2`, 02:25:31Z)
and with `1543a25d3` touching no source or test file. It is corroboration, not the primary
evidence: every command in §2.1–§2.2 was executed fresh by this seat on this revision, and the
per-file counts the gate recorded are bit-identical to the battery's 42.

## 3. Acceptance criteria re-verified — 24 / 24 PASS

Re-read against the current test bodies, not the wave-1 report. The delta since wave 1 is
confined to the three files `831c486d2` touched (`test_f027_project_lifecycle.py`,
`test_f027_migration_rollback.py`, `test_orchestrator_resume.py`) plus `tools_list.rs` and the
new `tools_list` symlink case, so those are the entries re-checked line by line; the rest were
re-confirmed by name and by their green execution in §2.

| AC | Oracle (`file::test`) | What the oracle asserts now | Would go red if | Result |
|---|---|---|---|---|
| F-026-AC-1 | `tests/test/api/test_f026_oracle_gaps.py::test_healthz_body_names_the_service_and_pins_the_schema_version` | `GET /healthz` → 200 with `status="ok"`, `service="agent-orchestrator"`, `schema_version == SCHEMA_VERSION` | the body loses a typed field or the version drifts from migrations | **PASS** |
| F-026-AC-2 | `…/test_ws_bridge.py::test_websocket_receives_a_published_event` | a published event reaches a subscribed socket as one frame | the bus stops fanning out to sockets | **PASS** |
| F-026-AC-3 | `…::test_all_seven_event_names_round_trip` | all seven contract event names publish and arrive | a name is renamed or dropped from the bus | **PASS** |
| F-026-AC-4 | `test_f026_oracle_gaps.py::test_refused_event_name_delivers_no_frame_to_a_connected_subscriber` | a refused name delivers **no** frame to an already-connected subscriber | a bad name leaks a frame or a protocol error into the stream | **PASS** |
| F-026-AC-5 | `…::test_refused_token_leaves_no_subscription_behind` | a refused token leaves `subscriber_count == 0` | a handshake fails after registering the subscription | **PASS** |
| F-026-AC-6 | `test_ws_bridge.py::test_default_db_path_is_a_file_not_memory` | the default DB path resolves to a file on disk, never `:memory:` | the path falls back to memory and state vanishes on restart | **PASS** |
| F-027-AC-1 | `tests/test/acceptance/test_f027_project_lifecycle.py::test_create_read_list_update_delete` | create/get/list/update/delete round trip: `get_project("P-absent") == {}`, `list_projects` returns every row, `delete_project` → `True` then the row is gone | a lookup starts returning `None`, or delete stops reporting `True` | **PASS** |
| F-027-AC-2 | same test, `updated_at` block (lines 65-86) | update bumps `updated_at` **strictly**, and `created_at` plus every other column stays byte-identical | an update rewrites `created_at` or leaves `updated_at` frozen — the wave-1 depth gap, now asserted | **PASS** |
| F-027-AC-3 | `…::test_validation_refuses_empty_name_and_unknown_fields` | empty/blank name and unknown fields are refused before any write | a bad payload lands a row or is silently truncated | **PASS** |
| F-027-AC-4 | `…::test_delete_cascades_runs_and_task_steps` | deleting a project removes its `execution_runs` and `task_steps` | FK cascade is lost and orphans persist | **PASS** |
| F-027-AC-5 | `…::test_project_survives_reopening_the_file_database` | close → reopen (new process image) still reads the project and `migrate()` returns `1` without further change | the file DB loses data or re-runs a migration | **PASS** |
| F-027-AC-6 | `…::test_v0_database_upgrades_to_v1_and_exposes_task_steps` | `user_version == 1`, `task_steps` has the 7 named columns, **PK `(run_id, step_index)` rejects a duplicate row** (lines 198-207), FK rejects an orphan, CHECK rejects `SKIPPED` | the PK is dropped or made non-unique — the wave-1 depth gap, now asserted | **PASS** |
| F-028-AC-1 | `tests/test/test_orchestrator_resume.py::test_resume_skips_done_steps_and_completes_the_rest` | step 2 raises → `RunReport.status = FAILED`, `failed_step = 2`, states `[DONE, DONE, FAILED, PENDING]`, **and the durable `execution_runs` row reads `FAILED`** (lines 81-82) | the report is patched but the stored row is not — the wave-1 depth gap, now asserted | **PASS** |
| F-028-AC-2 | same test, resume half | `resume()` → `DONE`, `skipped == (0, 1)`, `executed == (2, 3)`, `attempt == [1, 1, 2, 1]`, one row per `(run_id, step_index)` (lines 87-105), **and the stored status reads `DONE`** (lines 89-91) | resume re-runs a DONE step or the stored row stays `FAILED` | **PASS** |
| F-028-AC-3 | `…::test_step_keys_are_run_scoped_and_reused_after_resume` | step keys are `R-KEYS:00…02` and the retried step reuses its own key | keys collide across runs or shift after resume | **PASS** |
| F-028-AC-4 | `…::test_events_are_published_on_every_state_change` | `session.started` first, 4 × `agent.status`, 4 × `test.progress`, `session.completed` last with `run_id` | a lifecycle transition stops emitting | **PASS** |
| F-028-AC-5 | `…::test_cancel_marks_remaining_steps_and_publishes_session_error` | remaining steps `CANCELLED`, last event `session.error` with `reason="cancelled"`, stored status `CANCELLED`, and a later `resume()` cannot revive it (`calls == []`) | cancel leaves PENDING rows or resume resurrects a cancelled run | **PASS** |
| F-028-AC-6 | `…::test_resume_without_a_known_plan_is_a_lookup_error` | `resume("R-UNKNOWN")` raises `KeyError` | an unknown run id silently starts a fresh plan | **PASS** |
| F-029-AC-1 | `crates/qa-core-py/tests/contract_shape.rs::constants_equal_schema_tools_exactly` | the Rust constants equal `schema/tools.json` exactly | a tool name/param is added on one side only | **PASS** |
| F-029-AC-2 | `crates/qa-runner-mcp/tests/tools_list.rs::tools_list_returns_runner_tools_in_schema_order` | `tools/list` returns the runner tools in schema order | ordering or membership drifts | **PASS** |
| F-029-AC-3 | `…::snapshot_fixture_backend_returns_a_capped_content_dict` | the fixture backend returns `{nodes, meta}` capped at 150 nodes | the cap is lost or the shape changes | **PASS** |
| F-029-AC-4 | `…::snapshot_without_a_backend_is_a_typed_tool_error` | no backend → `is_error: true`, server stays alive, never a panic or a network fetch | an unconfigured backend panics or fetches the URL | **PASS** |
| F-029-AC-5 | `…::snapshot_fixture_outside_its_root_is_refused` **plus** `…::snapshot_fixture_through_a_symlink_out_of_the_root_is_refused` | a fixture outside `QA_SNAPSHOT_ROOT` is refused; a link that **lives inside** the root but **resolves outside** it is refused as well (`canonicalize` + prefix check) | the confinement compares un-resolved paths and a link escapes, or the outside-root case returns content | **PASS** |
| F-029-AC-6 | `tests/test/test_mcp_runner_client_snapshot.py::test_snapshot_sends_only_the_declared_arguments_and_returns_the_tree` | the client sends exactly `{"url","include_iframes"}`, returns the `{nodes, meta}` tree and never raw HTML | an extra argument is added to the frame or raw HTML crosses the seam | **PASS** |

No AC's test lost its power on this revision. Two map-trace nuances, both green and neither a
gap: (a) F-029-AC-5's map entry names the outside-root case only — the brief's "kể cả qua
symlink" clause is the sibling symlink case in the same file, also green (§7 G1); (b) F-029-AC-6
is now genuinely covered by a client test file (9 tests), so the brief's `[derived: chưa có test
riêng cho client]` note is stale (§7 G5).

### 3.1 Depth closed since wave 1

Wave 1 recorded two AC clauses that were green but unasserted. `831c486d2` closed both; the
battery proves it:

- **F-027-AC-2 `updated_at` bump** → asserted in `test_create_read_list_update_delete`
  (`stored["created_at"] == before["created_at"]`, `stored["updated_at"] > before["updated_at"]`),
  PASS.
- **F-027-AC-6 PK `(run_id, step_index)` duplicate rejection** → asserted by inserting a
  duplicate row and expecting `sqlite3.IntegrityError`, PASS.
- **Bonus depth, F-028-AC-1/AC-2 durable status** → the resume test now reads
  `repository.get_execution_run(...)` after both the crash and the resume
  (`"the crashed run is FAILED in execution_runs"`, `"the completed run is DONE in
  execution_runs, not only in the report"`), so the AC is no longer proven only by the in-memory
  `RunReport`.

A regression in any of those three clauses now reds the suite instead of passing quietly.

## 4. Defect M-009-F027-01 — CLOSED

**Claim:** the v0→v1 migration is atomic — a crash inside a step can no longer strand a partial
`task_steps`.

| Evidence | Result |
|---|---|
| Code | `app/storage/migrations.py:110` `conn.execute("BEGIN IMMEDIATE")`, DDL then `PRAGMA user_version` then `COMMIT` inside one explicit transaction (DR-4); the module docstring names the defect at `:9` |
| Marker discipline | the two former `xfail` markers are gone — the only `xfail` string left in `test_f027_migration_rollback.py` is the docstring sentence at `:15` ("former xfail markers are plain tests now: a regression re-FAILS them instead"); `grep -n "xfail"` over the 8 battery files finds no decorator |
| Execution | `pytest …test_f027_migration_rollback.py -v` → `test_a_failing_step_keeps_the_last_applied_version PASSED`, `test_a_step_that_raises_rolls_back_its_ddl_too PASSED`, `test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema PASSED` (**3 passed**, 0 xfailed, 0 xpass-styled output) |
| Suite-wide | the battery reports `42 passed` with no `xpassed`/`xfailed` counter at all |

The dispatch condition — "the two markers must xpass or pass, never xfail" — is satisfied in the
stronger form: converted to plain tests, so they **pass** today and can only ever **fail** on
regression; an `xfail` is impossible by construction. This is an improvement over the wave-1
state, which rested on `2 xpassed`.

## 5. Hardening cases — 5 / 5 green, nothing skipped

`pytest tests/test/api/test_f026_hardening.py tests/test/api/test_ws_bridge.py tests/test/acceptance/test_f027_migration_rollback.py -v` → **18 passed in 1.09s**, exit 0. The five cases named in
`dev/05-dev-w1-runtime-platform.md:14-18`, each `PASSED`:

| Case | Threat | Result |
|---|---|---|
| `test_a_foreign_origin_is_refused_before_subscribe` | TM-1 | PASSED |
| `test_no_token_configured_refuses_the_handshake` | TM-2 | PASSED |
| `test_no_secret_reaches_the_access_log` | TM-4 | PASSED |
| `test_a_non_ascii_token_closes_with_1008` | TM-2 | PASSED |
| `test_a_stalled_subscriber_is_dropped` | TM-3 | PASSED |

**No test is skipped.** `test_event_names_match_the_desktop_contract` (`test_ws_bridge.py:87`,
the case whose body carries `pytest.skip` at `:89` when the desktop contract file is missing)
printed `PASSED [ 55%]` in the verbose run: the guard found `SOP_TS` and the contract comparison
executed. Suite-wide the skip counter is `0` in all eight pytest commands the gate recorded, and
the battery prints no "skipped" segment at all.

## 6. Two independent oracles on the release claim

| Claim | Oracle A | Oracle B |
|---|---|---|
| 42 acceptance tests green | this seat's battery, `run_call_01_ET_6zgz36LZwrHezcF6vjxH0939` (42 passed) | `ai-kit-gate --scope white_box --module M-009`, per-file counts summing to 42, `failed: []`, `skip: 0` everywhere |
| M-009-F027-01 closed | migration test file, 3 passed, no markers | `migrations.py:110` `BEGIN IMMEDIATE` … `COMMIT` under `try/except` in one explicit transaction |
| F-029 AC-5 symlink clause | Rust test `…symlink_out_of_the_root_is_refused`, PASSED | code path: `canonicalize` on both sides then prefix check (test comment `tools_list.rs:435-451`) |
| No silent skip of the contract-name case | verbose `PASSED` line | gate `skip: 0` on `test_ws_bridge.py` (10 pass / 0 skip) |

Not run in this wave, and why: `cargo clippy` and Python `ruff` are not in the assigned battery
nor in M-009's 11-command white-box scope (`ruff` is not installed in this environment);
`cargo check --workspace --all-targets` is the assigned typecheck gate and is green. No black-box
gate was requested for this module (`black_box: []`).

## 7. Residual gaps, with owners

None of these reds a check; each is a named coverage, environment or infrastructure limit.

| # | Gap | Impact | Owner |
|---|---|---|---|
| G1 | **F-029 AC-5, form of the symlink.** The clause is covered and green, but on this host the case very likely exercised the `mklink /J` directory-junction branch: a real Windows file symlink needs `SeCreateSymbolicLinkPrivilege`, and the test treats `ERROR_PRIVILEGE_NOT_HELD` (1314) as the trigger for the junction fallback while any other error is a hard assert (so it can never vanish into a skip). The literal file-symlink branch also exists for `#[cfg(unix)]`. | The escape is refused through the identical `canonicalize`-then-prefix path either way, so acceptance stands; only the *form* is host-dependent. | qa-engineer — a Linux CI job exercises the true POSIX symlink branch for free |
| G2 | **NFR-1 loopback bind has no runtime oracle.** `app/api/server.py` passes a loopback host to uvicorn, but no test boots a real server and asserts that a non-loopback bind is refused or unreachable. | A config regression to `0.0.0.0` would not red any suite. | backend-developer to add a boot-level refusal test (or qa-engineer in a follow-up wave) |
| G3 | **TM-7 redaction wiring unproven under a real uvicorn boot.** `test_no_secret_reaches_the_access_log` formats the `uvicorn.access` record through the app's filter; it does not assert the wiring under a live uvicorn process (TestClient only). | A filter installed on the wrong logger would keep the unit green. | backend-developer, with security-auditor as reviewer |
| G4 | **TM-6 (Medium) still open** — the client authenticates to the server but not the reverse, so a listener on the UI's endpoint can harvest the token. Carried over from `security/03-threat-model.md`; out of M-009's scope. | Token theft on a mis-bound UI endpoint. | WO-5 frontend + backend-developer |
| G5 | **Brief/map trace drift.** `F-029-snapshot-tool/feature-brief.md:45` still says `[derived: chưa có test riêng cho client]` although 9 client tests exist; `:44` (AC-5) traces only the outside-root case and omits the symlink case; `F-026-ws-bridge/feature-brief.md:39` traces AC-1 to `test_healthz_is_200_json` (status only) while the typed body clauses are proven by `test_f026_oracle_gaps.py:46`. | Documentation only; the map itself is correct and green. | business-analyst |
| G6 | **R-5 name sweep in QA-owned files** (`test_ipc_contract.py` still says "six_tools"; the stale comment at `tools_list.rs:2`). Cosmetic. | Reader confusion only. | qa-engineer, next wave |
| G7 | **`SEAT_MUTATION_SHADOW` (infrastructure, blocks the record — not an AC).** The runtime refuses this seat's Pass with `[seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (docs/modules/M-009-runtime-platform/security/06-security-review.md), and no other writer can be attributed, so the change is charged to this seat (mode=shadow)`. The file itself is **clean**: `git status --porcelain -- docs/modules/M-009-runtime-platform/security` is empty and the file equals HEAD `da8b767b8`. Six consecutive rounds ended on this refusal while every executed run stayed green (last green round 2026-12-09T02:48:57Z), so this is runtime accounting noise, not a product or oracle defect. Resolution is a dispatcher-side deferral, not a code change: `ai-kit-state-recover op=defer_known_defects kind=module id=M-009 target_stage=engineering-qa-engineer-wave-2`. No acceptance criterion is deferred by this item. | The lane cannot record the Pass and so cannot advance to evidence audit/release until the defect is deferred. | software-project-manager |

## 8. Hygiene and hand-off

- Receipts: pytest `run_call_01_ET_6zgz36LZwrHezcF6vjxH0939` (42/42), gate diagnostics
  `2026-12-09T02:48:57.513Z` (11 commands, `pass: true`), cargo runs quoted verbatim in §2.2.
  Every receipt in this report was produced **in this wave, on this revision**; no wave-1
  receipt was reused.
- `qa/acceptance-map.json` is unchanged by this wave: 24 entries, no `due_stage`, each `ac_id`
  mapped to a file and a test name that exists and executed green.
- No file outside `docs/modules/M-009-runtime-platform/qa/**` was written; no production or
  test file was edited; `_state.md`, `_evidence.json` and `_run-claim.json` were not touched.
- Suggested journal line for `docs/JOURNAL.md` (owner: module driver, on release):
  `2026-12-09 — M-009 W2 verification: 42 acceptance tests + 11 white-box commands green on 1543a25d3; F-027 migration atomicity (M-009-F027-01) closed with the xfail markers converted to plain regression tests; F-029 AC-5 symlink clause now has a live oracle via NTFS junction on hosts without symlink privilege.`

## 9. Post-M-010 defect check — two schema-version pins reconciled (2026-12-09)

**Trigger.** After M-010 merged `900b17b9e`, `app/storage/migrations.py` reads
`SCHEMA_VERSION = 2` with the ladder `1: _v1_task_steps`, `2: _v2_site_model`. Two M-009 oracles
still pinned the retired literal and reddened in the *unfiltered* white-box gate. Reproduced
before touching anything, on revision `420d641c2df9bb541a4e239863a60239a6648016`:

```
$ pytest tests/test/acceptance/test_f027_migration_rollback.py tests/test/api/test_ws_bridge.py -q
..FF.........                                                            [100%]
E       assert 2 == 1
E        +  where 2 = migrations.SCHEMA_VERSION
tests\test\acceptance\test_f027_migration_rollback.py:71: AssertionError
E       assert 2 == 1
E        +  where 2 = <starlette.datastructures.State object at ...>.schema_version
tests\test\api\test_ws_bridge.py:54: AssertionError
FAILED tests/test/acceptance/test_f027_migration_rollback.py::test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema
FAILED tests/test/api/test_ws_bridge.py::test_healthz_is_200_json
2 failed, 11 passed in 2.18s
```

Both reds are the pin, not the behaviour: the ladder and the bridge already reported the correct
head (`2`) — the assertions named a stale number.

### 9.1 What changed (test-only)

| File | Before | After |
|---|---|---|
| `tests/test/acceptance/test_f027_migration_rollback.py:71` | `assert migrations.migrate(conn) == migrations.SCHEMA_VERSION == 1` | `assert migrations.migrate(conn) == migrations.SCHEMA_VERSION` **plus** `assert migrations.current_version(conn) == migrations.SCHEMA_VERSION` (second oracle: the persisted `user_version`, not only `migrate()`'s return) |
| `tests/test/api/test_ws_bridge.py:54` | `assert app.state.schema_version == 1` | `from app.storage import migrations` and `body["schema_version"] == app.state.schema_version == migrations.SCHEMA_VERSION`, **plus** `migrations.current_version(app.state.connection) == migrations.SCHEMA_VERSION` |

The assertions got *stronger*, not weaker: each now also compares the persisted `PRAGMA
user_version` of the very connection under test, so a bridge that hardcodes the constant while the
ladder did not reach it, or a ladder that reports a head it never committed, still reds.

**Rollback premise re-checked (not assumed).** With v2 in the ladder the real `_v2_site_model`
runs after the restored `_v1_task_steps` in
`test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema`. The pre-edit run proves it
executes and commits: `migrate()` returned `2` (the assertion's left side) rather than raising, so
v2's six `CREATE TABLE`s succeeded on the base schema's `projects` table. The test's other
assertions are unchanged and still executed: `task_steps` has exactly the 7 named columns after
the retry, and the two atomicity tests (`…_keeps_the_last_applied_version` →
`current_version == 0`, `…_rolls_back_its_ddl_too` → no `task_steps`) keep their `0` because a
crash inside step 1 never commits — those `0`s are "last fully applied version", not a head pin,
and were deliberately left alone.

Version-pin sweep over both files and the rest of the suite
(`grep "schema_version == 1|SCHEMA_VERSION == 1|user_version = 1"` over
`services/agent-orchestrator/tests`): the only other `user_version = 1` is
`test_explorer_site_model_store.py:303`, which *deliberately* builds a v1 database to exercise
M-010's v0/v1→v2 upgrade — a fixture, not a pin, and out of this work order's scope. The
`"schema_version": 2` literals under `tests/test/generator_*` and
`test_explorer_site_model_store.py` are the case-set / site-model payload schema
(`SITE_MODEL_SCHEMA_VERSION`), a different contract from the SQLite ladder, already at 2.

Note on §3: its F-027-AC-5 prose ("`migrate()` returns `1`") describes the wave-2 revision
`da8b767b8`, where the ladder head *was* 1; M-010 moved the head to 2 and the oracle now reads
`SCHEMA_VERSION`. No AC text changed.

### 9.2 Receipts on this revision

Exact-file run — from `services/agent-orchestrator`:

```
$ pytest tests/test/acceptance/test_f027_migration_rollback.py tests/test/api/test_ws_bridge.py -q
.............                                                            [100%]
13 passed in 1.34s
```

exit 0. Typed receipt `run_call_00_ET_9ke0n1U7M7E0vMfYEBOv7689` (`total: 13, passed: 13,
failed: 0`).

Module gate:

```
$ ai-kit-gate --scope white_box --module M-009
```

exit **0**, `white_box: true`, `measured: true`, `subjects: 5`, **11 commands**,
`failed: []`, `gateFindings: []`, `stale_expected_red: []`; diagnostics at
`2026-12-09T07:45:59.747Z` (`ran: true`, `pass: true`). The two files this check touched inside
the gate: `test_ws_bridge.py` **10 pass / 0 fail / 0 skip** (2.23 s) and
`test_f027_migration_rollback.py` **3 pass / 0 fail / 0 skip** (1.26 s); the other nine commands
(`test_ipc_contract` 1, three cargo targets ok, `test_f026_hardening` 5, `test_f026_oracle_gaps`
3, `test_f027_project_lifecycle` 5, `test_orchestrator_resume` 6,
`test_mcp_runner_client_snapshot` 9) were green as in §2.

**Acceptance receipts for this revision need no extra run.** All 24 entries of
`qa/acceptance-map.json` resolve to 7 files
(`test_f026_oracle_gaps.py`, `test_ws_bridge.py`, `test_f027_project_lifecycle.py`,
`test_orchestrator_resume.py`, `test_mcp_runner_client_snapshot.py`,
`crates/qa-core-py/tests/contract_shape.rs`, `crates/qa-runner-mcp/tests/tools_list.rs`), and
every one of those commands executed inside the gate run above — so each AC carries a receipt that
postdates the edit, and no case had to be run separately. The edited case `test_healthz_is_200_json`
is the sibling oracle of F-026-AC-1 (which the map traces to
`test_f026_oracle_gaps.py::test_healthz_body_names_the_service_and_pins_the_schema_version`, also
green): both now compare the healthz body to `migrations.SCHEMA_VERSION`.

### 9.3 Boundary and hand-off

- Edited exactly the two test files plus this section. No `app/**`, no M-010..M-014 path, no
  `_state.md` / `_evidence.json`, no commit. `git status --porcelain -- services crates apps`
  lists only the two test files.
- The M-009 24-AC verdict of §3 is unchanged by this check: no oracle asserts a weaker property
  and none lost a clause.
- Defect-check owner note: `test_f027_migration_rollback.py` is M-009-owned code whose premise now
  depends on M-010's `_v2_site_model`. If a future ladder step ships with a destructive DDL, this
  retry test will red first — that is the intended guard, so treat such a red as a migration
  finding, not a flaky pin.
- Suggested journal line for `docs/JOURNAL.md` (owner: module driver; this seat's write grant does
  not include that file):
  `2026-12-09 — M-009 defect check after M-010 (SCHEMA_VERSION 1→2): removed the last two hardcoded schema-version pins in test_f027_migration_rollback.py and test_ws_bridge.py, replacing them with migrations.SCHEMA_VERSION plus a persisted-user_version oracle; both files green (13 passed on 420d641c2) and M-009 white-box gate exit 0 with 11 commands, failed [].`
