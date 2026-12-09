# QA Wave 2 — M-009 Runtime Platform (F-026 … F-029)

Verification battery on the committed build, **reworked after the evidence audit** (`evidence-audit/09-evidence-audit-report.md`, Changes-requested). Every audit finding is closed inside this stage's test scope; §8 maps finding → edit → check.

Revision under test: `d7b8c433bfabe99dfdfe03bc06db8c347b276360` (`git rev-parse HEAD`), whose tree is identical to `07afc6f8922acab84226d1cc1cfa688d98f4dab8` (empty `git diff --stat`), **plus this wave's four test-file edits** (§8). No production file changed.
Owner: qa-engineer (verification owner for this revision). Writes: `docs/modules/M-009-runtime-platform/qa/**` and the four acceptance-test files QA owns.

## 0. State of the tree

- `git diff --numstat -- services crates apps` lists exactly the wave-2 delta and nothing else:
  `93/0 crates/qa-runner-mcp/tests/tools_list.rs`, `10/27 …/test_f027_migration_rollback.py`, `24/1 …/test_f027_project_lifecycle.py`, `8/0 …/test_orchestrator_resume.py`. No `app/` or `crates/*/src/` path appears, so the delivered implementation is untouched.
- Environment: Python 3.12.3 / pytest 9.2.0; cargo from the workspace toolchain.
- **Build-path note (explains the receipts below):** a bare `cargo test` issued from this seat resolves the manifest into a cached verifier-isolation copy of the workspace, which can lag the worktree. The authoritative runs therefore pass an explicit manifest: `cargo test --manifest-path …\crates\<crate>\Cargo.toml --test <target>` and `cargo check --manifest-path …\Cargo.toml --workspace --all-targets`; the compile lines name `D:\Works\Tools\AI-QA-Test-Studio\crates\…`, i.e. the real tree. The gate (below) corroborates with its own pinned commands.

## 1. Battery — verbatim commands and outcomes (post-fix)

```
pytest tests/test/api/test_ws_bridge.py tests/test/api/test_f026_hardening.py tests/test/api/test_f026_oracle_gaps.py tests/test/acceptance/test_f027_project_lifecycle.py tests/test/acceptance/test_f027_migration_rollback.py tests/test/test_orchestrator_resume.py tests/test_ipc_contract.py tests/test/test_mcp_runner_client_snapshot.py
```
cwd `services/agent-orchestrator` → **exit 0**, **42 collected, 42 passed**, 0 failed, 0 skipped, 0 xfailed, 0 xpassed.
**Typed receipt `run_call_00_TiFhGkCvF5Fyw4TUo5uz5484`.** Per file: ws_bridge 10, hardening 5, oracle_gaps 3, lifecycle 5, migration_rollback 3 (all plain now, §8-M5), orchestrator_resume 6, ipc_contract 1, client_snapshot 9.

```
cargo test --manifest-path "D:\Works\Tools\AI-QA-Test-Studio\crates\qa-runner-mcp\Cargo.toml" --test tools_contract
```
→ **exit 0** — `9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 30.78s`.

```
cargo test --manifest-path "D:\Works\Tools\AI-QA-Test-Studio\crates\qa-runner-mcp\Cargo.toml" --test tools_list
```
→ **exit 0** — `running 6 tests … 6 passed; 0 failed; 0 ignored; finished in 0.49s` (5 contract cases + the new symlink case). Compiled `qa-runner-mcp v0.1.0 (D:\Works\Tools\AI-QA-Test-Studio\crates\qa-runner-mcp)`.

```
cargo test --manifest-path "D:\Works\Tools\AI-QA-Test-Studio\crates\qa-core-py\Cargo.toml" --test contract_shape
```
→ **exit 0** — `2 passed; 0 failed; 0 ignored; finished in 0.00s`.

```
cargo check --manifest-path "D:\Works\Tools\AI-QA-Test-Studio\Cargo.toml" --workspace --all-targets
```
→ **exit 0** — `Finished \`dev\` profile [unoptimized + debuginfo] target(s) in 0.46s`, no warnings or errors.

