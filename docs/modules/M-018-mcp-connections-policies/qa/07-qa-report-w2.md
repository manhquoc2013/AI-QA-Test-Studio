# M-018 QA Wave 2 — independent verification report

- **Revision verified:** `f1c7a8512a659bf87a2aba1dd6a7a73a3e6e4551` ("chore(M-018): declare module white-box scope for the MCP connections/policy/lifecycle suites")
- **Seat:** verification (did not author the code under review)
- **Verdict:** **Changes-requested** — every gate green, but one Must behaviour is missing: no code path applies a persisted opt-in at service boot.
- **Date:** 2026-12-10

## 0. Provenance of the measured tree

`git status --porcelain -- services apps` lists ~170 modified files, which would invalidate a revision claim. They are line-ending only:

```
$ git diff --ignore-all-space --stat -- services apps
(no output)
```

Empty output = no content difference against `HEAD`; the working copy differs only by the pending LF→CRLF normalization (`warning: LF will be replaced by CRLF`). **Every receipt below therefore measures revision `f1c7a851` content.** This report's own edit to `apps/desktop-ui/tests/mcp_connections.test.ts` is the only intended content change and is recorded in §8.

## 1. Battery — every command, executed, with result

| # | Command (cwd) | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` (cwd `services/agent-orchestrator`; invoked through `test_runner` as `pytest`, the same direct runner `python -m pytest` selects) | 0 | **52 passed, 52 total** in 82.24s | `run_call_00_bb3BHHAAdkZtRcer7h5S5683` |
| 2a | `node --test ./tests/mcp_connections.test.ts` (cwd `apps/desktop-ui`) | 0 | **3 pass, 3 tests** (pre-edit baseline) | shell, `EXIT_CODE=0` |
| 2b | `node --test ./tests/app_shell.test.ts ./tests/providers.test.ts ./tests/mcp_connections.test.ts` (cwd `apps/desktop-ui`) | 0 | **17 pass, 17 tests**, 0 fail | shell, `EXIT_CODE=0` |
| 3a | `npm run typecheck --prefix apps/desktop-ui` (cwd workspace root) | 0 | `tsc --noEmit`, no diagnostics | shell, `EXIT_CODE=0` |
| 3b | `python -m ruff check app tests` (cwd `services/agent-orchestrator`) | 0 | `All checks passed!` | shell, `EXIT_CODE=0` |
| 3c | `python scripts/check_layers.py` (cwd workspace root) | 0 | `check_layers: OK — 121 file(s) scanned, imports clean` | shell, `EXIT_CODE=0` |
| 4 | Acceptance-map oracles that the battery's three files do **not** cover: `pytest tests/test/test_ext_mcp_registry.py::{test_no_spawn_without_optin,test_repo_supplied_enablement_does_not_spawn,test_duplicate_server_id_single_spawn_and_namespaced_tools,test_restart_cap_writes_one_row_per_attempt_and_one_failed_row,test_stop_leaves_no_live_child,test_restart_cap_fails_closed_and_drops_tools} -q` (cwd `services/agent-orchestrator`) | 0 | **6 passed, 6 total** | `run_call_01_5j02RpS1vGgBs834x2Ku1936` |

The developer's receipts for #1 (52/52) and #2 (3/3, 17/17) reproduce exactly on my own run.

## 2. Invariants (battery item 4)

| Invariant | Expected | Evidence | Status |
|---|---|---|---|
| `PRAGMA user_version` | 6 | `test_mcp_policy.py:105-106` asserts `PRAGMA user_version == SCHEMA_VERSION == 6`; green in run 1 | **verified (executed)** |
| `WS_EVENT_NAMES` length | 8, no `mcp*` name | `test_mcp_lifecycle.py:337-341` (`test_no_new_event_name`); green in run 1 | **verified (executed)** |
| `DEFAULT_SETTING_KEYS` | `()` | `app/settings/registry.py:340`: `DEFAULT_SETTING_KEYS: tuple[SettingKey, ...] = ()` | **source-read only** — no oracle asserts the empty default; a bare `create_app()` dropping a key would not be caught. Recommendation, not a blocker. |
| No migration file added | `migrations.py` untouched by M-018 | `git log -1 -- app/storage/migrations.py` → `50e046e72 chore(candidate): M-015 validation candidate`; `git diff --name-only HEAD~1 HEAD -- services/agent-orchestrator/app/storage/` → empty | **verified** |
| No raw secret in response / row / audit (`scan_db` / `scan_paths`) | 0 findings after 10 attempts | **not executed.** No M-018 oracle calls `scan_db` or `scan_paths`; `test_env_literal_zero_leak` hand-scans (`_db_findings`, one needle, one attempt). Its docstring at `test_mcp_connections.py:12` claims "`scan_db` is not shipped", which is false: `app/security/secrets.py:165,192` defines both, and `test_settings_api.py:604`, `test_model_providers.py:392`, `test_llm_factory.py:215` already import them. | **GAP** (see F-064-AC-3) |

