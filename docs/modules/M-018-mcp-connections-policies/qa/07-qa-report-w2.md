# M-018 QA — Wave 2 acceptance report (re-certification at `7caab3035`)

**Stage** engineering-qa-engineer-wave-2 · **Module** M-018 MCP Connections & Policies · **Date** 2026-12-11
**Seat** qa-engineer, verification owner for this revision; no product code edited.
**Verdict** **Pass** — every assigned command exited 0 on the measured revision, and all 21 Must criteria carry a green carrier at the rung named in the coverage table. F-064-AC-7 is verified at the **desktop source-contract rung**, stated as the measured rung in its row.

---

## 1. Revision measured

| Item | Value |
|---|---|
| Measured revision | `7caab3035be7d894d5442b2193dfb26e1d10ba45` = `git rev-parse HEAD` |
| Commit time | 2026-12-11 08:54:56 +0700 |
| Tip commit scope | docs only — `git diff --name-only 9efbd860e 7caab3035 -- services apps` → **empty** |
| Code delta since the work order's `6b1f1218e` | 3 files: `services/agent-orchestrator/app/extensions/mcp/registry.py` (+14), `tests/test/test_mcp_connections.py` (+94), `tests/test/test_mcp_lifecycle.py` (+5/−5) |
| Storage/migrations delta since `6b1f1218e` | none — `git diff --name-only 6b1f1218e 7caab3035 -- services/agent-orchestrator/app/storage` → **empty** |
| Worktree vs HEAD over `services/…/app`, `services/…/tests`, `apps/desktop-ui/src`, `apps/desktop-ui/tests` | no content delta — `git diff --ignore-space-at-eol --numstat HEAD -- …` printed no rows (EOL warnings only) |

The work order names `6b1f1218e`; HEAD is three commits later and **the code did move** (the three files above), so re-running the battery is required rather than reused, and the battery below was executed on `7caab3035` after that change. The wave-2 red recorded at `5f57142…`/`6b1f1218e` on the `duplicate_id` half is closed by the `registry.py` change (§2).

---

## 2. Commands run — result and receipt

| # | Command | cwd | Exit | Result (verbatim) | Receipt / executor |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` | `services/agent-orchestrator` | **0** | `62 passed in 115.26s (0:01:55)` | `run_call_00_spJ5yquRoLaDihJOgu3X4823` (test_runner) |
| 2 | `node --test ./tests/mcp_connections.test.ts` | `apps/desktop-ui` | **0** | `tests 4 · pass 4 · fail 0 · skipped 0 · todo 0 · duration_ms 292.9709` | `run_call_01_20lzG9Vseg5UkkdpS14E0407` (test_runner) |
| 3 | `node --test ./tests/app_shell.test.ts ./tests/providers.test.ts ./tests/mcp_connections.test.ts` (three-file desktop regression) | `apps/desktop-ui` | **0** | `tests 18 · pass 18 · fail 0 · skipped 0 · todo 0 · duration_ms 591.1655` (9 app_shell + 5 providers + 4 MCP) | `run_call_00_yOZLgafoXoL4ofGzOiAu8899` (test_runner) |
| 4 | `npm run typecheck --prefix apps/desktop-ui` → `tsc --noEmit` | `apps/desktop-ui` | **0** | `No violations found.` — no diagnostics | lint executor |
| 5 | `python -m ruff check app tests` | `services/agent-orchestrator` | **0** | `All checks passed!` | bash executor |
| 6 | `python scripts/check_layers.py` | workspace root | **0** | `check_layers: OK — 121 file(s) scanned, imports clean` | bash executor |

`n pass` was read, not the exit code alone: command 1 is **62 passed / 62 total** with no skips in the file set; commands 2–3 report `fail 0`, `skipped 0`, `todo 0` explicitly. The runners are the direct tools (`pytest`, `node --test`); no package test script was invoked. The relative targets in commands 1–3 resolve only under their project directory (no `tests/test/test_mcp_connections.py` and no `tests/mcp_connections.test.ts` exists at the workspace root), so the cwd column is proven by the run, not assumed.

### Why command 1 is 62 and not the 59 of the last grading