```
ai-kit-gate --scope white_box --module M-009
```
→ **exit 0**, `gated: true`, `measured: true`, **`white_box: true`**, `pass: true`, `failed: []`, `gateFindings: []`, `stale_expected_red: []`, 11 commands, diagnostics at **`2026-12-09T02:23:20.147Z`**. Per command `ok: true`, `exit_code: 0`, `fail: 0`, `skip: 0`: ipc_contract 1, tools_contract ok, tools_list ok, contract_shape ok, ws_bridge 10, hardening 5, oracle_gaps 3, lifecycle 5, migration_rollback 3, orchestrator_resume 6, client_snapshot 9.

```
ai-kit verify --as-gate --module M-009 --stage engineering-qa-engineer-wave-2
```
→ **exit 0**, `would_pass: true`, **`blocking_findings: []`**. Per gate: `required_artifacts` 0, `feature_decomposition` 0, `feature_depends_cycle` 0, `css_var_resolution` 0, `secret_scan` 0, `no_tautological_acceptance` 0, `report_counts_match_map` 0, `qa_validation_evidence` 0, **`acceptance_oracle` 0**, `white_box_suite` 0 (recorded with the Pass). The same invocation without `--stage` (module state now sits at the auditor seam) resolves to `utility-evidence-auditor` and is also 0-findings. Only the advisory `tests_call_production` (7) remains — the Python oracles import the app under test by design.

### Diagnostic runs (carried from this wave; they prove the skip and marker state)

| Command (cwd) | Outcome |
|---|---|
| `python -m pytest tests/test/api/test_ws_bridge.py -v` (services/agent-orchestrator) | 10 collected, 10 PASSED, 0 skipped; `test_event_names_match_the_desktop_contract PASSED` |
| `python -m pytest tests/test/api/test_f026_hardening.py -v` | 5 collected, 5 PASSED, 0 skipped |
| `cargo test … --test tools_list` **before** the symlink case (pre-fix baseline) | 5 passed — the figure the audit graded |

## 2. AC re-verification — 24 / 24 executed on this revision

`qa/acceptance-map.json` carries **24 entries**, each with only `ac_id`, `file`, `test_name` — **no `due_stage`** (removed from all 24: every AC is resolved now, so there is no deferral owner). All 24 mapped functions exist and ran green in §1. Column "would go red if" names the oracle.

