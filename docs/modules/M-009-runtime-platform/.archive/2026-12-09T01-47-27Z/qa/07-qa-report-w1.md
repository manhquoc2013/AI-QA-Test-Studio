# QA Wave 1 — M-009 Runtime Platform (F-026..F-029)

Revision under test: `HEAD 7d69abd83` (implementation already shipped; this wave is test-first verification, no production edit).
Oracle source: `ba/00-lean-spec.md` + the four `_features/*/feature-brief.md` (24 AC, 6 per feature).
Owner: qa-engineer. Writes in this wave: `services/agent-orchestrator/tests/**` (3 new files), `docs/intel/_gates.json` (M-009 scope). No `app/**`, `crates/*/src/**`, `_state.md`, `_evidence.json` or feature brief was written by this seat.

## 1. Commands executed (verbatim) and outcomes

Pytest working directory: `services/agent-orchestrator`. Cargo working directory: workspace root.

| # | Command | Result | Receipt |
|---|---|---|---|
| 1 | `pytest tests/api/test_ws_bridge.py -q` | exit 0 — `10 passed` | `run_call_00_3eT1nlBl5z8JYRv7jqGS4305` |
| 2 | `pytest tests/acceptance/test_f027_project_lifecycle.py -q` | exit 0 — `5 passed` | `run_call_01_hjrvoMVvWhyAYCAWcoZp5152` |
| 3 | `pytest tests/test_orchestrator_resume.py -q` | exit 0 — `6 passed` | `run_call_00_ET_rMXacbGghUS0MaUzg2H64199` |
| 4 | `pytest tests/test_ipc_contract.py -q` | exit 0 — `1 passed` | `run_call_01_ET_bL6wVwbdogJtCuZR2PFV4922` |
| 5 | `cargo test -p qa-runner-mcp --test tools_contract` | exit 0 — `9 passed; 0 failed` (finished in 30.39s) | bash run, exit 0 |
| 6 | `cargo test -p qa-runner-mcp --test tools_list` | exit 0 — `5 passed; 0 failed` | bash run, exit 0 |
| 7 | `cargo test -p qa-core-py --test contract_shape` | exit 0 — `2 passed; 0 failed` | bash run, exit 0 |

New oracles added by this wave (same working directory as above):

| # | Command | Result |
|---|---|---|
| 8 | `pytest tests/test_mcp_runner_client_snapshot.py -q` | exit 0 — `9 passed` |
| 9 | `pytest tests/api/test_f026_oracle_gaps.py -q` | exit 0 — `3 passed` |
| 10 | `pytest tests/acceptance/test_f027_migration_rollback.py -q` | exit 0 — `1 passed, 2 xfailed` |

Combined M-009 Python suite (exact files, one invocation):
`pytest tests/api/test_ws_bridge.py tests/api/test_f026_oracle_gaps.py tests/acceptance/test_f027_project_lifecycle.py tests/acceptance/test_f027_migration_rollback.py tests/test_orchestrator_resume.py tests/test_ipc_contract.py tests/test_mcp_runner_client_snapshot.py -q`
→ exit 0 — `35 passed, 2 xfailed in 1.48s` (receipt `run_call_00_rSOhDKTya5mDecDO9cnh9156`).

Totals on this revision: 38 executed oracle cases green (22 pytest pre-existing + 16 cargo pre-existing), plus 13 new pytest cases (12 passed, 1 passed + 2 xfail defect markers → 12 passing assertions + 2 documented known failures). The 2 xfails are the product defect in §5, not oracle gaps.

## 2. AC → test → result map (all 24 AC)

`PASS` = executed on this revision and green. Every AC below has an executed test; none is unobserved.
Machine-readable map: `qa/acceptance-map.json` — 24 entries (`F-026-AC-1` … `F-029-AC-6`), one per AC, each `file`/`test_name` pointing at a test executed green in §1. Where an AC has several tests, the map names the one whose Then-line is the most complete; the full test list per AC stays in the tables below.

### F-026 WS/HTTP bridge — `tests/api/test_ws_bridge.py`, `tests/api/test_f026_oracle_gaps.py`