## 3. The five security closure oracles — exist and pass

All five exist and were executed **as named nodes**, not merely as part of a green file:

| Oracle | Location | Result |
|---|---|---|
| `test_record_rejects_argv_fields` | `test_mcp_connections.py:289` | pass |
| `test_changed_manifest_requires_new_opt_in` | `test_mcp_lifecycle.py:184` | pass |
| `test_role_and_run_id_bound_server_side` | `test_mcp_policy.py:145` | pass |
| `test_simulate_dispatch_count_zero` | `test_mcp_policy.py:250` | pass |
| `test_child_error_text_not_forwarded` | `test_mcp_policy.py:276` | pass |

Targeted run: **5 passed, 5 total**, receipt `run_call_01_9OXmNjneKXFvv7LEwpgy4279`.

## 4. Risk (a) — "no boot-time `apply()`": **NOT met at boot; met only at apply**

**Adjudication: F-066-AC-1's "khi cả hai điều kiện thoả thì đúng 1 tiến trình" holds at `PUT` time only. At service boot it does not hold — a connection persisted with `enabled=true` and a matching `manifest_sha256` gets 0 children.**

Evidence chain (each link executed or read at the revision):

1. `app/api/server.py:243-251` — `lifespan` starts **only the bundled** lifecycle: `_app.state.mcp.start(...)`. `app.state.mcp` is `McpLifecycle()` (`server.py:272`), which owns `qa-runner-mcp`/`qa-workspace-mcp` only (`app/mcp/lifecycle.py:1-6`).
2. `app/api/server.py:300-304` — `McpConnectionsRuntime(...)` is constructed and never started. Its `finally` (`server.py:254-255`) likewise stops only `_app.state.mcp`.
3. `grep -n "\.apply\(" app` → exactly two call sites: `app/api/mcp_connections_router.py:221` (PUT) and `:259` (DELETE). No startup hook, no event handler.
4. `app/mcp/runtime.py` has **no `start()` method** (methods: `__init__`, `loaded`, `digest_of`, `set_override`, `gate`, `apply`, `refusals`, `stop`, `_on_restart_cap`, `clients`, `health`, `running`). `gate()` is pure — it computes decisions and never spawns.
5. Consequence at boot: `self.registry is None` → `health()` returns `[]` (`runtime.py:279-286`), `running()` is `False` (`:288-289`), zero children.
6. The design names this seam: `design/00-design-plan.md:26` specifies `Runtime NEW McpConnectionsRuntime(...)` with `start()` building a fresh `McpRegistry` and `start(specs, enabled=gated)`, and the rollback note at `:33` says "drop the two `include_router` lines and `mcp_connections.start()`". **`start()` was never implemented or wired** — the implementation diverges from the reviewed, security-passed design.

Why the suite is green anyway: `test_changed_manifest_requires_new_opt_in` (lifecycle `:184`) and `test_restart_cap_disables_durably` (`:247`) both reboot via a second `create_app(...)` and assert **no** spawn. Both pass *vacuously* because boot never spawns anything, for any input. No test reboots with a valid pin and asserts a child, so the positive direction is untested.

Two further consequences of the same missing wiring:

- **F-064-AC-4's second clause** ("chi sau khi operator `PUT … enabled=true` va restart, tien trinh moi duoc spawn") fails: after the restart, 0 children. (Spawn happens at `PUT`, before any restart.)
- **F-066-AC-3's shutdown half** ("goi stop (route hoac shutdown)"): `mcp_connections.stop()` is never called on shutdown, so custom children are not reaped when the service exits — route-stop is covered, shutdown-stop is not.

## 5. Risk (b) — over-capacity record shows `reason="not_started"`: **F-064-AC-5 satisfied**

