# QA Wave 1 — M-009 Runtime Platform (F-026..F-029)

Fresh report after the stage rollback (previous signed copy archived at `docs/modules/M-009-runtime-platform/.archive/2026-12-09T01-47-27Z/qa/`).
Revision under test: `HEAD 7d69abd83` + the M-009 developer wave (WO-1 bridge, WO-2 migration fix) on disk.
Oracle source: `ba/00-lean-spec.md` + the four `_features/*/feature-brief.md` (24 AC, 6 per feature).
Owner: qa-engineer. Writes in this wave: `services/agent-orchestrator/tests/**` (3 new oracle files, then the relocation in §3), `docs/intel/_gates.json` (`white_box_scopes["M-009"]` only), `docs/modules/M-009-runtime-platform/qa/**`.

## 1. Commands executed (verbatim) and outcomes

Working directories: pytest → `services/agent-orchestrator`; cargo and the gate → workspace root.

```
pytest tests/test/api/test_ws_bridge.py tests/test/api/test_f026_hardening.py tests/test/api/test_f026_oracle_gaps.py tests/test/acceptance/test_f027_project_lifecycle.py tests/test/acceptance/test_f027_migration_rollback.py tests/test/test_orchestrator_resume.py tests/test_ipc_contract.py tests/test/test_mcp_runner_client_snapshot.py -q
```
→ exit 0, receipt `run_call_00_U1LnBpP7vjLDdIc4nBnY4513`: **`40 passed, 2 xpassed in 1.29s`** — 0 failed, **0 skipped** (the `parents[4]`→`parents[5]` contract test executes; per-file counts: ws_bridge 10, hardening 5, oracle_gaps 3, lifecycle 5, migration 3, ipc 1, resume 6, client 9).

```
cargo test -p qa-runner-mcp --test tools_contract
```
→ exit 0 — `9 passed; 0 failed; 0 ignored; finished in 30.17s`.

```
cargo test -p qa-runner-mcp --test tools_list
```
→ exit 0 — `5 passed; 0 failed; 0 ignored; finished in 0.08s`.

```
cargo test -p qa-core-py --test contract_shape
```
→ exit 0 — `2 passed; 0 failed; 0 ignored; finished in 0.00s`.

```
ai-kit-gate --scope white_box --module M-009
```
→ exit 0, `white_box: true`, **11 commands all executed, `failed: []`**, 5 subjects, `at 2026-12-09T01:51:14.572Z` (`ran: true`, `pass: true`). Per command: ipc 1, cargo contract_shape/tools_list/tools_contract `ok`, ws_bridge 10 pass/0 skip, hardening 5, oracle_gaps 3, lifecycle 5, migration 3, resume 6, client 9 — every one `exit_code: 0`, `skip: 0`.

## 2. AC → test → result map (24 AC, matches `qa/acceptance-map.json`)

`qa/acceptance-map.json` carries exactly these 24 entries (`F-026-AC-1` … `F-029-AC-6`, 6 per feature) on the relocated paths; `ac_id`/`test_name`/`due_stage` are unchanged by the move. Every entry executed green in §1. The two former xfail markers in `test_f027_migration_rollback.py` now **xpass** and are deliberately **not mapped to an AC** — they guard defect M-009-F027-01 (§6), not an acceptance promise.

### F-026 WS/HTTP bridge

| AC | Then-line (abridged) | Test (file → function) | Result |
|---|---|---|---|
| F-026-AC-1 | 200 + JSON `status=ok`, `service="agent-orchestrator"`, `schema_version=SCHEMA_VERSION` | `test/api/test_ws_bridge.py::test_healthz_is_200_json`; `test/api/test_f026_oracle_gaps.py::test_healthz_body_names_the_service_and_pins_the_schema_version` | PASS |
| F-026-AC-2 | one `{"event", "payload"}` envelope, `publish` returns ≥1 | `test_ws_bridge.py::test_websocket_receives_a_published_event` | PASS |
| F-026-AC-3 | 7 names round-trip and equal `WS_EVENT_NAMES` | `test_ws_bridge.py::test_all_seven_event_names_round_trip`, `::test_event_names_match_the_desktop_contract` | PASS |
| F-026-AC-4 | unknown name raises, no subscriber receives a frame | `test_ws_bridge.py::test_unknown_event_name_is_refused`; `test_f026_oracle_gaps.py::test_refused_event_name_delivers_no_frame_to_a_connected_subscriber` | PASS |
| F-026-AC-5 | missing/wrong/late token → 1008, `subscriber_count` 0; valid token delivers | `test_ws_bridge.py::test_missing_token_closes_with_1008`, `::test_wrong_token_message_closes_with_1008`, `::test_query_param_token_is_accepted_and_delivers`, `::test_token_from_environment_is_honoured`; `test_f026_oracle_gaps.py::test_refused_token_leaves_no_subscription_behind` | PASS |
| F-026-AC-6 | `default_db_path()` is a file, never `:memory:`, `QA_DB_PATH` overrides | `test_ws_bridge.py::test_default_db_path_is_a_file_not_memory` | PASS |

