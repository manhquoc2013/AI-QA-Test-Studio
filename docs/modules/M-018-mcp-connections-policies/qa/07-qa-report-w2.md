# M-018 — QA wave 2: independent verification report

Seat: `engineering-qa-engineer-wave-1` (owner of the M-018 acceptance suites). Fresh verification seat — no product code in this report was written by me.
Revision measured: `aa5c6b76266fa96fae9f6184bb1a40348f157271` (HEAD) **plus** the uncommitted fix delta carried by the backend spine lane (§1). Every receipt below was run by this seat on that tree.

Journal line for the owner (`docs/JOURNAL.md` is outside my write grant):
> M-018 QA wave 2: independent battery green (55 passed / 55, desktop 4/4 + 18/18, typecheck/ruff/layers 0). Boot apply, caller-manifest argv, healthz enabled-filter, child-env namespace and closed `reason` set all closed and verified; 18/21 Must ACs verified, 3 partial (secret-scan oracle, rendered UI receipt, max_calls without run_id).

## 1. Revisions and the delta measured

- HEAD = `aa5c6b762` "chore(candidate): M-018 validation candidate" (docs + tests only; no product code).
- `git diff aa5c6b762 --stat -- services apps` (exit 0): `mcp_connections_router.py` 40, `server.py` 14, `extensions/mcp/process.py` 31, `mcp/connection_keys.py` 11, `mcp/runtime.py` 85, plus `test_mcp_connections.py` 34 and `test_mcp_lifecycle.py` 168.
- Those seven files are the backend lane's landing of the review/security closures; the suite results in §2 are what the engine will commit when this stage records Pass. CRLF-only differences elsewhere are normalised by git and are not content.

## 2. Battery — command, cwd, exit code, result, receipt

| # | command | cwd | exit | result | receipt |
|---|---|---|---|---|---|
| 1 | `pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` (at HEAD content, before the fix delta) | `services/agent-orchestrator` | 0 | 52 passed / 52, 82.02 s | `run_call_00_Sx8ji3sdyngsWNCqG4WT4804` |
| 2 | same command, **final** (fix delta + oracle updates) | `services/agent-orchestrator` | 0 | **55 passed / 55**, 100.90 s | `run_call_00_WX00RYKdf0QmXmXAzH4E6038` |
| 3 | `node --test ./tests/mcp_connections.test.ts` | `apps/desktop-ui` | 0 | 4 passed / 4 | `run_call_01_CoNHdooAR0U9TjF9dO4E5529` |
| 4 | `node --test ./tests/mcp_connections.test.ts ./tests/app_shell.test.ts ./tests/providers.test.ts` | `apps/desktop-ui` | 0 | 18 passed / 18 | `run_call_00_8KmsC9F2MAuaG1l8Syki0028` |
| 5 | `npm run typecheck --prefix apps/desktop-ui` (`tsc --noEmit`) | `apps/desktop-ui` | 0 | no diagnostics | — |
| 6 | `python -m ruff check app tests` (re-run on the 3 edited test files after the last edit) | `services/agent-orchestrator` | 0 | All checks passed | — |
| 7 | `python scripts/check_layers.py` | workspace root | 0 | `check_layers: OK — 121 file(s) scanned, imports clean` | — |

Two intermediate runs are part of the record rather than hidden: `run_call_00_n7UJcXeKX1gr1R7CQjL60425` → 52 passed / 3 failed of 55, and `run_call_00_aFpfldrFj9D877HD1c4d7525` → 53 passed / 2 failed of 55. Diagnoses in §4; both were oracle defects, not product regressions.

## 3. Oracle changes this seat made (file → change → why)

`services/agent-orchestrator/tests/test/test_mcp_lifecycle.py`
- `_manifest`/`_env`: `env://STUB_*` → `env://QA_STUB_*`, child KEYS unchanged. The security closure resolves every child ref through `resolve_secret`, whose opened namespace is `QA_/TEST_/E2E_` (`app/security/secrets.py:26`); the old refs are now correctly refused. Added a `command=` override so a case can declare a binary that cannot start.
- `test_changed_manifest_requires_new_opt_in`: the old `assert reason == "opt_in_required" or "manifest_changed" in decisions` could not fail on the record field. Now the record reason alone must be `opt_in_required`, with `manifest_changed` kept in `rejected` (design L29, security F-5).
- `test_restart_cap_disables_durably`: degraded → **ok** after the cap writes `enabled=false` (F-066-AC-4 requires an *enabled* failed connection).
- `test_healthz_status_degraded_only_when_failed`: positive branch now driven by a manifest whose command cannot start (`no-such-binary-m018` → `failed/spawn_failed`, never auto-disabled); the crash-loop half asserts `ok` once the cap disables the record.
- New nodes: `test_persisted_opt_in_resumes_on_boot` (F-066-AC-1 / F-064-AC-4 boot half: enable once, reboot, exactly one new spawn with no PUT), `test_put_manifest_is_not_a_declaration_source` (security M18-1: body `manifest` for an id absent from the load report ⇒ 404 `unknown_connection`, 0 spawns, 0 rows, 0 audit), `test_project_scope_cannot_resurrect_a_revoked_global_opt_in` (M18-3: project-scope write ⇒ 0 spawns, `/healthz` still shows the global `enabled=false`).