**Adjudication: satisfied; no defect.**

- `GET /mcp/connections` returns a top-level `rejected` array built from `runtime.refusals(...)` (`mcp_connections_router.py:127-130`), whose entries are the registry's refusals — `{"id": …, "decision": "over_capacity"}` for the third enabled custom id.
- `_item` (`mcp_connections_router.py:83-84`) remaps any registry refusal into the record's `reason`: `if reason in NOT_STARTED_DECISIONS: reason = "not_started"`.
- F-064-AC-5 requires that the id *"vuot tran bi tu choi `over_capacity`"* — the word is the **refusal decision**, and it is surfaced verbatim in `rejected[].decision`. The record's `reason` is a different field whose closed vocabulary F-066 fixes as `state` + `reason` with `not_started` among them, so `not_started` is the conforming value there, not a loss of information.
- Executed: `test_over_capacity_third_connection_is_refused` (`test_mcp_connections.py:353-381`) asserts ≤2 `running`, ≥2 spawns, and that the third listing body contains `"over_capacity"`; green in run 1. `test_restart_cap_fails_closed_and_drops_tools` and `test_duplicate_server_id_single_spawn_and_namespaced_tools` (ext registry) cover the duplicate side; green in run 4.

Residual weakness (recommendation, not a blocker): the oracle accepts the string anywhere in the body (`json.dumps(third)`), so it would also pass if `over_capacity` leaked into an unrelated field; and the spawn assertion is `>= 2` with `running == 2`, which does not bound *cumulative* spawns.

## 6. Per-criterion coverage — 21 Must ACs

Evidence abbreviations: **R1** = battery run `run_call_00_bb3BHHAAdkZtRcer7h5S5683` (52/52); **R4** = ext-registry run `run_call_01_5j02RpS1vGgBs834x2Ku1936` (6/6); **R5** = security-oracle run `run_call_01_9OXmNjneKXFvv7LEwpgy4279` (5/5); **R2** = UI runs (17/17 and 4/4).