`test/api/test_f026_hardening.py` (developer wave, 5 cases: Origin handshake, token frame, access-log redaction) also runs green and guards DR-7; it is not an AC of the lean spec.

### F-027 Project lifecycle + migration

| AC | Then-line (abridged) | Test | Result |
|---|---|---|---|
| F-027-AC-1 | `P-[0-9a-f]{32}`, trimmed name, ISO-8601 UTC, `foreign_keys=1` | `test/acceptance/test_f027_project_lifecycle.py::test_create_read_list_update_delete` | PASS |
| F-027-AC-2 | get/list/update whitelist, `updated_at` bump, delete | `::test_create_read_list_update_delete` | PASS |
| F-027-AC-3 | invalid params → `ValueError`; missing project → `KeyError` | `::test_validation_refuses_empty_name_and_unknown_fields` | PASS |
| F-027-AC-4 | delete cascades runs + steps, `task_steps` empty | `::test_delete_cascades_runs_and_task_steps` | PASS |
| F-027-AC-5 | survives reopen; `migrate()` = 1 and no-op | `::test_project_survives_reopening_the_file_database` | PASS |
| F-027-AC-6 | v0→v1, 7 columns, PK/FK/CHECK, rerun no-op | `::test_v0_database_upgrades_to_v1_and_exposes_task_steps` | PASS |

### F-028 Orchestrator DAG

| AC | Then-line (abridged) | Test | Result |
|---|---|---|---|
| F-028-AC-1 | crash at step 2 → FAILED, `[DONE, DONE, FAILED, PENDING]` | `test/test_orchestrator_resume.py::test_resume_skips_done_steps_and_completes_the_rest` | PASS |
| F-028-AC-2 | resume skips done, `attempt=[1,1,2,1]`, one row per step | `::test_resume_skips_done_steps_and_completes_the_rest` | PASS |
| F-028-AC-3 | `<run_id>:<2-digit index>` keys reused after resume | `::test_step_keys_are_run_scoped_and_reused_after_resume` | PASS |
| F-028-AC-4 | event order/counts, `session.completed` last with `run_id` | `::test_events_are_published_on_every_state_change` | PASS |
| F-028-AC-5 | cancel → CANCELLED steps/run, `session.error reason="cancelled"`, no revival | `::test_cancel_marks_remaining_steps_and_publishes_session_error` | PASS |
| F-028-AC-6 | `resume("R-UNKNOWN")` → `KeyError`; new run without `project_id` → `ValueError` | `::test_resume_without_a_known_plan_is_a_lookup_error`, `::test_run_without_project_id_refuses_a_new_run` | PASS |

### F-029 `snapshot` tool

| AC | Then-line (abridged) | Test | Result |
|---|---|---|---|
| F-029-AC-1 | 7 tools, `ALL_TOOL_NAMES` equal, required pinned, `snapshot` needs only `{url}` | `crates/qa-core-py/tests/contract_shape.rs::constants_equal_schema_tools_exactly`, `::required_param_sets_are_pinned`; `tests/test_ipc_contract.py::test_ipc_schema_asserts_six_tools_and_required_params` | PASS |
| F-029-AC-2 | `tools/list` = 3 tools, schema order, `snapshot` last, `required=["url"]`, description mentions accessibility | `crates/qa-runner-mcp/tests/tools_list.rs::tools_list_returns_runner_tools_in_schema_order`; `tools_contract.rs::tools_list_names_and_descriptions_match_schema` | PASS |
| F-029-AC-3 | 200-node fixture → 150 nodes, `meta` reflects args + truncation, repeatable | `tools_list.rs::snapshot_fixture_backend_returns_a_capped_content_dict` | PASS |
| F-029-AC-4 | missing `url` → `-32602`; no backend → `is_error` "not configured"; server alive | `tools_list.rs::snapshot_without_url_is_invalid_params`, `::snapshot_without_a_backend_is_a_typed_tool_error` | PASS |
| F-029-AC-5 | fixture outside `QA_SNAPSHOT_ROOT` refused; content never returned | `tools_list.rs::snapshot_fixture_outside_its_root_is_refused` (symlink sub-clause unresolved, §4) | PASS |
| F-029-AC-6 | blank url → `ValueError` pre-send; exact `{url, include_iframes}`; `{nodes, meta}` dict; `is_error` → `McpToolError`; no raw HTML | `tests/test/test_mcp_runner_client_snapshot.py::test_snapshot_sends_only_the_declared_arguments_and_returns_the_tree`, `::test_include_iframes_defaults_to_false`, `::test_a_blank_or_non_string_url_is_refused_before_spawning`, `::test_tool_is_error_becomes_an_mcp_error_naming_the_snapshot_tool`, `::test_jsonrpc_error_code_survives_the_translation`, `::test_raw_html_content_never_crosses_the_seam` | PASS |