`registry.py::McpRegistry.start` now keeps a call-local `declared` set: a repeated id is refused `duplicate_id` on its **first** repeat (`spec.id in self._records or not first_seen`), and the `unknown_server` sweep subtracts `declared` rather than the accepted set, so a declared-but-refused id is no longer double-reported. The two new oracles (`test_duplicate_id_is_refused_at_the_registry`, `test_over_capacity_refusal_names_the_third_id`) and `test_ten_probe_cycles_keep_restarts_zero` are the +3 nodes, 59 → 62.

---

## 3. 21-criterion coverage

Every carrier named below ran green in command 1 or 2 on `7caab3035`. Rung vocabulary: **HTTP+store** = the HTTP response *and* the persisted row / process ledger or audit store (two oracles); **desktop source contract** = `node --test` over the shipped `.tsx` source, the project's established UI rung (`app_shell.test.ts`, `providers.test.ts`).

| # | Criterion (Then, condensed) | Carriers | Rung | Status |
|---|---|---|---|---|
| 1 | F-064-AC-1 — schema lists the MCP keys, boot clean, `/mcp/connections*` 401 before any statement | `test_schema_lists_mcp_keys`, `test_routes_401_before_any_statement` (+ boot guard `test_boot_is_inert_without_the_mcp_settings_keys`) | python, HTTP | verified |
| 2 | F-064-AC-2 — bad manifest → 422 with `reason_code` + exact `field`, 0 rows / 0 audit | `test_manifest_invalid_422_field` (boundary matrix `max_restarts` −1/0/3/4, `backoff_ms` 499/500/30000/30001, literal/empty `env`, unknown field, wrong `kind`), `test_manifest_wrong_kind_is_refused`, `test_yaml_manifest_is_unsupported`, `test_manifest_boundary_values_are_accepted`, `test_refusal_writes_nothing`, `test_stale_revision_is_409`, `test_put_manifest_is_not_a_declaration_source` | python, HTTP+store | verified |
| 3 | F-064-AC-3 — literal `env` refused 422 `env_literal`; literal never lands anywhere; 0 findings on the secret scan | `test_env_literal_zero_leak` (response, settings row, `app_settings_audit`, `plugin_audit`), `test_record_rejects_argv_fields` | python, HTTP+store | verified |
| 4 | F-064-AC-4 — enable-file alone spawns nothing; only operator opt-in (and a changed manifest) spawns | `test_enable_file_never_spawns`, `test_opt_in_then_restart_spawns`, `test_changed_manifest_requires_new_opt_in`, `test_persisted_opt_in_resumes_on_boot`, `test_project_scope_cannot_resurrect_a_revoked_global_opt_in`, `test_one_process_when_met` | python, HTTP+real-PID ledger | verified |
| 5 | F-064-AC-5 — duplicate `id` → `duplicate_id`; third enabled id → `over_capacity` (cap 2 concurrent); no child spawned for either | `test_duplicate_id_is_refused_at_the_registry` (`rejected == [{"id":"MCP-X","decision":"duplicate_id"}]`, `len(list_servers()) == 1`, **exactly 1 PID in the spawn ledger**), `test_over_capacity_refusal_names_the_third_id` (`rejected` row names `MCP-C`, third row `state="declared"`/`reason="not_started"`, ledger ≥ 2, never 3), `test_over_capacity_third_connection_is_refused` (`len(running) == 2`) | python, registry state + real-PID ledger | **verified — both halves** |
| 6 | F-064-AC-6 — `restarts` equals the `restart` audit rows; a healthy server across 10 probe cycles keeps `restarts=0` with 0 `restart` rows | `test_restarts_match_audit_rows` (`restarts == select count(*) … event='restart'`), `test_ten_probe_cycles_keep_restarts_zero` (`range(10)` cycles, `restarts == 0` on `GET /mcp/connections/{id}` **and** on `/healthz`, plus `plugin_audit where event='restart'` count 0 before and after) | python, HTTP+store | **verified — both halves** |
| 7 | F-064-AC-7 — `tools` tab renders the connection list (name, level, state, tool count, restarts, error reason), per-row start/stop, existing `src/ui` primitives only | `mcp_connections.test.ts`: *the tools tab renders the MCP connections panel*, *the panel drives the connection routes and sends if_revision*, *every field the criterion names is rendered per row* (`row.name`, `row.level`, `row.state`, `row.tools_count`, `row.restarts`, `row.reason`, `row.last_error`, per-row `Switch`), *the panel stays on existing src/ui primitives* | **desktop source contract** — 4/4 green in command 2 | **verified at the desktop source-contract rung** |
| 8 | F-065-AC-1 — policy byte-json round-trip across restart, `user_version` 6, `migrations.py` untouched, `settings.changed` after commit + audit row, 422 `unknown_field`/`invalid_rule` | `test_policy_roundtrip_and_ladder`, `test_policy_422_codes` (parametrised), `test_stale_revision_is_409` | python, HTTP+store | verified |
| 9 | F-065-AC-2 — deny wins over allow, decision carries the `deny` `rule_id`, no call reaches the server | `test_deny_wins_and_names_the_rule` | python, HTTP | verified |
| 10 | F-065-AC-3 — unmet `when` removes the tool from the runtime list and from `simulate`; met `when` restores it | `test_when_unmet_is_absent_everywhere` | python, HTTP | verified |
| 11 | F-065-AC-4 — `simulate` == runtime evaluator on `decision`/`reason`/`rule_id`; 0 dispatch | `test_simulate_matches_module_evaluate`, `test_simulate_dispatch_count_zero` | python, HTTP | verified |
| 12 | F-065-AC-5 — `max_calls: 3`: calls 1/2/3 admitted, 4th refused `reason="max_calls"` with `rule_id`, tool still listed; `simulate` consumes no budget; a new `run_id` restores it | `test_max_calls_boundary_is_three` | python, HTTP | verified |
| 13 | F-065-AC-6 — no matching policy → empty list + `reason="no_policy"`; no default-allow | `test_no_policy_yields_zero_tools_and_its_reason` | python, HTTP | verified |
| 14 | F-065-AC-7 — payload masked before the LLM call, on `simulate` and on the real call path; originals absent from request, log, evidence | `test_simulate_preview_masked`, `test_child_error_text_not_forwarded`, `test_tool_names_validated`, `test_role_and_run_id_bound_server_side` | python, HTTP+log capture | verified |
| 15 | F-066-AC-1 — unmet condition → **0 children by real PID**, `state="declared"` + `opt_in_required`/`condition_unmet`; both met → exactly 1 | `test_no_spawn_when_unmet` (`_spawns(ledger) == []`), `test_one_process_when_met`, `test_persisted_opt_in_resumes_on_boot` — the ledger is written by the child itself (`stub_mcp_server.py` appends `os.getpid()`), so this is a real-PID oracle, not a product log | python, real-PID ledger | verified |
| 16 | F-066-AC-2 — crash-loop at the cap → `state="failed"`, `enabled=false` durable across restart, exactly 1 `failed`/`restart_cap` audit row, 0 spawn next boot; at `cap-1` still running | `test_restart_cap_disables_durably` | python, HTTP+store | verified |
| 17 | F-066-AC-3 — stop kills parent **and** grandchild inside `grace_s`, no orphan, immediate restart succeeds | `test_stop_kills_parent_and_grandchild` | python, real-PID | verified |
| 18 | F-066-AC-4 — `/healthz` 200 with per-connection `id`/`state`/`restarts`/`reason`; `status="degraded"` only with an enabled `failed` connection | `test_healthz_connections_block`, `test_healthz_status_degraded_only_when_failed` | python, HTTP | verified |
| 19 | F-066-AC-5 — clamp 3, increasing audit ordinals, backoff 500–30000 ms and non-decreasing | `test_restart_cap_ordinals_and_backoff` | python, store | verified |
| 20 | F-066-AC-6 — `WS_EVENT_NAMES` stays 8; operator changes emit only `settings.changed`; health transitions emit nothing | `test_no_new_event_name`, `test_health_transition_emits_nothing` | python, event capture | verified |
| 21 | F-066-AC-7 — bundled servers need no opt-in, are not counted against the custom cap of 2, and spawn exactly once | `test_bundled_not_counted_single_spawn` | python, real-PID ledger | verified |