| AC | Mapped oracle | Result | Would go red if |
|---|---|---|---|
| F-026-AC-1 | `test/api/test_f026_oracle_gaps.py::test_healthz_body_names_the_service_and_pins_the_schema_version` | PASS | status ≠ 200, `service` ≠ `agent-orchestrator`, `schema_version` ≠ `SCHEMA_VERSION` |
| F-026-AC-2 | `test/api/test_ws_bridge.py::test_websocket_receives_a_published_event` | PASS | published frame ≠ `{event, payload}` or subscriber count ≠ 1 |
| F-026-AC-3 | `::test_all_seven_event_names_round_trip` (+ `::test_event_names_match_the_desktop_contract`) | PASS | order/`payload.n` of the 7 frames drift, or `sop.ts` `WS_EVENT_NAMES` ≠ `events.py` |
| F-026-AC-4 | `test_f026_oracle_gaps.py::test_refused_event_name_delivers_no_frame_to_a_connected_subscriber` | PASS | `UnknownEventError` not raised, or the next frame is not the valid event |
| F-026-AC-5 | `::test_refused_token_leaves_no_subscription_behind` (+ `test_ws_bridge.py::test_missing_token_closes_with_1008`, `::test_wrong_token_message_closes_with_1008`, `::test_query_param_token_is_accepted_and_delivers`, `::test_token_from_environment_is_honoured`) | PASS | close code ≠ 1008, `subscriber_count` ≠ 0, or a valid token path stops delivering |
| F-026-AC-6 | `test_ws_bridge.py::test_default_db_path_is_a_file_not_memory` | PASS | default path becomes `:memory:`/not `studio.db`, or `QA_DB_PATH` stops overriding |
| F-027-AC-1 | `test/acceptance/test_f027_project_lifecycle.py::test_create_read_list_update_delete` | PASS | id ≠ `P-[0-9a-f]{32}`, name not trimmed, `user_version ≠ 1` |
| F-027-AC-2 | `::test_create_read_list_update_delete` (+ `::test_validation_refuses_empty_name_and_unknown_fields` for the `KeyError`/`ValueError` clauses) | PASS | a passed field is not changed, an untouched column is clobbered, `created_at` is rewritten, **`updated_at` is not bumped**, or the deleted record survives |
| F-027-AC-3 | `::test_validation_refuses_empty_name_and_unknown_fields` | PASS | empty/absent name, unknown column, `KeyError` on an absent id stops raising |
| F-027-AC-4 | `::test_delete_cascades_runs_and_task_steps` | PASS | a run or task_step row survives the project delete |
| F-027-AC-5 | `::test_project_survives_reopening_the_file_database` | PASS | data lost on reopen, or `migrate()` ≠ 1 / not a no-op on rerun |
| F-027-AC-6 | `::test_v0_database_upgrades_to_v1_and_exposes_task_steps` | PASS | v0 → v1 stops producing the 7 columns, the `state` CHECK stops refusing, the FK stops refusing an orphan, **the PK accepts a duplicate `(run_id, step_index)`**, or the rerun is not a no-op |
| F-028-AC-1 | `test/test_orchestrator_resume.py::test_resume_skips_done_steps_and_completes_the_rest` | PASS | the fourth step ends in any state other than untouched, the three settled steps are not two DONE + one FAILED, **or `execution_runs.status` is not FAILED for the crashed run** |
| F-028-AC-2 | `::test_resume_skips_done_steps_and_completes_the_rest` | PASS | resume re-executes a DONE step, `attempt ≠ [1,1,2,1]`, duplicate `(run_id, step_index)` rows |
| F-028-AC-3 | `::test_step_keys_are_run_scoped_and_reused_after_resume` | PASS | a step key not `f"{run_id}:{index:02d}"` or not reused after resume |
| F-028-AC-4 | `::test_events_are_published_on_every_state_change` | PASS | `session.started` not first, wrong `agent.status`/`test.progress` counts, `session.completed` not last or without `run_id` |
| F-028-AC-5 | `::test_cancel_marks_remaining_steps_and_publishes_session_error` | PASS | remaining steps/run not CANCELLED, no `session.error reason="cancelled"`, a later resume revives them |
| F-028-AC-6 | `::test_resume_without_a_known_plan_is_a_lookup_error` (+ `::test_run_without_project_id_refuses_a_new_run`) | PASS | `resume("R-UNKNOWN")` stops raising `KeyError`, or a new run without `project_id` stops raising `ValueError` |
| F-029-AC-1 | `crates/qa-core-py/tests/contract_shape.rs::constants_equal_schema_tools_exactly` (+ `::required_param_sets_are_pinned`; `tests/test_ipc_contract.py::test_ipc_schema_asserts_six_tools_and_required_params`) | PASS | tool set ≠ schema set, or `snapshot.required ≠ {url}` |
| F-029-AC-2 | `crates/qa-runner-mcp/tests/tools_list.rs::tools_list_returns_runner_tools_in_schema_order` (+ `tools_contract.rs::tools_list_names_and_descriptions_match_schema`) | PASS | tool order/count drifts, `snapshot` not last, description loses "accessibility" |
| F-029-AC-3 | `tools_list.rs::snapshot_fixture_backend_returns_a_capped_content_dict` | PASS | 200 nodes not capped at 150, `meta` not echoing args, `truncated`/`total_nodes` wrong, or a repeat call differs |
| F-029-AC-4 | `tools_list.rs::snapshot_without_a_backend_is_a_typed_tool_error` (+ `::snapshot_without_url_is_invalid_params`) | PASS | missing `url` ≠ `-32602`, no backend ≠ `is_error`, or the server stops answering |
| F-029-AC-5 | `tools_list.rs::snapshot_fixture_outside_its_root_is_refused` (+ `::snapshot_fixture_through_a_symlink_out_of_the_root_is_refused`, new in this rework) | PASS | a fixture outside `QA_SNAPSHOT_ROOT` returns content, **a path that only resolves outside through a link returns content**, the error text loses "outside", or the server dies |
| F-029-AC-6 | `tests/test/test_mcp_runner_client_snapshot.py::test_snapshot_sends_only_the_declared_arguments_and_returns_the_tree` (+ `::test_include_iframes_defaults_to_false`, `::test_a_blank_or_non_string_url_is_refused_before_spawning`, `::test_tool_is_error_becomes_an_mcp_error_naming_the_snapshot_tool`, `::test_jsonrpc_error_code_survives_the_translation`, `::test_raw_html_content_never_crosses_the_seam`) | PASS | arguments ≠ `{url, include_iframes}`, tree not a dict, an invalid url spawns the child, `is_error` not an `McpToolError`, or raw HTML crosses the seam |