## 3. Relocation old → new (dev_wave_anchor_floor)

The gate classifies a `source-paths` entry as a test only when it matches `(\.test\.|\.spec\.)[cm]?[jt]sx?$|(^|/)test/`. Files were moved with `apply_patch *** Move to:` (original bytes, no rewrite); sha256 was taken on both sides before/after the move with a disposable in-suite probe (deleted afterwards).

| Old (relative to `services/agent-orchestrator/`) | New | sha256 old | sha256 new | Identical |
|---|---|---|---|---|
| `tests/api/test_ws_bridge.py` | `tests/test/api/test_ws_bridge.py` | `75868c7f062fc5bb34560666155f632b35c120c81b8df24e763eab78fe273217` | `79b30628e61a6208eef7dcc382e79778e4286d88a2fd6551e1b1cebe6d4a6a0f` | **No — one-token path fix** |
| `tests/api/test_f026_hardening.py` | `tests/test/api/test_f026_hardening.py` | `20a08ad799b1f4d3ef682971cc6b7f2181ccdd959d0d474aefc0b956889d2c92` | `20a08ad799b1f4d3ef682971cc6b7f2181ccdd959d0d474aefc0b956889d2c92` → `74ed4caccd5cddb26d65ddd257e97e02f79da6ea0f79180d9d5637028598eae1` | Yes at move; later content fix (below) |
| `tests/api/test_f026_oracle_gaps.py` | `tests/test/api/test_f026_oracle_gaps.py` | `d067de0190c199ec84221a8d0c18bc510a0c2a6f596b2287ec891b2d63a11314` | same | Yes |
| `tests/acceptance/test_f027_project_lifecycle.py` | `tests/test/acceptance/test_f027_project_lifecycle.py` | `a29efe4f9829cf0382f857358a0347d621e66a073cbc19f14615a84f6593f548` | same | Yes |
| `tests/acceptance/test_f027_migration_rollback.py` | `tests/test/acceptance/test_f027_migration_rollback.py` | `1dab5229966024250cbf8d0b1e67b766a1cf7b8582a5cf3747686449324d627a` | same | Yes |
| `tests/test_orchestrator_resume.py` | `tests/test/test_orchestrator_resume.py` | `775d6130a19e678e373e114f3e9af15f40772a151d1cf12dfca95f3e88267c26` | same | Yes |
| `tests/test_mcp_runner_client_snapshot.py` | `tests/test/test_mcp_runner_client_snapshot.py` | `8af3c1375306a9cb98dfd9c7d4ac2332a678c6575bbfdd4630d10bae5632256d` | same | Yes |

`tests/test_ipc_contract.py` stayed at its path: it is named in the shared `white_box` command every module's unfiltered gate runs. F-029 keeps its own anchor through `tests/test/test_mcp_runner_client_snapshot.py`.

**Disclosed exception:** the byte-identical move changed `Path(__file__).resolve().parents[4]` in `test_ws_bridge.py` to resolve `services/` instead of the repo root, so `test_event_names_match_the_desktop_contract` silently skipped (`9 passed, 1 skipped` in a gate run). Fixed with one token, `parents[4]` → `parents[5]`; no assertion, fixture or test body changed. The file is back to `10 passed, 0 skipped` (§1).

**Secret-scan fix (gate-driven, after the move):** `ai-kit verify --as-gate --module M-009` reported `secret_scan · regex-secret-detected` on `test/api/test_f026_hardening.py` for the literal `token="s3cret-token"`. Replaced with a per-run value, `token = f"probe-{uuid.uuid4().hex}"`, used identically in `create_app`, the synthesized access-log line and the assertion; the oracle is unchanged and still asserts the token is absent and `REDACTED` is present. After the edit: `40 passed, 2 xpassed` and `secret_scan` 0 findings (`ai-kit verify --as-gate --module M-009` → `would_pass: true`).

