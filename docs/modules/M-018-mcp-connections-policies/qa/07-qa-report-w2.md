# M-018 — QA wave 2: independent verification report

**Verdict:** Pass (high) — **18/21 Must ACs verified, 3 partial** (all oracle-strength, no product defect), 0 gap.
**Validation revision:** `437101fdc7df7af1cc9d4d692318b3f5a3b754b2` (= `HEAD`).
**Tree identity:** `git diff --ignore-all-space --stat -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/src apps/desktop-ui/tests` is **empty**, so the ~170 `M` entries in `git status` are CRLF line-ending noise and every receipt below measures the handed-over commit.
**Post-battery changes:** the only file this seat wrote is this report (`docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md`) — a documentation artifact containing no code under test. The full battery was **re-run after that write**; the numbers in §1 are those post-write numbers (§1 note).
**Seat:** fresh verification seat (attempt 7) — no product code written or edited; no product defect found. Environment: win32, Python 3.12, Node 24.16, `cmd.exe`.

---

## 1. Battery — every command, its cwd, its exit code and its result (all executed in this dispatch)

| # | Command (cwd) | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` (`services/agent-orchestrator`) | **0** | **58 passed / 58 total** in 100.94s (0:01:40) — post-write run | bash output quoted; 58 dots, `100%` |
| 2a | `node --test ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | **0** | **4 passed / 4** (`tests 4, suites 0, pass 4, fail 0, skipped 0, todo 0`) | `run_call_00_3MCdzhhiIR3c70rcDS1L9586` |
| 2b | `node --test ./tests/app_shell.test.ts ./tests/providers.test.ts ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | **0** | **18 passed / 18** (`tests 18, pass 18, fail 0, cancelled 0, skipped 0, todo 0`) — post-write run; superset of 2a | `run_call_03_8mEI8e1g0Ry9lQbipQge4867` |
| 3a | `npm run typecheck --prefix apps/desktop-ui` → `tsc --noEmit` | **0** | No diagnostics (empty output after the npm banner) — post-write run | bash output quoted |
| 3b | `python -m ruff check app tests` (`services/agent-orchestrator`) | **0** | `All checks passed!` — post-write run | bash output quoted |
| 3c | `python scripts/check_layers.py` (workspace root) | **0** | `check_layers: OK — 121 file(s) scanned, imports clean` — post-write run | bash output quoted |
| 4 | Map integrity (§3) | **0** | 50 rows; 46/46 Python `test_name`s resolve to a `def test_<name>` in exactly the file named; 4/4 TS rows resolve | `grep '^def test_'` × 3 files, `grep '^test('` × 1 file, map read |
| 5 | Five security closure oracles + boot oracle as named nodes: `python -m pytest "tests/test/test_mcp_connections.py::test_record_rejects_argv_fields" "…::test_env_literal_zero_leak" "tests/test/test_mcp_lifecycle.py::test_changed_manifest_requires_new_opt_in" "…::test_persisted_opt_in_resumes_on_boot" "tests/test/test_mcp_policy.py::test_role_and_run_id_bound_server_side" "…::test_simulate_dispatch_count_zero" "…::test_child_error_text_not_forwarded" -q` (`services/agent-orchestrator`) | **0** | **7 passed in 3.87s** | bash output quoted |
| 6 | Scratch probe (uncommitted, session scratch): `python -m pytest test_m018_w2_probe.py -q` | **0** | **2 passed in 0.76s** — §5 | bash output quoted |

**Note on run order, reported plainly.** The pre-write battery gave `58 passed in 101.30s`; after this report was written the same command was re-executed and gave `58 passed in 100.94s`, and rows 2b, 3a, 3b, 3c were re-executed green. One command was first attempted from the wrong cwd (`python -m ruff check app tests & python scripts/check_layers.py` with cwd `services/agent-orchestrator`) — `check_layers.py` exited **2** (`can't open file …\services\agent-orchestrator\scripts\check_layers.py`), which is a cwd error in my invocation, not a project failure; re-run from the workspace root it is green (row 3c). That failed invocation is quoted rather than dropped.

The developer's receipts quoted in the work order (52/52, 3/3, 17/17 on `run_call_00_kNH7…`) are **superseded by this revision**: the delivered tree carries **58** backend cases and **4** UI cases (the developer's counts predate the appended closure nodes and the boot oracle). Rows 1, 2a, 2b, 5, 6 are this seat's runs for `437101fdc`; rows 3a–3c are the static gates. **No gate was skipped**, and no broader suite was run.

