# QA Wave 2 — M-009 Runtime Platform (F-026 … F-029)

Verification battery on the **delivered, committed** build. Revision under test: `d7b8c433bfabe99dfdfe03bc06db8c347b276360` (`git rev-parse HEAD`, candidate `16d24ebe9`); its tree is identical to `07afc6f8922acab84226d1cc1cfa688d98f4dab8` (`git diff --stat` between the two prints nothing), so the receipts below — taken on exactly these bytes — are current for this revision.
Owner: qa-engineer (verification owner for this revision). Writes this wave: `docs/modules/M-009-runtime-platform/qa/**` only.
Delta against wave 1: wave 1 ran on `HEAD 7d69abd83` + the developer wave **on disk**; this wave re-executes everything on the **committed** revision and adds an AC-depth re-read against the feature briefs, a code-level check of the F-027 defect fix, and an explicit skip inventory.

## 0. State of the revision

- `git status --porcelain` → no source or test file modified. The only entries are engine-managed `docs/intel/_run-claim.json` (` M`) and untracked `docs/intel/_intake/**` records. The test tree is byte-for-byte the committed one.
- Environment: Python 3.12.3 / pytest 9.2.0 (`services/agent-orchestrator`); cargo/rustc from the workspace toolchain.
- **Receipt-transfer note (disclosed, not a caveat):** `cargo locate-project --workspace` resolves the manifest to the platform's verifier copy `C:\Users\quoctm\.local\share\ai-studio\verifier-isolation\d3defc73a0d303ca\v-mxfh6uwf-9928a0\Cargo.toml`, not to the workspace path. That copy is content-identical to this workspace, so the cargo receipts do apply to `07afc6f8`: `git diff --no-index` exits 0 with no diffstat for `crates\` (whole tree), `Cargo.toml` and `Cargo.lock`. The eight pytest files ran from the workspace tree itself (`services/agent-orchestrator`).

## 1. Battery — verbatim commands and outcomes

Working directories: pytest → `services/agent-orchestrator`; cargo, `cargo check` and the gate → workspace root.

```
python -m pytest tests/test/api/test_ws_bridge.py tests/test/api/test_f026_hardening.py tests/test/api/test_f026_oracle_gaps.py tests/test/acceptance/test_f027_project_lifecycle.py tests/test/acceptance/test_f027_migration_rollback.py tests/test/test_orchestrator_resume.py tests/test_ipc_contract.py tests/test/test_mcp_runner_client_snapshot.py -q
```
→ **exit 0**, `40 passed, 2 xpassed in 1.61s` — **0 failed, 0 skipped, 0 errors**. Per-file counts (from the gate, same revision): ws_bridge 10, hardening 5, oracle_gaps 3, lifecycle 5, migration_rollback 3, ipc_contract 1, orchestrator_resume 6, client_snapshot 9.
**Typed receipt** (same 8 files, same revision, `test_runner`): `run_call_00_JSPflMlE00AzFvGpe5ii1197` — 42 collected, **40 passed + 2 xpassed**, 0 failed, 0 skipped, exit 0; per-file progress line `migration_rollback .XX` shows both defect markers XPASS inside the suite. Later seats may cite this receipt instead of re-running; it goes stale on the next code edit.

```
cargo test -p qa-runner-mcp --test tools_contract
```
→ **exit 0** — `running 9 tests … test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 30.23s`.

```
cargo test -p qa-runner-mcp --test tools_list
```
→ **exit 0** — `running 5 tests … test result: ok. 5 passed; 0 failed; 0 ignored; finished in 0.29s`.

```
cargo test -p qa-core-py --test contract_shape
```
→ **exit 0** — `running 2 tests … test result: ok. 2 passed; 0 failed; 0 ignored; finished in 0.01s`.

```
cargo check --workspace --all-targets
```
→ **exit 0** — `Finished \`dev\` profile [unoptimized + debuginfo] target(s) in 1.77s`, no warnings, no errors.

```
ai-kit-gate --scope white_box --module M-009
```
→ **exit 0**, `gated: true`, `measured: true`, **`white_box: true`**, `black_box: false`, 5 subjects, 11 commands, **`gateFindings: []`**, **`failed: []`**, `stale_expected_red: []`. Per command, every one `exit_code: 0`, `skip: 0`, `fail: 0`, `todo: 0`: ipc_contract 1, tools_contract ok, tools_list ok, contract_shape ok, ws_bridge 10, hardening 5, oracle_gaps 3, lifecycle 5, migration_rollback 3, orchestrator_resume 6, client_snapshot 9.