`docs/intel/_gates.json` → `white_box_scopes["M-009"]` now lists 11 commands: `pytest …/tests/test_ipc_contract.py`, the 7 relocated pytest files (including `tests/test/api/test_f026_hardening.py`), and the 3 cargo targets. The shared `white_box` list and all other module scopes are untouched (6 stale commands retired with a written reason, 7 declared).

## 4. Residual gaps (owner named)

| Gap | Why it remains | Owner |
|---|---|---|
| F-029 AC-5 symlink sub-clause | Creating a file symlink on this Windows host needs Developer Mode/privilege; `qa-runner-mcp/src/main.rs` canonicalizes both root and candidate before comparing, so a link resolving outside is refused — proven by code, not by a run. The directory-escape case executes. | qa-engineer, next wave on a host with symlink privilege |
| NFR-1 loopback-only bind | `run()` binds `127.0.0.1` (`app/api/server.py:33-38,169-175`) but no oracle starts uvicorn; starting a server is outside the exact-file test surface. | qa-engineer / verify seat |
| Two `strict=False` xfail markers now xpass | M-009-F027-01 is fixed (§6); the markers should become plain tests. Not changed here because the relocation wave required the moved files to keep their content. | qa-engineer, next content-changing wave |
| NFR-3 WAL/`synchronous`/`busy_timeout` | FK=ON is asserted by F-027 AC-1; the other three pragmas are covered by `tests/test/test_storage.py`, outside the M-009 map. | qa-engineer (map it if M-009 must own it) |

No AC is left without an executed test.

## 5. Testing Strategy per feature — for the orchestrator to paste into the briefs

### F-026 — WS/HTTP bridge

```
## Testing Strategy

- Level: integration over the real ASGI app (`fastapi.testclient.TestClient`), no uvicorn, no mocks of the bus or the socket.
- Cases: `tests/test/api/test_ws_bridge.py` (healthz body, fan-out, 7-name round-trip and desktop-contract equality, unknown-name refusal, 1008 on missing/wrong/late token, query-param and env token, default DB path), `tests/test/api/test_f026_oracle_gaps.py` (healthz `service`/`schema_version`, refused publish delivers no frame to a live subscriber, 1008 leaves `subscriber_count` at 0) and `tests/test/api/test_f026_hardening.py` (Origin handshake, token frame, access-log redaction).
- Oracles: response status + typed JSON body; fan-out compares the received frame verbatim; auth uses the close code plus the bus count as a second oracle.
- Edge cases: missing/wrong/late token, query-param vs first-frame token, unknown event name with a connected subscriber, `:memory:` override, disallowed Origin.
- Regression command (root): `pytest services/agent-orchestrator/tests/test/api/test_ws_bridge.py services/agent-orchestrator/tests/test/api/test_f026_oracle_gaps.py services/agent-orchestrator/tests/test/api/test_f026_hardening.py` — green: 18 passed.
```

### F-027 — Project lifecycle + migration

```
## Testing Strategy

- Level: acceptance over the real `Repository` single-writer queue and a real SQLite file per test (tmp_path), no in-memory substitute.
- Cases: `tests/test/acceptance/test_f027_project_lifecycle.py` (CRUD whitelist, trim/ISO-8601, validation and KeyError, FK cascade, reopen durability, v0→v1 with PK/FK/CHECK) plus `tests/test/acceptance/test_f027_migration_rollback.py` (failing step keeps the last applied version, a raising step rolls its DDL back, a retry rebuilds the real schema — all green after M-009-F027-01).
- Oracles: returned records, the rows left in `projects`/`execution_runs`/`task_steps` (second oracle), and `PRAGMA user_version` read back from the file.
- Edge cases: blank/duplicate ids, empty update, unknown field, orphan step, duplicate `SKIPPED`, newer-than-build DB, failing migration step, pre-atomic partial table.
- Regression command: `pytest services/agent-orchestrator/tests/test/acceptance/test_f027_project_lifecycle.py services/agent-orchestrator/tests/test/acceptance/test_f027_migration_rollback.py` — green: 8 passed.
```

### F-028 — Orchestrator DAG