| AC | Then-line (abridged) | Test function | Result |
|---|---|---|---|
| AC-1 | 200 + JSON `status=ok`, `service="agent-orchestrator"`, `schema_version=SCHEMA_VERSION` | `test_ws_bridge.py::test_healthz_is_200_json`; **new** `test_f026_oracle_gaps.py::test_healthz_body_names_the_service_and_pins_the_schema_version` | PASS |
| AC-2 | one envelope `{"event", "payload"}`, `publish` returns ≥1 | `test_ws_bridge.py::test_websocket_receives_a_published_event` | PASS |
| AC-3 | 7 names round-trip and equal `WS_EVENT_NAMES` | `::test_all_seven_event_names_round_trip`, `::test_event_names_match_the_desktop_contract` | PASS |
| AC-4 | unknown name raises and **no subscriber receives a frame** | `::test_unknown_event_name_is_refused`; **new** `test_f026_oracle_gaps.py::test_refused_event_name_delivers_no_frame_to_a_connected_subscriber` | PASS |
| AC-5 | missing/wrong/late token → close 1008, `subscriber_count` stays 0; valid token delivers | `::test_missing_token_closes_with_1008`, `::test_wrong_token_message_closes_with_1008`, `::test_query_param_token_is_accepted_and_delivers`, `::test_token_from_environment_is_honoured`; **new** `test_f026_oracle_gaps.py::test_refused_token_leaves_no_subscription_behind` | PASS |
| AC-6 | `default_db_path()` is a file, never `:memory:`, `QA_DB_PATH` overrides | `::test_default_db_path_is_a_file_not_memory` | PASS |

### F-027 Project lifecycle + migration — `tests/acceptance/test_f027_project_lifecycle.py`, `tests/acceptance/test_f027_migration_rollback.py`

| AC | Then-line (abridged) | Test function | Result |
|---|---|---|---|
| AC-1 | `P-[0-9a-f]{32}` id, trimmed name, ISO-8601 UTC, `foreign_keys=1` | `::test_create_read_list_update_delete` | PASS |
| AC-2 | get/list/update whitelist + `updated_at` bump/delete | `::test_create_read_list_update_delete` | PASS |
| AC-3 | invalid params → `ValueError`; missing project → `KeyError` | `::test_validation_refuses_empty_name_and_unknown_fields` | PASS |
| AC-4 | delete cascades runs + steps, `task_steps` empty | `::test_delete_cascades_runs_and_task_steps` | PASS |
| AC-5 | survives reopen; `migrate()` returns 1 and is a no-op | `::test_project_survives_reopening_the_file_database` | PASS |
| AC-6 | v0→v1, 7 columns, PK/FK/CHECK enforced; rerun no-op | `::test_v0_database_upgrades_to_v1_and_exposes_task_steps` | PASS |

### F-028 Orchestrator DAG — `tests/test_orchestrator_resume.py`

| AC | Then-line (abridged) | Test function | Result |
|---|---|---|---|
| AC-1 | crash at step 2 → FAILED, `[DONE, DONE, FAILED, PENDING]`, run FAILED | `::test_resume_skips_done_steps_and_completes_the_rest` | PASS |
| AC-2 | resume skips done, `attempt=[1,1,2,1]`, one row per `(run_id, step_index)` | `::test_resume_skips_done_steps_and_completes_the_rest` | PASS |
| AC-3 | `<run_id>:<2-digit index>` keys, replayed step reuses its key | `::test_step_keys_are_run_scoped_and_reused_after_resume` | PASS |
| AC-4 | `session.started` first, 4× `agent.status`, 4× `test.progress`, `session.completed` last with `run_id` | `::test_events_are_published_on_every_state_change` | PASS |
| AC-5 | cancel → all open steps CANCELLED, run CANCELLED, `session.error reason="cancelled"`, resume does not revive | `::test_cancel_marks_remaining_steps_and_publishes_session_error` | PASS |
| AC-6 | `resume("R-UNKNOWN")` → `KeyError`; new run without `project_id` → `ValueError` | `::test_resume_without_a_known_plan_is_a_lookup_error`, `::test_run_without_project_id_refuses_a_new_run` | PASS |

### F-029 `snapshot` tool — `crates/qa-core-py/tests/contract_shape.rs`, `crates/qa-runner-mcp/tests/{tools_list,tools_contract}.rs`, `tests/test_ipc_contract.py`, `tests/test_mcp_runner_client_snapshot.py`