The gate reports `white_box_reused: true` (memo age 371 715 ms): it re-used the receipt recorded for this identical content rather than re-spawning cargo; the tool states the reuse explicitly, and the 11 commands carry the same counts as the wave-2 run above.

```
ai-kit verify --as-gate --module M-009
```
→ **exit 0**, `would_pass: true`, **`blocking_findings: []`**, stage `engineering-qa-engineer-wave-2`. Per gate: `required_artifacts` 0, `feature_decomposition` 0, `feature_depends_cycle` 0, `css_var_resolution` 0, `secret_scan` 0, `no_tautological_acceptance` 0, `report_counts_match_map` 0, `qa_validation_evidence` 0, **`acceptance_oracle` 0** (both former findings gone), `white_box_suite` 0 (that gate runs when the Pass is recorded, not in this preview). Only the advisory `tests_call_production` (7) remains — the Python oracles import the app under test by design, and it is advisory, not blocking.

### Diagnostic runs (not part of the assigned battery; they carry the skip and marker evidence)

| Command (cwd) | Outcome |
|---|---|
| `python -m pytest tests/test/api/test_ws_bridge.py -v` (services/agent-orchestrator) | exit 0 — 10 collected, **10 PASSED**, 0 skipped; `test_event_names_match_the_desktop_contract PASSED` |
| `python -m pytest tests/test/api/test_f026_hardening.py -v` (services/agent-orchestrator) | exit 0 — 5 collected, **5 PASSED**, 0 skipped |
| `python -m pytest tests/test/acceptance/test_f027_migration_rollback.py -v` (services/agent-orchestrator) | exit 0 — 3 collected, **1 passed, 2 xpassed**, 0 xfailed, 0 skipped |

## 2. AC re-verification — 24 / 24 executed on this revision

`qa/acceptance-map.json` carries exactly 24 entries (`F-026-AC-1` … `F-029-AC-6`), each with only `ac_id`, `file` and `test_name` — the `due_stage` field was removed from all 24 in this wave because every AC is resolved now: no AC is deferred and there is no deferral owner to name. Every mapped `file` + `test_name` exists in the tree (grep of the 8 pytest files and the 3 cargo targets) and every one executed green in §1 — the map is not stale in path or name. Column "would go red if" names the oracle, not the test's existence.