## 3. Defect M-009-F027-01 — closure confirmed, now with a standing guard

- **Code:** `migrations.py:96-119` — each ladder step runs `BEGIN IMMEDIATE` (`:110`) … `step(conn)` (`:112`) … `PRAGMA user_version` (`:114`) inside one transaction, `rollback()` on any raise (`:115-117`), `commit()` only on success (`:118`), with an idle-connection precondition (`:96-97`). `_v1_task_steps` (`:62-75`) rebuilds a wrong-shaped `task_steps` reachable only at `user_version 0` and raises if the post-DDL column set still differs.
- **Tests:** the two former `xfail(strict=False)` markers are now **plain tests** (the decorators were removed in this rework, answering the audit's risk note). `pytest tests/test/acceptance/test_f027_migration_rollback.py` → **3 passed**, and the full battery reports **42 passed with 0 xpassed / 0 xfailed**. A regression now turns those two red instead of returning to XFAIL with a green suite.

## 4. Hardening cases and skip inventory

The five cases named in `dev/05-dev-w1-runtime-platform.md` are the five in `tests/test/api/test_f026_hardening.py`, all PASSED: `test_a_foreign_origin_is_refused_before_subscribe`, `test_no_token_configured_refuses_the_handshake`, `test_no_secret_reaches_the_access_log`, `test_a_non_ascii_token_closes_with_1008`, `test_a_stalled_subscriber_is_dropped` (bus + real-ASGI variants).

**No test is skipped anywhere.** pytest summaries carry no `skipped` term (42 passed); the gate reports `skip: 0` for all eight Python commands; all three cargo runs report `0 ignored`. The contract-name test runs: `apps/desktop-ui/src/types/sop.ts` exists (4943 bytes), so the `pytest.skip` fallback in `test_event_names_match_the_desktop_contract` (`test_ws_bridge.py:88-89`) does not fire and the test PASSED.

## 5. Residual gaps (no failing run; each with an owner)

| Gap | Evidence of the limit | Owner / next action |
|---|---|---|
| Symlink form of AC-5 needs a privileged host | This host cannot create a file symlink (`ERROR_PRIVILEGE_NOT_HELD`, os error 1314). The new case therefore prefers a real symlink and, when the OS refuses, builds a directory junction — the same NTFS reparse-point escape, driven through the same `canonicalize`-then-prefix check — and asserts the refusal (6 passed, §1). The literal `symlink_file` syscall still needs Developer Mode or a Linux CI runner. | qa-engineer — keep the privileged run on CI; the test already fails loudly if the junction path also breaks |
| NFR-1 loopback-only bind has no runtime oracle | The only oracle is a constant assertion inside an in-process test: `test_ws_bridge.py:55` `assert BIND_HOST == "127.0.0.1"`. Nothing starts a socket, so "binds loopback only on 8765" is proven statically, never observed. | qa-engineer / verify seat — a boot-level probe (start, connect on a non-loopback address, shutdown) |
| TM-7 redaction wiring unproven under a real uvicorn boot | `test_no_secret_reaches_the_access_log` synthesizes the record (`test_f026_hardening.py:85-88`) instead of letting uvicorn emit it; the file's docstring says "No uvicorn here". | backend-developer — one boot-level test through a real uvicorn server |
| Test name says "six" for a seven-tool contract | `tests/test_ipc_contract.py:30` `test_ipc_schema_asserts_six_tools_and_required_params` asserts `len(tools) == 7` and the 7-name set; the assertion is right, the name misleads (carried R-5) | qa-engineer (test file is QA-owned) |
| Brief traces weaker/stale for F-026 AC-1 and F-029 AC-6 | the F-026 brief traces AC-1 to `test_healthz_is_200_json` (which asserts `app.state.schema_version`, not `body["service"]`; the map's `oracle_gaps` test does both); the F-029 brief still marks AC-6 `[derived: chưa có test riêng]` although six client tests carry it | business-analyst |

## 6. Journal line (for `docs/JOURNAL.md`; this seat's write boundary stops at `qa/**`)

```
2026-12-09 · M-009 (QA wave 2, post-audit rework) · Battery on d7b8c43: 8 pytest files 42 passed (0 skipped, 0 xpassed after converting F-027's two markers to plain tests), cargo tools_contract 9 / tools_list 6 / contract_shape 2, cargo check --workspace green, white_box gate 11/11. Four audit ORACLE_GAPs closed in the tests: updated_at bump, PK duplicate rejection, stored execution_runs.status, symlink/junction escape. 24/24 AC resolved, map carries no due_stage.
```

## 7. Verdict

**Pass.** Every executed run is green on the reviewed tree: 42 passed / 0 failed / 0 skipped in pytest, 17 cargo tests (9 + 6 + 2) plus `cargo check --workspace --all-targets`, the 11-command white-box gate (`white_box: true`, `failed: []`) and `ai-kit verify --as-gate` (`would_pass: true`, `blocking_findings: []`). All 24 acceptance criteria are PASS in §2 and no criterion is left to a later stage. The remaining items in §5 are environment-limited oracles and documentation drift with named owners.

## 8. Audit rework — finding → edit → check

| Audit finding | Edit made | Check that now proves it |
|---|---|---|
| **M1** F-027-AC-2 "bump `updated_at`" had no comparison | `test_f027_project_lifecycle.py::test_create_read_list_update_delete`: after the create assertions, the row is pinned to `2020-01-01T00:00:00Z` (BR-3 stamps are second-granular, so a same-second update would be invisible), then `before_update = repository.get_project(...)`; after `update_project` the test asserts `updated["created_at"] == before_update["created_at"]`, `ISO_UTC.match(updated["updated_at"])` and **`updated["updated_at"] != before_update["updated_at"]`** | `pytest …/test_f027_project_lifecycle.py` → 5 passed; an update that skips the `updated_at = ?` write in `_update_project_tx` (`repository.py:695`) leaves the 2020 value and fails the third assertion |
| **M2** F-027-AC-6 PK duplicate rejection unproven (its IntegrityError came from the `state` CHECK) | `::test_v0_database_upgrades_to_v1_and_exposes_task_steps`: after the CHECK and FK cases, a third insert `('R-V0', 0, 'duplicate', 'DONE')` is expected to raise `sqlite3.IntegrityError`; `state='DONE'` is legal, so only the PK `(run_id, step_index)` can reject it | same 5-passed run; dropping the PK from the v1 DDL lets the insert through and fails `pytest.raises` |
| **M3** F-028-AC-1 asserted only `RunReport.status`, which `orchestrator.py:192` builds independently of the `update_execution_run` write at `:182` | `test_orchestrator_resume.py::test_resume_skips_done_steps_and_completes_the_rest`: after the crash, `repository.get_execution_run("R-RESUME")["status"] == FAILED`; after `resume`, the same row is `DONE` | `pytest …/test_orchestrator_resume.py` → 6 passed; removing the `update_execution_run(status=FAILED)` call leaves the row RUNNING and fails |
| **M4** F-029-AC-5 "kể cả qua symlink" untested | `tools_list.rs::snapshot_fixture_through_a_symlink_out_of_the_root_is_refused`: a link **inside** `QA_SNAPSHOT_ROOT` resolving to a file outside it. A real file symlink is preferred; on this host the OS answers 1314, so the test builds a directory junction (unprivileged, same reparse-point escape) and drives the identical `canonicalize` + prefix check; the refusal must be `is_error` naming "outside" and the server must stay alive | `cargo test … --test tools_list` → **6 passed** (was 5); removing the canonical prefix check in `main.rs` would return the content and fail the `is_error` assertion |
| **M5 (low)** §0 cited `git status --porcelain`, which lists mtime-only noise | §0 now cites `git diff --numstat -- services crates apps` and names the four changed test files | the command output in §0; no `app/` or `src/` path appears |
| Audit risk: both F-027 markers were `xfail(strict=False)`, so a regression would return to XFAIL and the gate would stay green | both decorators removed; the module docstring records the closure instead of the defect | battery prints `42 passed` with 0 xpassed/xfailed; `migration_rollback` shows `...` in the progress line, not `XX` |