**Tally: 21 verified / 0 red.** Previous wave-2 grade on `6b1f1218e` was **18 verified with 3 at a lower rung** (#5 F-064-AC-5, #6 F-064-AC-6, #7 F-064-AC-7); all three now carry green carriers, and the rung for each is named in its row (#5 and #6 at HTTP+store, #7 at the desktop source contract).

### Acceptance-map integrity (checked, not assumed)

- `qa/acceptance-map.json` is clean against HEAD (`git diff --stat HEAD -- …/acceptance-map.json` → no output) and holds **55 rows**.
- **Every mapped test name exists.** All 55 rows resolve: 4 desktop rows match the four `test(...)` names in `mcp_connections.test.ts` verbatim; the remaining rows match the `def test_…` names in the three Python files (`17` in `test_mcp_connections.py`, `16` in `test_mcp_policy.py`, `15` in `test_mcp_lifecycle.py` = **48 functions**, parametrised into the 62 collected nodes of command 1).
- **47 of the 48 Python functions are AC carriers**; the 48th, `test_boot_is_inert_without_the_mcp_settings_keys`, is a regression guard added at the evidence audit's recommendation and is intentionally not tied to a criterion.
- Three rows carry waived ids (`M18-2`, `M18-4`, `S2`) and are extra carriers, not criterion rows.

---

## 4. Cross-module reds — other lanes' debt

Neither red is on a file in this seat's scope, neither is a carrier for any M-018 criterion, and **neither was re-run here**: they own separate test files whose state is not evidence for M-018, and both are measured in the evidence-audit report at `6b1f1218e`. Attribution holds on this revision: `git diff --name-only 6b1f1218e 7caab3035 -- services/agent-orchestrator/app/storage` is empty, so no M-018 commit since that measurement touches storage or migrations.

- **R1 — M-015 lane.** `services/agent-orchestrator/tests/test/test_f035_ac4_*` (and its `tests/explorer/` twin) → `sqlite3.OperationalError: no such table: main.projects` at `app/storage/migrations.py:366`, the v6 trigger `projects_clear_app_settings`. The table belongs to M-015's storage ladder; M-018 owns none of that schema. Owner: **M-015**, not this module.
- **R2 — M-012 lane.** `tests/test/test_account_lease.py::test_migration_three_extends_the_ladder_without_if_not_exists` → `AssertionError`: the v3 ladder step emits `CREATE TABLE IF NOT EXISTS` for `campaigns`/`accounts`, which M-012's ladder contract forbids. M-018 adds no migration (schema stays at v6, ADR-015 §2). Owner: **M-012**, not this module.

The project-wide white-box half stays `false` in `_evidence.json` while R1/R2 are red in their own lanes; that whole-project derivation is the gate's, and it is not what this report certifies.

---

## 5. Notes, assumptions, risks

- `note:` This Pass certifies M-018 acceptance on `7caab3035` only. Receipts here have a short half-life: any further commit touching `services/agent-orchestrator/app`, `services/agent-orchestrator/tests` or `apps/desktop-ui/src` re-stales them, and the battery must be re-run on the new revision.
- `note:` `test_health_transition_emits_nothing` (F-066-AC-6) was the node the evidence audit flagged flaky at `6b1f1218e` (red on first run, green on the next three, `flake-suspected` for a 30 s wall-clock wait against the crash loop). It was **green on the first run of command 1** on this revision; one green run is consistent with the audit's read and does not by itself retire the flag.
- `note:` `qa/acceptance-map.json` lists `test_over_capacity_third_connection_is_refused` twice (rows for F-064-AC-5 at lines 16 and 45, identical content) — a hygiene fix for the map owner; it changes no criterion outcome and no verdict.
- `assumption:` F-064-AC-7 is accepted at the desktop source-contract rung — the highest rung this battery measures and this project's shipped pattern for `.tsx` (`node` type-stripping has no JSX transform, `mcp_connections.test.ts:3-9`). The product owner may overturn it by requiring rendered evidence.
- `risk:` F-064-AC-7's carriers prove that the shipped `SettingsDialog.tsx`/`McpConnections.tsx` declare every field, route, `if_revision` and per-row control the criterion names, and that no new design-system dependency is imported. They do not prove the rendered DOM of a running window; the rendered rung is not measured by this battery.
- `note:` `apps/desktop-ui/tests/app_shell.test.ts` was not modified — it is frozen by the F-064/F-066 briefs and remains the live M-007 oracle; its 9 cases passed inside command 3 as part of the 18.