| AC | Then-line (abridged) | Test function | Result |
|---|---|---|---|
| AC-1 | schema has 7 tools, `ALL_TOOL_NAMES` equals it, required pinned, `snapshot` requires only `{url}` | `contract_shape.rs::constants_equal_schema_tools_exactly`, `::required_param_sets_are_pinned`; `test_ipc_contract.py::test_ipc_schema_asserts_six_tools_and_required_params` | PASS |
| AC-2 | `tools/list` = 3 tools in schema order, `snapshot` last, `required=["url"]`, description mentions accessibility | `tools_list.rs::tools_list_returns_runner_tools_in_schema_order`; `tools_contract.rs::tools_list_names_and_descriptions_match_schema` | PASS |
| AC-3 | 200-node fixture → 150 nodes, `meta` reflects args + truncation, repeatable | `tools_list.rs::snapshot_fixture_backend_returns_a_capped_content_dict` | PASS |
| AC-4 | missing `url` → `-32602`; no backend → `is_error` with "not configured"; server stays alive | `tools_list.rs::snapshot_without_url_is_invalid_params`, `::snapshot_without_a_backend_is_a_typed_tool_error` | PASS |
| AC-5 | fixture outside `QA_SNAPSHOT_ROOT` refused, content never returned | `tools_list.rs::snapshot_fixture_outside_its_root_is_refused` (symlink sub-clause unresolved, §4) | PASS (with named residual) |
| AC-6 | blank url → `ValueError` before send; valid url sends exactly `{url, include_iframes}`; returns `{nodes, meta}` dict; `is_error` → `McpToolError`; no raw HTML | **new** `test_mcp_runner_client_snapshot.py::test_snapshot_sends_only_the_declared_arguments_and_returns_the_tree`, `::test_include_iframes_defaults_to_false`, `::test_a_blank_or_non_string_url_is_refused_before_spawning` (4 params), `::test_tool_is_error_becomes_an_mcp_error_naming_the_snapshot_tool`, `::test_jsonrpc_error_code_survives_the_translation`, `::test_raw_html_content_never_crosses_the_seam` | PASS |

## 3. Gaps closed by this wave

1. **F-029 AC-6 had no oracle at all** (lean spec marks it `[derived: chưa có test riêng cho client]`). Added `services/agent-orchestrator/tests/test_mcp_runner_client_snapshot.py` (9 cases): exact `tools/call` payload, `include_iframes` default, pre-spawn `ValueError` for blank/non-string urls, `is_error`→`McpToolError(tool="snapshot")`, JSON-RPC code preservation (`-32602`), and raw-HTML-never-crosses-the-seam (ADR-003). The scripted stand-in process keeps the client's real framing/validation path under test without a built binary.
2. **F-026 AC-1** only checked `app.state.schema_version`, never the response body. Added `test_healthz_body_names_the_service_and_pins_the_schema_version`.
3. **F-026 AC-4** proved the raise but not "no subscriber receives a frame" (its bus had no live subscriber). Added `test_refused_event_name_delivers_no_frame_to_a_connected_subscriber`: the next frame after the refused publish is the valid event, so nothing was queued for the bad name.
4. **F-026 AC-5** did not assert `subscriber_count` stays 0 after a 1008 close. Added `test_refused_token_leaves_no_subscription_behind`.
5. **F-027 / NFR-4 failing-step behaviour** was unobserved. Added `tests/acceptance/test_f027_migration_rollback.py`: the version bump provably does not commit (green), and the atomicity + retry-convergence promises are pinned as xfail defect markers (§5).

Migration-ladder idempotency and the WS 1008 close-on-bad-token were already covered (`test_v0_database_upgrades_to_v1_and_exposes_task_steps`, `test_missing_token_closes_with_1008`, `test_wrong_token_message_closes_with_1008`); no duplicate test was added.

## 4. Gaps remaining (named, with owner)

| Gap | Why it remains | Owner |
|---|---|---|
| F-029 AC-5 symlink sub-clause not executed | Creating a file symlink on this Windows host needs Developer Mode/privilege; `qa-runner-mcp/src/main.rs` canonicalizes both the root and the candidate before comparing, so a link that resolves outside is refused — proven by code, not by a run. Low risk; raw-content escape is covered by the directory-escape case. | qa-engineer (next wave, on a host with symlink privilege) |
| NFR-1 loopback-only has no test | `run()` binds `127.0.0.1` (`app/api/server.py:33-38,169-175`) but no oracle starts uvicorn; starting a server is outside this wave's exact-file scope. | qa-engineer / verify seat |
| NFR-3 WAL/`synchronous`/`busy_timeout` pragmas | FK=ON is asserted by F-027 AC-1; the other three pragmas were not exercised in the M-009 files (`test/test_storage.py`, outside this map, covers storage boot). | qa-engineer (map to `test/test_storage.py` if M-009 must own it) |
| `test_ipc_contract.py` is also in the shared `white_box` list | It is the M-005/M-009 shared contract file; declared again under the M-009 scope, harmless duplicate execution. | — |

No AC is left without an executed test.

## 5. Product defect found (reported, not fixed)