| AC | Status | Evidence / gap |
|---|---|---|
| **F-064-AC-1** | **verified** | `test_schema_lists_mcp_keys` (type `list`/`object`, `secret=false`, scopes) + `test_routes_401_before_any_statement` — R1 |
| **F-064-AC-2** | **verified** | 422 matrix green in R1: `env_literal` (`test_env_literal_zero_leak`), `restart_out_of_range` at −1/4/499/30001 (`test_manifest_invalid_422_field`), `schema_invalid`, `kind_mismatch` (`test_manifest_wrong_kind_is_refused`), `unsupported_format` (`test_yaml_manifest_is_unsupported`), `0 row + 0 audit` (`test_refusal_writes_nothing`) |
| **F-064-AC-3** | **partial** | Product half verified (422 `env_literal`; literal absent from response, `app_settings`, `app_settings_audit`). **Gap:** the criterion's named oracle — `scan_db` **and** `scan_paths` returning 0 findings after **10** attempts — is not exercised; `_db_findings` is a one-needle hand scan and `scan_paths` is never called on M-018 data. Docstring at `test_mcp_connections.py:12` is factually stale. |
| **F-064-AC-4** | **partial (2nd clause fails)** | 1st half verified: `test_enable_file_never_spawns`, `test_repo_supplied_enablement_does_not_spawn` (0 spawns) — R1/R4. 2nd half "sau `PUT` … va restart, tien trinh moi duoc spawn" **fails**: boot applies nothing (§4). |
| **F-064-AC-5** | **verified** | `test_duplicate_server_id_single_spawn_and_namespaced_tools` (R4), `test_over_capacity_third_connection_is_refused` (R1); risk (b) adjudicated in §5 |
| **F-064-AC-6** | **partial** | `restarts` == `plugin_audit` `restart` rows verified (`test_restarts_match_audit_rows`, R1). **Gap:** the healthy half (10 probe cycles ⇒ `restarts=0` with 0 restart rows) has no oracle. |
| **F-064-AC-7** | **partial** | Source-contract verified: 4 UI tests green (R2) include the added per-field test, plus `tsc --noEmit` green. **Gap:** no rendered receipt. Node cannot transform JSX in this repo (`test` header:3-6, consistent with `app_shell.test.ts`), so the oracle reads `.tsx` text; nothing proves the panel renders what the criterion says at runtime. Recorded divergence from `design/00-design-plan.md:41` (`.tsx` oracle) already carried in `07-qa-report-w1.md`. |
| **F-065-AC-1** | **partial** | Round-trip + `user_version` 6 verified (`test_policy_roundtrip_and_ladder`, `test_mcp_policy.py:105-106`); 422 `unknown_field`/`invalid_rule` verified (`test_policy_422_codes`) — R1. **Gap:** no restart-process read-back, and no M-018 oracle asserts `settings.changed` + one audit row per write (inherited from `SettingsStore`, tested in M-015). |
| **F-065-AC-2** | **verified** | `test_deny_wins_and_names_the_rule` — R1 |
| **F-065-AC-3** | **verified** | `test_when_unmet_is_absent_everywhere`, `test_role_and_run_id_bound_server_side` — R1/R5 |
| **F-065-AC-4** | **partial** | `test_simulate_matches_module_evaluate` compares `simulate` against `app/mcp/policy.evaluate` line-for-line — R1. **Gap:** no oracle compares `simulate` against the `GET /mcp/tools` route output, which the criterion names as the runtime path. |
| **F-065-AC-5** | **verified** | `test_max_calls_boundary_is_three` (1/2/3 allow, 4th `max_calls` + `rule_id`), `test_simulate_dispatch_count_zero` (simulate spends no budget) — R1 |
| **F-065-AC-6** | **verified** | `test_no_policy_yields_zero_tools_and_its_reason` (`reason="no_policy"`) — R1 |
| **F-065-AC-7** | **partial** | Simulate path verified (`test_simulate_preview_masked`); error path verified (`test_child_error_text_not_forwarded`, R5). Masking is implemented on the real call too (`app/mcp/gateway.py:34` returns `mask_value(result)`), but **no oracle executes a successful real call** and inspects the payload — the criterion explicitly asks for both paths. |
| **F-066-AC-1** | **partial (boot half fails)** | `test_no_spawn_when_unmet` + `test_one_process_when_met` verified **at apply time** — R1. **Boot half fails**: with `enabled=true` and a matching pin, boot spawns 0 (§4). |
| **F-066-AC-2** | **verified** | `test_restart_cap_disables_durably` (durable `enabled=false`, reboot 0 spawn), `test_restart_cap_ordinals_and_backoff`, `test_restart_cap_writes_one_row_per_attempt_and_one_failed_row` (R4), `test_restart_cap_fails_closed_and_drops_tools` (R4) |
| **F-066-AC-3** | **partial** | Route-stop verified: `test_stop_kills_parent_and_grandchild` (PID tree dead within grace), `test_stop_leaves_no_live_child` (R4), restart-after-stop works. **Gap:** the shutdown path never calls `mcp_connections.stop()` (server.py:254-255 stops bundled only) — custom children are not reaped on service exit. |
| **F-066-AC-4** | **verified** | `test_healthz_connections_block` (`id`/`state`/`restarts`/`reason` beside bundled, HTTP 200) + `test_healthz_status_degraded_only_when_failed` — R1 |
| **F-066-AC-5** | **verified** | `test_restart_cap_ordinals_and_backoff` (≤3, ascending ordinals, 500–30000, non-decreasing) + `test_manifest_boundary_values_are_accepted` — R1 |
| **F-066-AC-6** | **verified** | `test_no_new_event_name` (8 names, none `mcp*`) + `test_health_transition_emits_nothing` — R1 |
| **F-066-AC-7** | **partial** | `test_bundled_not_counted_single_spawn` verified: bundled ids spawn once and are not counted in the cap of 2 — R1. **Gap:** "cả bốn đều chạy" at boot fails for the two custom connections (same root cause as AC-1). |

**Tally: 11 verified, 10 partial, 0 unverifiable.** No criterion is red; the suite genuinely passes everything it asserts.

## 7. Defects and owner