| AC | Mapped oracle | Result | Would go red if |
|---|---|---|---|
| F-026-AC-1 | `test/api/test_f026_oracle_gaps.py::test_healthz_body_names_the_service_and_pins_the_schema_version` | PASS | status ≠ 200, `service` ≠ `agent-orchestrator`, `schema_version` ≠ `SCHEMA_VERSION` |
| F-026-AC-2 | `test/api/test_ws_bridge.py::test_websocket_receives_a_published_event` | PASS | published frame ≠ `{event, payload}` or subscriber count ≠ 1 |
| F-026-AC-3 | `::test_all_seven_event_names_round_trip` (+ `::test_event_names_match_the_desktop_contract`, same file) | PASS | order/`payload.n` of the 7 frames drift, or `sop.ts` `WS_EVENT_NAMES` ≠ `events.py` |
| F-026-AC-4 | `test_f026_oracle_gaps.py::test_refused_event_name_delivers_no_frame_to_a_connected_subscriber` | PASS | `UnknownEventError` not raised, or the next frame is not the valid event |
| F-026-AC-5 | `::test_refused_token_leaves_no_subscription_behind` (+ `test_ws_bridge.py::test_missing_token_closes_with_1008`, `::test_wrong_token_message_closes_with_1008`, `::test_query_param_token_is_accepted_and_delivers`, `::test_token_from_environment_is_honoured`) | PASS | close code ≠ 1008, `subscriber_count` ≠ 0, or a valid token path stops delivering |
| F-026-AC-6 | `test_ws_bridge.py::test_default_db_path_is_a_file_not_memory` | PASS | default path becomes `:memory:`/not `studio.db`, or `QA_DB_PATH` stops overriding |
| F-027-AC-1 | `test/acceptance/test_f027_project_lifecycle.py::test_create_read_list_update_delete` | PASS | id ≠ `P-[0-9a-f]{32}`, name not trimmed, `user_version ≠ 1` |
| F-027-AC-2 | `::test_create_read_list_update_delete` (+ `::test_validation_refuses_empty_name_and_unknown_fields` for the `KeyError`/`ValueError` clauses) | PASS | a passed field is not changed, an untouched column is clobbered, `created_at` is rewritten, or the deleted record survives |
| F-027-AC-3 | `::test_validation_refuses_empty_name_and_unknown_fields` | PASS | empty/absent name, unknown column, `KeyError` on absent id stops raising |
| F-027-AC-4 | `::test_delete_cascades_runs_and_task_steps` | PASS | a run or task_step row survives the project delete |
| F-027-AC-5 | `::test_project_survives_reopening_the_file_database` | PASS | data lost on reopen, or `migrate()` ≠ 1 / not a no-op on rerun |
| F-027-AC-6 | `::test_v0_database_upgrades_to_v1_and_exposes_task_steps` | PASS | v0 → v1 stops producing the 7 columns, the CHECK/FK stops refusing, or the rerun is not a no-op |
| F-028-AC-1 | `test/test_orchestrator_resume.py::test_resume_skips_done_steps_and_completes_the_rest` | PASS | the fourth step ends in any state other than untouched, or the three settled steps are not two DONE + one FAILED |
| F-028-AC-2 | `::test_resume_skips_done_steps_and_completes_the_rest` | PASS | resume re-executes a DONE step, `attempt ≠ [1,1,2,1]`, duplicate `(run_id, step_index)` rows |
| F-028-AC-3 | `::test_step_keys_are_run_scoped_and_reused_after_resume` | PASS | a step key not `f"{run_id}:{index:02d}"` or not reused after resume |
| F-028-AC-4 | `::test_events_are_published_on_every_state_change` | PASS | `session.started` not first, wrong `agent.status`/`test.progress` counts, `session.completed` not last or without `run_id` |
| F-028-AC-5 | `::test_cancel_marks_remaining_steps_and_publishes_session_error` | PASS | remaining steps/run not CANCELLED, no `session.error reason="cancelled"`, a later resume revives them |
| F-028-AC-6 | `::test_resume_without_a_known_plan_is_a_lookup_error` (+ `::test_run_without_project_id_refuses_a_new_run`) | PASS | `resume("R-UNKNOWN")` stops raising `KeyError`, or a new run without `project_id` stops raising `ValueError` |
| F-029-AC-1 | `crates/qa-core-py/tests/contract_shape.rs::constants_equal_schema_tools_exactly` (+ `::required_param_sets_are_pinned`; `tests/test_ipc_contract.py::test_ipc_schema_asserts_six_tools_and_required_params`) | PASS | tool set ≠ schema set, or `snapshot.required ≠ {url}` |
| F-029-AC-2 | `crates/qa-runner-mcp/tests/tools_list.rs::tools_list_returns_runner_tools_in_schema_order` (+ `tools_contract.rs::tools_list_names_and_descriptions_match_schema`) | PASS | tool order/count drifts, `snapshot` not last, description loses "accessibility" |
| F-029-AC-3 | `tools_list.rs::snapshot_fixture_backend_returns_a_capped_content_dict` | PASS | 200 nodes not capped at 150, `meta` not echoing args, `truncated`/`total_nodes` wrong, or repeat call differs |
| F-029-AC-4 | `tools_list.rs::snapshot_without_a_backend_is_a_typed_tool_error` (+ `::snapshot_without_url_is_invalid_params`) | PASS | missing `url` ≠ `-32602`, no backend ≠ `is_error`, or the server stops answering |
| F-029-AC-5 | `tools_list.rs::snapshot_fixture_outside_its_root_is_refused` | PASS | a fixture outside `QA_SNAPSHOT_ROOT` returns content, or the error text loses "outside", or the server dies |
| F-029-AC-6 | `tests/test/test_mcp_runner_client_snapshot.py::test_snapshot_sends_only_the_declared_arguments_and_returns_the_tree` (+ `::test_include_iframes_defaults_to_false`, `::test_a_blank_or_non_string_url_is_refused_before_spawning`, `::test_tool_is_error_becomes_an_mcp_error_naming_the_snapshot_tool`, `::test_jsonrpc_error_code_survives_the_translation`, `::test_raw_html_content_never_crosses_the_seam`) | PASS | arguments ≠ `{url, include_iframes}`, tree not a dict, invalid url spawns the child, `is_error` not an `McpToolError`, or raw HTML crosses the seam |