**M-009-F027-01 — migration steps are not atomic; a crash can strand the DB at v1 with a broken `task_steps`.**

- Contract text: `app/storage/migrations.py:4-6` and `:56-77` ("the DDL and the version bump commit together … never … a half-created one"); NFR-4 in `ba/00-lean-spec.md:51` repeats it.
- Observed: CPython's sqlite3 legacy transaction control opens a transaction only for DML, so `CREATE TABLE` autocommits before `PRAGMA user_version`. A step that raises leaves its DDL committed at the old version; the retry then runs `CREATE TABLE IF NOT EXISTS`, silently accepts the partial table and bumps to v1. The database is then permanently at v1 with a `task_steps` that has only `run_id` — no error, no automatic recovery.
- Impact: low likelihood (a crash must land between the DDL and the PRAGMA) but unrecoverable state without manual SQL. Future ladder steps using non-idempotent DDL (`ALTER TABLE`) would hit it far more easily.
- Reproduce: `pytest services/agent-orchestrator/tests/acceptance/test_f027_migration_rollback.py -q` from `services/agent-orchestrator` → `1 passed, 2 xfailed`; the two xfails are `test_a_step_that_raises_rolls_back_its_ddl_too` and `test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema`.
- Fix direction (developer): wrap each step in an explicit `BEGIN IMMEDIATE`/`SAVEPOINT` (and `ROLLBACK TO`) before the DDL, and/or verify the resulting schema before the bump. Both xfails turn green when the guarantee holds. Route: developer (implementation) with the analyst confirming NFR-4 wording; not fixed in this wave because production edits are out of scope.

## 6. White-box gate registration

Declared successfully (exit 0) with:

```
ai-kit-gate --declare white_box --module M-009 \
  "pytest services/agent-orchestrator/tests/api/test_ws_bridge.py" \
  "pytest services/agent-orchestrator/tests/api/test_f026_oracle_gaps.py" \
  "pytest services/agent-orchestrator/tests/acceptance/test_f027_project_lifecycle.py" \
  "pytest services/agent-orchestrator/tests/acceptance/test_f027_migration_rollback.py" \
  "pytest services/agent-orchestrator/tests/test_orchestrator_resume.py" \
  "pytest services/agent-orchestrator/tests/test_ipc_contract.py" \
  "pytest services/agent-orchestrator/tests/test_mcp_runner_client_snapshot.py" \
  "cargo test -p qa-runner-mcp --test tools_contract" \
  "cargo test -p qa-runner-mcp --test tools_list" \
  "cargo test -p qa-core-py --test contract_shape"
```

`docs/intel/_gates.json` now carries a `white_box_scopes["M-009"]` entry with exactly those 10 commands (the shared `white_box` list is untouched).

Verification receipt: `ai-kit-gate --scope white_box --module M-009` → exit 0, `white_box: true`, 10 commands, `failed: []`, 5 subjects; pytest summaries 10/3/5/1+2 xfail/6/1/9 pass and cargo targets all `ok: true`, recorded `2026-12-09T01:13:25.191Z`. An unfiltered `--scope white_box` run keeps every scoped command and will include M-009.

## 7. Testing Strategy per feature — for the orchestrator to paste

### F-026 — WS/HTTP bridge

```
## Testing Strategy

- Level: integration over the real ASGI app (`fastapi.testclient.TestClient`), no uvicorn, no mocks of the bus or the socket.
- Cases: `tests/api/test_ws_bridge.py` (healthz body, fan-out, 7-name round-trip and desktop-contract equality, unknown-name refusal, 1008 on missing/wrong/late token with query-param and env-token acceptance, default DB path) plus `tests/api/test_f026_oracle_gaps.py` (healthz `service`/`schema_version`, refused publish delivers no frame to a live subscriber, 1008 leaves `subscriber_count` at 0).
- Oracles: response status + typed JSON body; for fan-out the received frame is compared verbatim; for auth the close code is the oracle and the bus count the second (persisted-state) oracle.
- Edge cases: missing token, wrong token, auth timeout, query-param vs first-frame token, unknown event name with a connected subscriber, `:memory:` override.
- Regression command: `pytest services/agent-orchestrator/tests/api/test_ws_bridge.py services/agent-orchestrator/tests/api/test_f026_oracle_gaps.py` (root) — green: 13 passed.
```

### F-027 — Project lifecycle + migration