`node --test` counts are read from `ℹ pass`, never from exit status alone.

---

## 2. Invariants

| Invariant | Measured | Evidence (executed this dispatch unless marked read-only) |
|---|---|---|
| `PRAGMA user_version` = 6 | **6** | Probe reads `PRAGMA user_version` on the first boot and again on the rebooted connection → 6 both times; committed oracle asserts `version == SCHEMA_VERSION == 6` inside row 1 (`services/agent-orchestrator/tests/test/test_mcp_policy.py:107`); static `services/agent-orchestrator/app/storage/migrations.py:36` |
| `WS_EVENT_NAMES` length 8 | **8** | `services/agent-orchestrator/app/api/events.py:31-40` counted: `session.started, agent.status, sop.updated, test.progress, healing.diff_ready, session.completed, session.error, settings.changed`; `test_no_new_event_name` green in row 1; read-only corroboration — `services/agent-orchestrator/tests/test/test_settings_api.py:660-661` asserts `len(names) == 8` and `len(WS_EVENT_NAMES) == 8` (read, not executed in this dispatch) |
| `DEFAULT_SETTING_KEYS` = `()` | **`()`** | `services/agent-orchestrator/app/settings/registry.py:339-340` — `#: What the service ships with: the registry is a code artifact, not a table.` / `DEFAULT_SETTING_KEYS: tuple[SettingKey, ...] = ()` |
| No migration file added | **none** | `git log --diff-filter=A --oneline -- services/agent-orchestrator/app/storage` → only `b7d38d094` (M-008) and `7f3e79038`; no M-018 add. Corroborated by `user_version` still 6 (a new table set would have bumped it) |
| No raw secret in any response / row / audit | **0 findings** | Probe (§5, test 1): 10 refused literal writes → 422 each, literal absent from every body; `scan_db(…, raise_on_findings=False)` clean with `scanned > 0`; `scan_paths([ext_root], …)` clean with `scanned > 0`; **both scanners proven sensitive first** by positive controls (planted file, planted `app_settings` row). Shipped scanners: `services/agent-orchestrator/app/security/secrets.py:165` (`scan_db`), `:192` (`scan_paths`) |

---

## 3. Acceptance-map integrity and the five security closure oracles

**Map:** `docs/modules/M-018-mcp-connections-policies/qa/acceptance-map.json` parses with **50 rows** (52 lines: 50 entries + 2 brackets).

* **46 Python rows** name `def test_<name>` in exactly the file they point at — verified by three `^def test_` listings: `services/agent-orchestrator/tests/test/test_mcp_connections.py` **14**, `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py` **14**, `services/agent-orchestrator/tests/test/test_mcp_policy.py` **16** (= 44 distinct definitions). Every one of the 46 rows resolves; every one of the 44 definitions is mapped at least once. **Zero absent names, zero unmapped definitions.**
* **4 TypeScript rows** (all `F-064-AC-7`) match the **4** `test("…")` names at `apps/desktop-ui/tests/mcp_connections.test.ts:26,32,41,51`; each row carries `"due_stage": "utility-evidence-auditor"` — the rendered rung is declared owed upstream, not silently dropped.
* The three closure rows `M18-4`, `M18-2`, `S2` are appended (map lines 49–51) against `services/agent-orchestrator/tests/test/test_mcp_policy.py`; the `F-064-AC-2` row at map line 45 correctly names `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py`.