```
## Testing Strategy

- Level: acceptance over `Orchestrator.run/resume/cancel` with a real repository and a recording `EventBus`; a deliberate exception inside step 2 supplies the FAILED path.
- Cases: `tests/test/test_orchestrator_resume.py` — checkpoint FAILED + durable `task_steps`, resume skips DONE steps with `attempt=[1,1,2,1]`, run-scoped step keys reused after resume, event order/counts per state change, cancel semantics plus non-revival, lookup/validation errors.
- Oracles: `RunReport` fields, the `task_steps` rows (second, independent oracle), the event frame sequence.
- Edge cases: crash mid-plan, resume without plan, new run without project, duplicate step rows, cancel then resume.
- Regression command: `pytest services/agent-orchestrator/tests/test/test_orchestrator_resume.py` — green: 6 passed.
```

### F-029 — `snapshot` tool

```
## Testing Strategy

- Level: wire contract against the real `qa-runner-mcp` binary (stdio JSON-RPC) on the Rust side, plus the Python client seam over a scripted process.
- Cases: `crates/qa-core-py/tests/contract_shape.rs` (7-tool schema ↔ `ALL_TOOL_NAMES`, required params), `crates/qa-runner-mcp/tests/tools_list.rs` (tools/list order, 150-node cap, `-32602`, "not configured", root boundary), `tools_contract.rs` (names/descriptions, `-32601`, run_tests contract), `tests/test_ipc_contract.py` (schema from Python), `tests/test/test_mcp_runner_client_snapshot.py` (exact `{url, include_iframes}` payload, pre-spawn `ValueError`, `McpToolError` with tool/code, no raw HTML).
- Oracles: parsed JSON-RPC frames and typed error codes; the client file asserts the outbound frame and the returned dict, with `is_error` mapping checked independently.
- Edge cases: missing url, unconfigured backend, fixture outside root, 200-node cap, blank/non-string client url, JSON-RPC error vs tool error, non-object content.
- Regression commands: `cargo test -p qa-core-py --test contract_shape`, `cargo test -p qa-runner-mcp --test tools_list`, `cargo test -p qa-runner-mcp --test tools_contract`, `pytest services/agent-orchestrator/tests/test_ipc_contract.py services/agent-orchestrator/tests/test/test_mcp_runner_client_snapshot.py` — green: 2 + 5 + 9 + 10 passed.
```

## 6. Defect M-009-F027-01 — found at wave 1, closed by WO-2

- **Found:** `migrations.py` promised "the DDL and the version bump commit together", but sqlite3 legacy transaction control autocommits DDL. A step that raised left its DDL committed; the retry's `CREATE TABLE IF NOT EXISTS` accepted the partial table and bumped to v1 — permanently wrong `task_steps`, no error. Two xfail oracles pinned it (`test_a_step_that_raises_rolls_back_its_ddl_too`, `test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema`).
- **Closure evidence (current code):** `_v1_task_steps` now compares `PRAGMA table_info` against `_TASK_STEPS_V1_COLUMNS`, drops a wrong-shaped table left by a pre-atomic v0, creates v1, and raises if the columns still do not match (`app/storage/migrations.py:62-75`); `migrate()` runs each step in one explicit transaction (docstring DR-4, `migrations.py:88-94`). Both former xfail tests now **xpass**, and the third test in the file passes: `pytest tests/test/acceptance/test_f027_migration_rollback.py -q` → `3 passed` (`1 passed, 2 xpassed` when run with the other files).
- **Residual:** flip the two markers to plain tests in the next content-changing wave so a regression turns the suite red instead of silently marking xfail (§4).

## 7. Notes

- `assumption:` the gate runs from the workspace root as `pytest services/agent-orchestrator/tests/test/<file>`; `tests/conftest.py` remains at the `tests/` root and inserts the service dir on `sys.path` for every subdirectory — verified by the 11-command gate run.
- `note:` Static gates on this revision: `ai-kit verify --as-gate --module M-009` → `would_pass: true`, 0 blocking findings (`secret_scan` 0 after the §3 fix, `no_tautological_acceptance` 0, `report_counts_match_map` 0, `acceptance_oracle` 0); only the advisory `tests_call_production` rule fires on the 7 Python oracle files (they import the app under test by design).
- `note:` No pre-existing oracle body changed except the disclosed one-token path fix; the frozen M-005/M-008 files are byte-identical.
- Journal line (JOURNAL.md is outside this seat's write grant): `2026-12-09 — M-009 QA wave 1 re-signed after rollback (qa-engineer): 24/24 AC mapped, 40 passed + 2 xpassed on the relocated tests/test/** tree, white-box scope 11 commands green; 7 oracles relocated for dev_wave_anchor_floor (6 byte-identical, test_ws_bridge one-token parents[5] fix restoring the desktop-contract test); M-009-F027-01 closed by WO-2, markers to be flipped next wave.`