```
## Testing Strategy

- Level: acceptance over the real `Repository` single-writer queue and a real SQLite file per test (tmp_path), no in-memory substitute.
- Cases: `tests/acceptance/test_f027_project_lifecycle.py` (CRUD whitelist, trim/ISO-8601, validation and KeyError, FK cascade, reopen durability, v0→v1 with PK/FK/CHECK) plus `tests/acceptance/test_f027_migration_rollback.py` (a failing step keeps the last applied version — green; step atomicity and retry convergence — xfail, defect M-009-F027-01).
- Oracles: returned record objects, the rows left in `projects`/`execution_runs`/`task_steps` (second oracle), and `PRAGMA user_version` read back from the file.
- Edge cases: blank/duplicate ids, empty update, unknown field, orphan step, duplicate `SKIPPED`, newer-than-build DB, failing migration step.
- Regression command: `pytest services/agent-orchestrator/tests/acceptance/test_f027_project_lifecycle.py services/agent-orchestrator/tests/acceptance/test_f027_migration_rollback.py` — green: 6 passed, 2 xfailed (defect markers).
```

### F-028 — Orchestrator DAG

```
## Testing Strategy

- Level: acceptance over `Orchestrator.run/resume/cancel` with a real repository and a recording `EventBus`; a deliberate crash (exception) inside step 2 supplies the FAILED path, no mocking of the DAG engine.
- Cases: `tests/test_orchestrator_resume.py` — checkpoint FAILED + durable `task_steps`, resume skips DONE steps with `attempt=[1,1,2,1]`, run-scoped step keys reused after resume, event order/counts per state change, cancel semantics plus non-revival, and the two lookup/validation errors.
- Oracles: `RunReport` fields, the `task_steps` rows (second, independent oracle), the event frame sequence captured by the recording bus.
- Edge cases: crash mid-plan, resume without plan, new run without project, duplicate step rows, cancel then resume.
- Regression command: `pytest services/agent-orchestrator/tests/test_orchestrator_resume.py` — green: 6 passed.
```

### F-029 — `snapshot` tool

```
## Testing Strategy

- Level: wire contract against the real `qa-runner-mcp` binary (stdio JSON-RPC) on the Rust side, plus the Python client seam over a scripted process.
- Cases: `crates/qa-core-py/tests/contract_shape.rs` (7-tool schema ↔ `ALL_TOOL_NAMES`, required params), `crates/qa-runner-mcp/tests/tools_list.rs` (tools/list order and `snapshot` last, 150-node cap on a 200-node fixture, `-32602` and "not configured", root-boundary refusal), `tools_contract.rs` (names/descriptions, `-32601`, run_tests contract), `tests/test_ipc_contract.py` (schema from Python), `tests/test_mcp_runner_client_snapshot.py` (exact `{url, include_iframes}` payload, pre-spawn `ValueError`, `McpToolError` with tool/code, raw HTML never returned).
- Oracles: parsed JSON-RPC frames and typed error codes; the client file asserts the outbound frame and the returned dict, with `is_error` mapping independently checked.
- Edge cases: missing url, unconfigured backend, fixture outside root, 200-node cap, blank/non-string client url, JSON-RPC error vs tool error, non-object content.
- Regression commands: `cargo test -p qa-core-py --test contract_shape`, `cargo test -p qa-runner-mcp --test tools_list`, `cargo test -p qa-runner-mcp --test tools_contract`, `pytest services/agent-orchestrator/tests/test_ipc_contract.py services/agent-orchestrator/tests/test_mcp_runner_client_snapshot.py` — green: 2 + 5 + 9 + 10 passed.
```

## 8. Journal line (JOURNAL.md is outside this seat's write grant)

`2026-12-09 — M-009 QA wave 1 (qa-engineer): 24/24 AC mapped and executed; added 13 oracle cases (F-029 client seam, F-026 healthz/refusal/1008 count, F-027 failing-step); registered 10 white-box commands under white_box_scopes["M-009"]. New defect M-009-F027-01: migration steps are not atomic (sqlite3 legacy DDL autocommit) and a retry accepts the partial task_steps via IF NOT EXISTS — reproducing test xfailed, routed to developer.`

## 9. Notes / assumptions

- `assumption:` Running the gate from the workspace root executes `pytest services/agent-orchestrator/tests/<file>` successfully because `tests/conftest.py` inserts the service directory on `sys.path`; verified with one root-level run (10 passed) before declaring the 7 pytest commands in that form.
- `note:` The three new test files are additive; no pre-existing oracle file was edited, so the frozen M-008/M-009 oracles remain byte-identical.
- `note:` The 2 xfails are `strict=False` on purpose: they document M-009-F027-01 and must not turn red when the fix lands.