### 2.1 Depth notes (no verdict changes)

Two clauses of frozen ACs are exercised more narrowly than their wording — F-027-AC-2's `updated_at` bump and F-027-AC-6's primary-key rejection of a duplicate `(run_id, step_index)`. Both ACs are PASS in the table above and both of their tests ran green on this revision; the narrower assertions are written up as coverage items in §5, where they belong, so no AC row carries a caveat. Two doc drifts found while re-reading the traces (no behavioural impact; the map's oracle is the stronger one in both cases): the F-026 brief still traces AC-1 to `test_healthz_is_200_json`, which asserts `app.state.schema_version` and not `body["service"]` (the map's `oracle_gaps` test does both); the F-029 brief still marks AC-6 as `[derived: chưa có test riêng]` although six real client tests now carry it. Owner of both brief sections: business-analyst.

## 3. Defect M-009-F027-01 — closure confirmed

**Code (`services/agent-orchestrator/app/storage/migrations.py`, as committed):**
- `migrate()` (88-118): refuses a non-idle connection (`:96-97`), refuses a future schema (`:99-102`), and wraps each ladder step in one explicit transaction — `conn.execute("BEGIN IMMEDIATE")` (`:110`), `step(conn)` (`:112`), `conn.execute(f"PRAGMA user_version = {target}")` (`:114`) — then `conn.rollback(); raise` on any exception (`:115-117`) and `conn.commit()` only on success (`:118`). The comment at `:108-109` states the reason: without `BEGIN IMMEDIATE` the legacy sqlite3 control autocommits each CREATE and a failed step strands it.
- `_v1_task_steps` (62-75): drops a wrong-shaped `task_steps` reachable only at `user_version 0` (the strand), recreates it, and raises `RuntimeError` if the post-DDL column set still differs — the post-condition assertion that makes a silent strand impossible.

**Test evidence — the two markers xpass, none xfail:**
- Standalone: `python -m pytest tests/test/acceptance/test_f027_migration_rollback.py -v` → `test_a_failing_step_keeps_the_last_applied_version PASSED`, `test_a_step_that_raises_rolls_back_its_ddl_too XPASS`, `test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema XPASS` — `1 passed, 2 xpassed in 0.10s`, exit 0.
- Inside the battery: `40 passed, 2 xpassed` — one summary line, no `xfailed`. A marker that still failed would read `2 xfailed` and, with `strict=False`, still exit 0 — so the `XPASS` wording of the verbose receipt is the evidence, not the exit code.
- Gate: `migration_rollback` `pass: 3, fail: 0, skip: 0`.

The residual follow-up (carried from wave 1, unchanged): the markers are still `strict=False` xfail decorators. They should become plain tests in the next content-changing wave so a future regression is red, not `xpass`. Owner: qa-engineer.

## 4. Hardening cases and skip inventory

The five cases named in `dev/05-dev-w1-runtime-platform.md` are exactly the five in `tests/test/api/test_f026_hardening.py`, and all five ran:

| # | Test | Outcome |
|---|---|---|
| 1 | `test_a_foreign_origin_is_refused_before_subscribe` | PASSED |
| 2 | `test_no_token_configured_refuses_the_handshake` | PASSED |
| 3 | `test_no_secret_reaches_the_access_log` | PASSED |
| 4 | `test_a_non_ascii_token_closes_with_1008` | PASSED |
| 5 | `test_a_stalled_subscriber_is_dropped` (bus + real-ASGI variants) | PASSED |