| # | Defect | Location | Failing check / observable | Owner |
|---|---|---|---|---|
| D-1 | Persisted opt-in is not resumed at boot: no `start()` on `McpConnectionsRuntime`, nothing in the `lifespan` or anywhere else calls `apply()`. Violates F-066-AC-1 (boot: both conditions met ⇒ 1 child) and F-064-AC-4 (spawn after `PUT` + restart). Deviates from `design/00-design-plan.md:26,33`. | `app/api/server.py:243-255` (lifespan), `:300-304`; `app/mcp/runtime.py` (no `start`); `app/api/mcp_connections_router.py:221,259` (only apply sites) | `pytest tests/test/test_mcp_lifecycle.py::test_opted_in_connection_runs_with_exactly_one_child` — collection error: no such test. The row is declared in `qa/acceptance-map.json` (F-066-AC-1) and absent from the file; the behaviour it would assert has no oracle. | `backend-developer` (implement/wire `start()`), `solution-designer` to confirm design intent |
| D-2 | Custom children are not stopped on shutdown (only bundled `mcp.stop()`), so a service exit can leave orphans; F-066-AC-3's "route hoac shutdown" is half-covered. | `app/api/server.py:254-255` | Same missing wiring as D-1; `test_stop_leaves_no_live_child` covers the route only. | `backend-developer` |

Neither defect is fixed by this seat (product code is out of scope).

## 8. Footprint of this seat's edits

| File | Change | Enclosing shape | Verification |
|---|---|---|---|
| `apps/desktop-ui/tests/mcp_connections.test.ts` | **+1 test** — `F-064-AC-7: every field the criterion names is rendered per row`: asserts `row.name`, `row.level`, `row.state`, `row.tools_count`, `row.restarts`, `row.reason`, `row.last_error` appear, plus a per-row `<Switch>` with an `ariaLabel`. Closes the gap where the AC names *tên, cấp manifest, restarts, lý do lỗi, nút start/stop mỗi dòng* but the oracle asserted only 3 of them. | `mcp_connections.test.ts` (assigned ticket path), `node:test` source-contract suite | `node --test ./tests/mcp_connections.test.ts` → **4 pass / 4**, exit 0; `npm run typecheck --prefix apps/desktop-ui` → exit 0 |
| `apps/desktop-ui/tests/app_shell.test.ts` | **untouched** (live M-007 oracle; no criterion required a change) | — | still 8/8 inside the 17/17 regression run |

TS diagnostics reported for the test file (`Cannot find name 'node:assert/strict'`, no `@types/node`) are pre-existing on every line of the file and are outside the `tsc --noEmit` project scope — typecheck stays green.

## 9. Acceptance-map integrity — recommendation (not a blocker)

`qa/acceptance-map.json` declares 39 rows, but **18 rows name a test function that does not exist at `f1c7a851`** (verified by grep across `services/agent-orchestrator/tests`):

- `test_mcp_lifecycle.py`: `test_declared_connection_without_opt_in_spawns_no_child` (rows F-064-AC-1, F-066-AC-1, F-066-AC-4), `test_opted_in_connection_runs_with_exactly_one_child` (F-066-AC-1), `test_restart_cap_disables_the_connection_persistently` (F-066-AC-2, F-066-AC-4), `test_no_new_event_name_is_introduced` (F-066-AC-6 — the shipped name is `test_no_new_event_name`).
- `test_mcp_policy.py`: all 11 rows (e.g. `test_policy_write_rejects_every_invalid_shape_without_writing` vs shipped `test_policy_422_codes`; `test_simulate_spends_no_budget` vs `test_simulate_dispatch_count_zero`; `test_deny_wins_on_the_runtime_route_too` has no shipped counterpart).

The behaviour is mostly covered under the shipped names (see §6), so this is a **map** defect, not a product defect: the map is the declared coverage oracle and cannot currently be executed as written. Owner: `qa-engineer` (wave-1 map author). Route: remap the 18 rows onto the shipped names, and add the missing-case rows listed as partial in §6.

**Recommended new oracles (owner `qa-engineer`, in priority order):** (1) boot-resume positive case — the row that D-1 needs; (2) `scan_db` + `scan_paths` after 10 leak attempts (F-064-AC-3); (3) real-call masking payload (F-065-AC-7); (4) simulate vs `GET /mcp/tools` route (F-065-AC-4); (5) healthy-server `restarts=0` over 10 probes (F-064-AC-6); (6) policy restart read-back + `settings.changed`/audit row (F-065-AC-1).

## 10. What would flip this verdict

D-1 and D-2 fixed (a `start()` on `McpConnectionsRuntime` wired into the `lifespan` on both edges), plus a positive boot-resume oracle, at which point F-066-AC-1, F-064-AC-4 and F-066-AC-7 move to verified and all gates stay green. The remaining partials are oracle-coverage work that does not change client-observable behaviour.