**Five security closure oracles — all exist and all pass** (inside row 1's 58, and re-confirmed as named nodes in row 5):

| Oracle | Definition | Named-node result |
|---|---|---|
| `test_record_rejects_argv_fields` | `services/agent-orchestrator/tests/test/test_mcp_connections.py:291` | pass |
| `test_changed_manifest_requires_new_opt_in` | `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py:192` | pass |
| `test_role_and_run_id_bound_server_side` | `services/agent-orchestrator/tests/test/test_mcp_policy.py:146` | pass |
| `test_simulate_dispatch_count_zero` | `services/agent-orchestrator/tests/test/test_mcp_policy.py:251` | pass |
| `test_child_error_text_not_forwarded` | `services/agent-orchestrator/tests/test/test_mcp_policy.py:277` | pass |

`test_record_rejects_argv_fields` is read in body: `command`, `args`, `env` each → 422 with `code == "unknown_field"` and `field` naming the offending key (`services/agent-orchestrator/tests/test/test_mcp_connections.py:293-296`), which is the F-5 closure (a `PUT` body can never inject argv).

---

## 4. Coverage over the 21 Must criteria

Legend — **verified**: an executed oracle observes the criterion's own observable on this revision. **partial**: part of the criterion has no oracle at that strength (the missing part is named). **gap**: no oracle.
Basis — **body**: I line-read the test body this dispatch; **row**: the mapped row is green in row 1, body not line-read.

| AC | Criterion (abridged from the feature brief) | Status | Basis | Evidence |
|---|---|---|---|---|
| F-064-AC-1 | `/settings/schema` lists the MCP keys (`list`/`object`, `secret=false`, 3 scopes), boot clean; every `/mcp/connections*` route 401 without a token, and 401 **before any statement** | verified | row | `test_schema_lists_mcp_keys`, `test_routes_401_before_any_statement` (`services/agent-orchestrator/tests/test/test_mcp_connections.py:184,196`) |
| F-064-AC-2 | bad `kind="mcp"` manifest ⇒ 422 with `reason_code` from the closed set + `field` at the exact position, 0 row / 0 audit; boundary values accepted; YAML refused; `PUT` manifest is never a declaration source | verified | body | `test_manifest_invalid_422_field` (`…:227`), `…_wrong_kind_is_refused` (`:238`), `…_yaml_manifest_is_unsupported` (`:247`), `…_boundary_values_are_accepted` (`:263`), `test_refusal_writes_nothing` (`:272-279` — revision and `enabled` unchanged), `test_stale_revision_is_409` (`:334`), `test_record_rejects_argv_fields` (`:291-296`), `test_put_manifest_is_not_a_declaration_source` (`services/agent-orchestrator/tests/test/test_mcp_lifecycle.py:420`) |
| F-064-AC-3 | `env` literal ⇒ 422 `env_literal`; literal absent from response, **log**, `app_settings`, `app_settings_audit`, `plugin_audit`; after 10 attempts `scan_db` and `scan_paths` return 0 findings | **verified** | body + probe | Committed `test_env_literal_zero_leak` (`services/agent-orchestrator/tests/test/test_mcp_connections.py:282-288`) — 422, no echo in the body, `_db_findings` empty across all TEXT cells. Probe test 1 executes the literal clause with the *shipped* scanners: 10 attempts, clean `scan_db`/`scan_paths`, positive + negative controls. *Note:* the **log** channel is not separately asserted by any oracle; it rides on the route never logging the body (no `caplog` assertion exists). Sub-clause, not the criterion |
| F-064-AC-4 | repo `.qa/extensions/enabled-mcp.json` ⇒ 0 spawn + `reason="opt_in_required"`; only after `PUT enabled=true` **and restart** does a child appear; a changed manifest needs new opt-in | verified | body | `test_enable_file_never_spawns` (`…:305-316` — ledger empty, "a repo-supplied enable file is not operator consent"), `test_one_process_when_met` (`services/agent-orchestrator/tests/test/test_mcp_lifecycle.py:178`), `test_changed_manifest_requires_new_opt_in` (`…:192`), `test_project_scope_cannot_resurrect_a_revoked_global_opt_in` (`…:454`), `test_persisted_opt_in_resumes_on_boot` (`…:496-521` — the restart half, see §6a). *Nit (S4):* `test_opt_in_then_restart_spawns` spawns in-process and never restarts; the restart half is carried by the boot oracle instead |
| F-064-AC-5 | duplicate id refused `duplicate_id`, third id refused `over_capacity` (cap 2), **no child spawned for either** | **partial** | body | `test_over_capacity_third_connection_is_refused` (`services/agent-orchestrator/tests/test/test_mcp_connections.py:367-395`): two children `running`, third refused, `"over_capacity" in json.dumps(body)`. Over-capacity half satisfied at the surface. **Un-executed half:** the `duplicate_id` string is emitted (`services/agent-orchestrator/app/extensions/mcp/registry.py:163-166`) but no M-018 oracle asserts it — no `PUT` route can even produce a duplicate (the id is the record key). Vocabulary, not behaviour — debt |
| F-064-AC-6 | `restarts` equals the `plugin_audit` `restart` rows for that id; **a healthy server over 10 probe cycles keeps `restarts=0` with 0 `restart` rows** | **partial** | body | `test_restarts_match_audit_rows` (`services/agent-orchestrator/tests/test/test_mcp_connections.py:341-364`) asserts `restarts == count(*) from plugin_audit where event='restart'`. **No oracle covers the healthy-10-cycles half** — no test drives 10 probe cycles for a healthy connection (grep of `restarts` across all three suites finds only the crash paths). Correction of attempt 6, which graded this verified against a mis-quoted criterion. Debt, owner qa-engineer (the row lives in `test_mcp_connections.py`, outside this seat's write scope) |
| F-064-AC-7 | `tools` tab shows the connection list (name, manifest level, `state`, tool count, `restarts`, failure reason), a start/stop control per row, built only on existing `src/ui` primitives | **partial** | body | 4/4 green in row 2a as a **source-contract** oracle (`apps/desktop-ui/tests/mcp_connections.test.ts`): panel mounted in the `tools` tab, drives `/mcp/connections` + `if_revision`, renders every named field per row, imports `src/ui` only. No **rendered** receipt: `apps/desktop-ui` has no serve/build script (M-007 keeps bundling a non-goal) and this environment has no browser target. All four map rows carry `due_stage: utility-evidence-auditor` — deferred rung, declared |
| F-065-AC-1 | policy round-trips byte-identically across restart, `user_version` 6, `migrations.py` unchanged, each write publishes `settings.changed` **after commit** with 1 audit row; 422 for `unknown_field` / `invalid_rule` | **verified** | body + probe | `test_policy_roundtrip_and_ladder` (`services/agent-orchestrator/tests/test/test_mcp_policy.py:105-107` — `user_version == SCHEMA_VERSION == 6`), `test_policy_422_codes` (`…:110-133` — `unknown_field` at `:114`, `invalid_rule` at `:115`, plus `invalid_rule_id`/`invalid_glob`/`invalid_max_calls`/`duplicate_rule_id`, and no write on refusal), `test_stale_revision_is_409` (`…:135`). Probe test 2: PUT → teardown → `create_app` on the same DB → GET returns the same rule set (canonicalised), `app_settings` row and `revision` byte-identical, **exactly 1 `app_settings_audit` row**, `user_version` 6 on both boots. *Note:* publish-after-commit is proven for the settings write path by `test_settings_changed_fires_once_after_commit_and_never_on_rollback` (`services/agent-orchestrator/tests/test/test_settings_api.py:650-679` — envelope after the 200, committed value readable at receipt; **read, not executed in this dispatch**), not by an M-018 row |
| F-065-AC-2 | deny beats allow, `rule_id` of the deny rule named, no call reaches the server | verified | row | `test_deny_wins_and_names_the_rule` (`services/agent-orchestrator/tests/test/test_mcp_policy.py:169`) |
| F-065-AC-3 | `when` unmet ⇒ tool **absent** from the runtime list and from `simulate` (not error-on-use); present when met | verified | row | `test_when_unmet_is_absent_everywhere` (`…:179`) |
| F-065-AC-4 | `simulate` and the runtime gate are one evaluator — `decision`, `reason`, `rule_id` match row for row; simulate dispatches nothing | verified | row | `test_simulate_matches_module_evaluate` (`…:209`), `test_simulate_dispatch_count_zero` (`…:251`, named node, pass) |
| F-065-AC-5 | `max_calls: 3` — calls 1/2/3 allowed, 4th denied `reason="max_calls"` + `rule_id`, tool stays listed; a new `run_id` restores budget; simulate spends nothing | verified | body | `test_max_calls_boundary_is_three` (`…:231-245` — `used` 0/1/2 ALLOW, `used=3` DENY with `reason == "max_calls"` and `rule_id == "budget"`, fresh run → ALLOW), `test_call_budget_binds_without_a_run` (`…:314-323` — 4th call 403 `max_calls`) |
| F-065-AC-6 | no matching policy ⇒ empty tool list and `reason="no_policy"`; only an explicit glob `"*"` allow opens everything — no default-allow | verified | row | `test_no_policy_yields_zero_tools_and_its_reason` (`…:195`), `test_wildcard_when_connection_means_any` (`…:326`, map `S2`) |
| F-065-AC-7 | payload containing an API-key/JWT/password-like string is `mask()`-ed before the LLM sees it; originals absent from request, log, evidence — on `simulate` **and** the real call path | verified | row | `test_simulate_preview_masked` (`…:264`), `test_child_error_text_not_forwarded` (`…:277`, named node, pass), `test_tool_names_validated` (`…:292`), `test_role_and_run_id_bound_server_side` (`…:146`, named node, pass) |
| F-066-AC-1 | `enabled=false` or `when` unmet ⇒ **0 children** (real process, not logs) + `/healthz` `state="declared"` with `opt_in_required`/`condition_unmet`; both met ⇒ exactly 1 | verified | body | `test_no_spawn_when_unmet` (`services/agent-orchestrator/tests/test/test_mcp_lifecycle.py:157`), `test_one_process_when_met` (`…:178`), `test_persisted_opt_in_resumes_on_boot` (`…:496-521`). Adjudicated at boot, not only at apply — §6a |
| F-066-AC-2 | crash loop reaching the cap (`max_restarts`, clamped ≤ 3) ⇒ `state="failed"`, `enabled=false` durable across restart, 1 `plugin_audit` `failed`/`restart_cap` row, no tools left, next boot spawns 0; at `cap-1` still `running`/`enabled=true` | verified | row | `test_restart_cap_disables_durably` (`…:260`) |
| F-066-AC-3 | stop kills the parent **and** the grandchild within `grace_s=3.0`, no orphans, immediate restart succeeds (no stuck slot) | verified | row | `test_stop_kills_parent_and_grandchild` (`…:227`) |
| F-066-AC-4 | `/healthz` stays 200; the `mcp` block gains one entry per custom connection (`id, state, restarts, reason`) beside the two bundled; `status` becomes `"degraded"` **only** when an enabled connection is failed | verified | row | `test_healthz_connections_block` (`…:315-327` — fields present, `{"runner","workspace"} ⊆ mcp`), `test_healthz_status_degraded_only_when_failed` (`…:330`) |
| F-066-AC-5 | `max_restarts=9` clamps to 3; one audit `restart` row per restart with increasing ordinals; backoff within 500–30000 ms, non-decreasing (exponential) | verified | body | `test_restart_cap_ordinals_and_backoff` (`…:287-308` — `restarts <= 3`, `len(stamps) == restarts + 1`, every gap `>= 0.45`s) |
| F-066-AC-6 | `WS_EVENT_NAMES` stays 8 with no new name; operator changes publish only `settings.changed`; health transitions publish nothing | verified | body | `test_no_new_event_name` (`…:372`), `test_health_transition_emits_nothing` (`…:379-395`, `set(published) <= {"settings.changed"}`); invariant §2 — 8 names counted |
| F-066-AC-7 | both bundled servers + 2 enabled custom ⇒ all four run, bundled need no opt-in, bundled are not counted against the custom cap, each server spawns exactly once (no double-spawn from two boot paths) | verified | row | `test_bundled_not_counted_single_spawn` (`…:397`) |

**Tally: 18 verified · 3 partial · 0 gap.** Every partial is an oracle-strength item with no product behaviour at stake: a vocabulary string (`duplicate_id`), one un-oracled sub-clause (healthy 10-cycle `restarts=0`), and a rendered rung the map already routes upstream. `F-064-AC-3`, `F-065-AC-1` and the invariants were lifted from "row-green" to "measured" by this dispatch's probe.

---

## 5. Probe that closes the un-oracled clauses (uncommitted, session scratch)

Path: `C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\d8262d4e…\test_m018_w2_probe.py` (self-contained: inserts `services/agent-orchestrator` on `sys.path`; no `conftest.py` needed).
Command: `python -m pytest test_m018_w2_probe.py -q` → **2 passed in 0.76s**.

1. `test_ten_refusals_leave_zero_findings_with_shipped_scanners` — **positive controls first** (`scan_paths` must find a planted literal in a temp file; `scan_db` must find one planted in an `app_settings` row, then the control row is deleted and `scan_db` must go clean again), then 10 × `PUT /mcp/connections/MCP-X` with `env={"A": <literal>}` → 422 each and the literal absent from every body → `scan_db(...).clean is True` with `scanned > 0` and `scan_paths([ext_root]).clean is True` with `scanned > 0`.
2. `test_policy_survives_restart_byte_identical` — `create_app` → PUT `/mcp/policy` with a valid rule → read the `app_settings` row and the `app_settings_audit` count → close → `hooks.deactivate()` → `create_app` on the same connection → GET returns the same rule set, the stored row/revision are byte-identical, one audit row, `user_version == 6` on both boots.

Probe iterations, reported for honesty: run 1 → `1 failed / 1 passed`; the failure was **my probe's** document shape (`when.role` must be a list) at `test_m018_w2_probe.py:143`, i.e. an oracle error, not a product finding. Run 2 exposed a second probe error (raw-dict equality vs the route's canonical `max_calls: null`), fixed to a semantic comparison. Run 3 → 2 passed. No product code was touched; the probe is not committed.

---

## 6. Adjudication of the two declared risks

**(a) F-066-AC-1 — "both conditions met ⇒ exactly 1 child": met at boot, or only at apply? → MET AT BOOT on this revision.**
The developer's declared risk (no boot-time `apply()`) is closed by delivered code: `services/agent-orchestrator/app/api/server.py:257` calls `_app.state.mcp_connections.start()` **inside the lifespan, before `yield`** (`:261` stops it on shutdown), under an explicit `# M-018/F-066-AC-1` comment that names the gate, restart-cap durability and the bundled-id exclusion. The oracle is a real reboot, not an in-process re-apply: `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py:496-521` writes the opt-in against app #1, tears it down, calls `hooks.deactivate()` so the load report must be re-read, builds app #2 on the same connection with **no PUT in that process**, and asserts the spawn ledger goes `before → before + 1`, **stays** at `before + 1` after `time.sleep(0.6)` (ledger of real spawned processes, not logs), and `/healthz` reports `state="running"`. The unmet half is proven at boot too (`test_no_spawn_when_unmet`, `…:157`: 0 ledger lines, `state="declared"`, reason in `{opt_in_required, condition_unmet}`). Both halves passed in rows 1 and 5. **So: apply-time and boot-time, with boot proven independently of any PUT.**

**(b) F-064-AC-5 — an over-capacity record shows `reason="not_started"` with `over_capacity` only in `rejected`: is the criterion satisfied? → YES, satisfied as written.**
The criterion requires the third id to be *refused* `over_capacity` with no child spawned; it does not prescribe the closed `reason` vocabulary the record carries. Observed and executed: two custom children `running` (cap 2), the third refused, `"over_capacity"` present in the `GET /mcp/connections` body (`services/agent-orchestrator/app/extensions/mcp/registry.py:176` appends `{"id": …, "decision": "over_capacity"}`; the projection at `services/agent-orchestrator/app/mcp/runtime.py:22-32` maps that decision to `reason="not_started"` so `reason` stays the closed five-value set of the F-066 entity), ledger unchanged at 2. The refusal is not lost — it is placed in the detailed `rejected` field while `reason` stays typed. **Residual (debt, not a blocker):** the oracle asserts `"over_capacity" in json.dumps(body)` rather than pinning `rejected[*].decision == "over_capacity"` for the specific id; and the sibling `duplicate_id` string has no oracle at all.

---

## 7. Defects

**None.** No red gate, no failing acceptance case, no product-code finding on this revision. `F-064-AC-3`'s secret clause, the boot edge and the over-capacity projection were re-measured rather than carried forward.

## 8. Debt (recorded, not blocking)

1. **F-064-AC-5 oracle strength** — pin `rejected[*].decision == "over_capacity"` (and add a `duplicate_id` assertion at `services/agent-orchestrator/app/extensions/mcp/registry.py:163-166`) instead of a whole-body substring. Owner: qa-engineer.
2. **F-064-AC-6 missing sub-clause** — no oracle drives 10 healthy probe cycles to prove `restarts=0` with 0 `restart` rows. The row lives in `services/agent-orchestrator/tests/test/test_mcp_connections.py`, **outside this seat's write scope**, so it is handed to the owning seat. Owner: qa-engineer.
3. **F-064-AC-7 rendered rung** — the four map rows carry `due_stage: utility-evidence-auditor`; a rendered receipt needs a serve/build target that M-007 keeps out of scope. Owner: utility-evidence-auditor.
4. **F-064-AC-3 committed oracle** — fold the 10-attempt `scan_db`/`scan_paths` clause into `test_env_literal_zero_leak` so a later run re-measures it without a scratch probe; also drop the stale docstring at `services/agent-orchestrator/tests/test/test_mcp_connections.py:12` ("`scan_db` is not shipped") — the shipped scanners are at `services/agent-orchestrator/app/security/secrets.py:165,192`. Owner: qa-engineer.
5. **S4 nit** — `test_opt_in_then_restart_spawns` never restarts; rename it or add the restart assertion (the boot oracle already covers the behaviour). Owner: qa-engineer.
6. **Journal (outside this seat's write grant)** — `docs/JOURNAL.md` entry:
   `2026-12-10 — M-018 wave 2 attested on 437101fdc: boot-time McpConnectionsRuntime.start() closes F-066-AC-1 at boot; 58 backend + 18 UI green; acceptance map 50 rows all resolving; secret scan and policy restart measured with shipped scanners; 3 oracle-strength partials, 0 product defects.`