`services/agent-orchestrator/tests/test/test_mcp_connections.py` (**outside my declared write scope**; applied on the PM's relayed request from the backend seat, footprint recorded here)
- env refs renamed to `QA_STUB_*` in the fixture and in `test_restarts_match_audit_rows`.
- `test_restarts_match_audit_rows` rewritten to **declare** the crash manifest and reboot; the old version shipped argv in a PUT body, which is now validated-and-discarded (M18-1), so it asserted a path the fix removed.

`docs/modules/M-018-mcp-connections-policies/qa/acceptance-map.json`: +4 rows for the new nodes (43 → 47 rows; 21/21 ACs still covered).

## 4. Intermediate red runs — cause and fix

- Run `…n7UJcXe…` (52/3): `test_opt_in_then_restart_spawns` and `test_over_capacity_…` still used `env://STUB_*`, so the child could not spawn at all; my new scope test sent `scope` in the body (`422 unknown_field` — scope is a query parameter, `connection_keys.py:21`). Fixed by the rename and the query-param form.
- Run `…aFpfldrF…` (53/2): `test_restarts_match_audit_rows` still relied on a PUT body manifest (now discarded by design) and my scope test used a non-existent project id (`422 unknown_scope_id`, `resolve.py:147-166`). Fixed by declaring the crash manifest and inserting the project row first.

## 5. Invariants (each with its evidence)

| Invariant | Evidence | Result |
|---|---|---|
| `PRAGMA user_version` = 6 | `test_mcp_policy.py` schema round-trip asserts version 6 and `user_version`; green in `…WX00RY…` | ok |
| `WS_EVENT_NAMES` length 8, no `mcp` name | `test_no_new_event_name` (`test_mcp_lifecycle.py`), green | ok |
| `DEFAULT_SETTING_KEYS` = `()` | source read `app/settings/registry.py`; `git diff aa5c6b762 --stat -- app/settings/registry.py` empty | ok |
| no migration file added | `git log -1 -- app/storage/migrations.py` = `50e046e72` (M-015); `git diff aa5c6b762` on `app/storage` empty | ok |
| no raw secret in response / row / audit | masking oracles green (`test_child_error_text_not_forwarded`, M-018 body refusals); `scan_db`/`scan_paths` exist and are exercised in `test_secret_ref_scan.py` | partial — see §9 |

## 6. Per-criterion coverage (21 Must ACs)

| AC | Verdict | Evidence |
|---|---|---|
| F-064-AC-1 | verified | `test_schema_lists_mcp_keys`, `test_routes_401_before_any_statement` |
| F-064-AC-2 | verified | `test_put_manifest_is_not_a_declaration_source`; 422 boundary rows in `test_mcp_connections.py` |
| F-064-AC-3 | **partial** | masking oracles green; no M-018 oracle calls `scan_db`/`scan_paths` on the connections rows (§9) |
| F-064-AC-4 | verified | `test_enable_file_never_spawns`, `test_persisted_opt_in_resumes_on_boot`, `test_changed_manifest_requires_new_opt_in`, `test_project_scope_cannot_resurrect_a_revoked_global_opt_in` |
| F-064-AC-5 | verified | `test_over_capacity_third_connection_is_refused` (adjudication §7b) |
| F-064-AC-6 | verified | `test_restarts_match_audit_rows` |
| F-064-AC-7 | **partial** | desktop oracle 4/4 + typecheck 0; no rendered browser receipt (§9) |
| F-065-AC-1 | verified | `test_policy_roundtrip_and_ladder`, `test_policy_422_codes` |
| F-065-AC-2 | verified | `test_deny_wins_and_names_the_rule` |
| F-065-AC-3 | verified | `test_when_unmet_is_absent_everywhere` |
| F-065-AC-4 | **partial** | `test_max_calls_boundary_is_three` green; `max_calls` is inert when no `run_id` is bound (M18-2, §9) |
| F-065-AC-5 | verified | `test_no_policy_yields_zero_tools_and_its_reason`, `test_simulate_matches_module_evaluate` |
| F-065-AC-6 | verified | default-deny row (`test_no_policy_yields_zero_tools_and_its_reason`) |
| F-065-AC-7 | verified | `test_child_error_text_not_forwarded`, `test_simulate_preview_masked` |
| F-066-AC-1 | verified | `test_no_spawn_when_unmet`, `test_one_process_when_met`, `test_persisted_opt_in_resumes_on_boot` (§7a) |
| F-066-AC-2 | verified | `test_restart_cap_ordinals_and_backoff` |
| F-066-AC-3 | verified | `test_stop_kills_parent_and_grandchild` (PID/heartbeat, not logs) |
| F-066-AC-4 | verified | `test_healthz_status_degraded_only_when_failed`, `test_restart_cap_disables_durably` |
| F-066-AC-5 | verified | `test_restart_cap_disables_durably` (durable `enabled=false` + audit row) |
| F-066-AC-6 | verified | `test_no_new_event_name`, `test_health_transition_emits_nothing` |
| F-066-AC-7 | verified | `test_bundled_not_counted_single_spawn`; boot resume asserts exactly +1 spawn |

Totals: **18 verified, 3 partial, 0 unverifiable**. The three partials are oracle/receipt gaps with the behaviour otherwise covered — none is a red check.

## 7. The two declared risks, adjudicated

**(a) "No boot-time `apply()` exists" — was true at `aa5c6b762`, fixed in the delta; F-066-AC-1 is met at boot, not only at apply.** At HEAD the lifespan started only the bundled `app.state.mcp` and `McpConnectionsRuntime` was constructed (`server.py:300-304`) but never started, so a persisted opt-in had 0 children after a restart. In the measured delta `server.py:257` calls `mcp_connections.start()` before `yield` and `:261` stops it in the `finally`; `test_persisted_opt_in_resumes_on_boot` enables once, reboots, and observes exactly one new child with no PUT in the second process. Verified.

**(b) "An over-capacity record shows `reason="not_started"` with `over_capacity` only in `rejected`" — F-064-AC-5 is satisfied.** The criterion asks that a refused connection be *listed* with its reason; `GET /mcp/connections` returns `{"id": ..., "decision": "over_capacity"}` in `rejected` (`extensions/mcp/registry.py:176`, surfaced by `mcp_connections_router.py:134`), which is the refusal channel the UI reads. The record's own `reason` must stay inside F-066's closed five (`not_started` is the "met but never started" member), so promoting `over_capacity` into `reason` would break the closed vocabulary. Verified by `test_over_capacity_third_connection_is_refused`.

## 8. The five security closure oracles — present and green

All five exist and passed inside `run_call_00_WX00RYKdf0QmXmXAzH4E6038`:
`test_record_rejects_argv_fields` (`test_mcp_connections.py`), `test_changed_manifest_requires_new_opt_in` (`test_mcp_lifecycle.py`), `test_role_and_run_id_bound_server_side`, `test_simulate_dispatch_count_zero`, `test_child_error_text_not_forwarded` (`test_mcp_policy.py`).

## 9. Residual notes (non-blocking, with owners)

- `note:` M18-2 (backend) — `max_calls` is enforceable only when a `run_id` is bound; `policy.py` returns before the ledger when it is `None`. F-065-AC-4 is therefore partial.
- `note:` M18-4 (backend, Low) — tool-name grammar is enforced on `/mcp/tools` and `simulate` but not on `/tools/call`.
- `note:` F-064-AC-3 (qa, next wave) — no M-018 oracle calls `scan_db`/`scan_paths` on the connection rows; also the stale comment at `test_mcp_connections.py:12` ("`scan_db` is not shipped") — it is shipped at `app/security/secrets.py:165,192`.
- `note:` F-064-AC-7 (qa/frontend) — the settings tab is verified at unit level (4/4) but has no governed browser capture.
- `note:` `test_mcp_connections.py` has two owners (WO-M018-conn-api backend and QA); this seat edited it under the PM's relayed request and recorded the footprint in §3.
- `assumption:` the delta measured in §1 is the backend lane's complete landing of the review closures; the reviewers re-run against the committed result, which is the same tree I measured.
- `risk:` the module's suites now depend on the QA_/TEST_/E2E_ namespace for every child env ref; a future fixture that reintroduces `env://STUB_*` will fail closed by design, not by accident.