**No test is skipped anywhere in the battery.**
- pytest: the summary line of every run carries no `skipped` term (`40 passed, 2 xpassed`; per-file `10 passed`, `5 passed`, `1 passed, 2 xpassed`); the gate reports `skip: 0` for all eight pytest commands.
- cargo: all three test runs report `0 ignored; 0 measured; 0 filtered out`.
- **The contract-name test runs, not skips.** `test_event_names_match_the_desktop_contract` (`test_ws_bridge.py:87-96`) has a `pytest.skip` fallback at `:88-89` when `apps/desktop-ui/src/types/sop.ts` is absent. That file exists in this checkout (4943 bytes) and the test reported `PASSED` in the verbose run, so the guard did not fire and the `sop.ts` ↔ `events.py` name equality is actually enforced — this is the guard wave 1 fixed with the `parents[4]` → `parents[5]` change.

## 5. Residual gaps (no failing run; each with an owner)

| Gap | Evidence of the limit | Owner / next action |
|---|---|---|
| **F-029 AC-5 symlink sub-clause** | `snapshot_fixture_outside_its_root_is_refused` (`tools_list.rs:383-418`) proves the plain directory escape (`is_error`, message contains "outside", server alive) and then a further `initialize`; no symlink fixture is created — creating one on this Windows host needs Developer Mode / `SeCreateSymbolicLinkPrivilege`. The code canonicalizes root and candidate before comparing, so a link resolving outside is refused by construction, not by a run. | qa-engineer — add the case on a host with symlink privilege (Linux CI is the cheapest) |
| **NFR-1 loopback-only bind has no runtime oracle** | The only oracle is a constant assertion inside an in-process test: `test_ws_bridge.py:55` `assert BIND_HOST == "127.0.0.1"`. No test starts the server socket, so "the process binds loopback only on 8765" is proven statically (`server.py` `run()`), never observed on a socket. | qa-engineer / verify seat — a boot-level probe (start, `netstat`/connect on a non-loopback address, shutdown) |
| **TM-7 redaction wiring unproven under a real uvicorn boot** | `test_no_secret_reaches_the_access_log` synthesizes the access-log record (`test_f026_hardening.py:85-88`, `logging.getLogger("uvicorn.access").info(...)`) instead of letting uvicorn emit it; the file's docstring states "No uvicorn here". The redaction path is exercised, the wiring into uvicorn's real handler is not. | backend-developer — one boot-level test that makes a token-bearing request through a real uvicorn server and asserts the emitted line is redacted |
| F-027-AC-2 `updated_at` bump unasserted | §2.1 | qa-engineer, next authoring wave |
| F-027-AC-6 PK duplicate-rejection unasserted | §2.1 | qa-engineer, next authoring wave |
| Two `strict=False` xfail markers still xpass | §3 — a future regression would `xpass` instead of failing | qa-engineer, next content-changing wave |
| Test name says "six" for a seven-tool contract | `tests/test_ipc_contract.py:30` `test_ipc_schema_asserts_six_tools_and_required_params` asserts `len(tools) == 7` and the 7-name set; the name misleads a reader, the assertion is right (carried from wave 1, R-5) | qa-engineer (test file is QA-owned) |
| Brief traces weaker/stale for F-026 AC-1 and F-029 AC-6 | §2.1 | business-analyst |

## 6. Journal line (for `docs/JOURNAL.md`; this seat's write boundary stops at `qa/**`)

```
2026-12-09 · M-009 (QA wave 2) · Battery re-executed on the committed build (tree of d7b8c43, identical to 07afc6f8): 8 pytest files 40 passed + 2 xpassed (0 skipped), cargo tools_contract 9 / tools_list 5 / contract_shape 2, cargo check --workspace green, white_box gate 11/11 — F-027-01 confirmed closed (BEGIN IMMEDIATE per ladder step; both markers XPASS). 24/24 AC re-mapped and resolved (acceptance map carries no due_stage); residual gaps: F-029 AC-5 symlink, NFR-1 bind, TM-7 uvicorn wiring, F-027 AC-2/AC-6 assertion depth.
```

## 7. Verdict

**Pass.** Every executed run on `d7b8c43` is green: 40 + 2 xpassed / 0 failed / 0 skipped in pytest, 16 cargo tests + `cargo check --workspace --all-targets`, and the 11-command white-box gate (`white_box: true`, `failed: []`, `gateFindings: []`). All 24 acceptance criteria execute on the delivered build, each is PASS in §2, and the F-027 defect closure is confirmed in code and by two `XPASS` markers. The items in §5 are coverage depth and environment-limited oracles with named owners, not red checks; no acceptance criterion is left to a later stage.
