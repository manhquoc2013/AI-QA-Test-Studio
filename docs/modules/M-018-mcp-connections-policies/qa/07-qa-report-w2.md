# M-018 QA — Wave 2 acceptance report (re-certification)

**Stage** engineering-qa-engineer-wave-2 · **Module** M-018 MCP Connections & Policies · **Date** 2026-12-11
**Verdict** Pass — every command exited 0 on the measured revision; 21/21 Must criteria carry a green carrier, F-064-AC-7 at the desktop source-contract rung.

## Revision measured

- `git rev-parse HEAD` → `9efbd860eb3f80a3b5bd2b041b2d843830f7de77`
- `git log -1 --format="%H %ci %s"` → `9efbd860… 2026-12-11 08:36:23 +0700 chore(candidate): M-018 validation candidate`
- Tree identity measured, not assumed: `git diff --ignore-space-at-eol --numstat HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/src apps/desktop-ui/tests` returned **no stat lines**, and `git diff --ignore-cr-at-eol --numstat HEAD -- services/agent-orchestrator/{app,tests} apps/desktop-ui/{src,tests}` (re-checked after the runs) returned **no stat lines**. The working-tree `M` entries on those paths are line-ending-only; the bytes measured equal the commit content.
- This supersedes the previous wave-2 receipt issued at `5f5714266…`, which the release gate rejected because the commit moved afterwards. Every receipt below was issued by this session against `9efbd86…`.

The one red measured at `5f57142…` is fixed at its stated cause: `McpRegistry.start` now tracks a call-local `declared` set (`services/agent-orchestrator/app/extensions/mcp/registry.py:158-177`) — a repeat id is refused with `duplicate_id` at `:171-173` before it can spawn, and `unknown_server` is narrowed to `wanted - declared` at `:176`. `test_duplicate_id_is_refused_at_the_registry` passes in the run below.

## Command ledger (executed this session on `9efbd86…`)

| # | Command (cwd) | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` (`services/agent-orchestrator`) | 0 | **62 passed, 62 total** in 114.82 s | `run_call_00_UvmWTYh5j9pPZfmAQXAQ0737` |
| 2 | `node --test ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | 0 | **4 passed, 4 total** (`tests 4 · pass 4 · fail 0 · skipped 0`, 238 ms) | `run_call_00_Ovty6HPJuVhJJFUyrHrS5466` |
| 3 | `node --test ./tests/app_shell.test.ts ./tests/providers.test.ts ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | 0 | **18 passed, 18 total** (`pass 18 · fail 0 · skipped 0`) | `run_call_01_LB6a0sfav93MBrEGPO4T6410` |
| 4 | `npm run typecheck --prefix apps/desktop-ui` (repo root) → `tsc --noEmit` | 0 | no diagnostics | — |
| 5 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` | — |
| 6 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 121 file(s) scanned, imports clean` | — |

Command 1 was re-executed freshly for this receipt (a parallel session's identical run was on disk but belongs to another session; this seat owns the receipt above). Backend count moved 59 → 62 as new oracles landed: `test_changed_manifest_requires_new_opt_in`, `test_put_manifest_is_not_a_declaration_source`, `test_project_scope_cannot_resurrect_a_revoked_global_opt_in`, `test_persisted_opt_in_resumes_on_boot`, `test_over_capacity_refusal_names_the_third_id`, `test_ten_probe_cycles_keep_restarts_zero`, `test_duplicate_id_is_refused_at_the_registry`, `test_role_and_run_id_bound_server_side` among them.

## Coverage — 21 Must criteria

Acceptance-map integrity: all **56 rows** of `qa/acceptance-map.json` resolve to a test function/name that exists in the named file (checked this round; the four F-064-AC-7 rows are `node --test` cases in `apps/desktop-ui/tests/mcp_connections.test.ts`).

| Criterion | Grade (previous → now) | Carrier | Measured |
|---|---|---|---|
| F-064-AC-1 | verified | `test_schema_lists_mcp_keys`, `test_routes_401_before_any_statement` (`test_mcp_connections.py`) | green in #1 |
| F-064-AC-2 | verified | `test_manifest_invalid_422_field`, `test_manifest_wrong_kind_is_refused`, `test_yaml_manifest_is_unsupported`, `test_manifest_boundary_values_are_accepted`, `test_refusal_writes_nothing`, `test_stale_revision_is_409`, `test_put_manifest_is_not_a_declaration_source` | green in #1 |
| F-064-AC-3 | verified | `test_env_literal_zero_leak`, `test_record_rejects_argv_fields` | green in #1 |
| F-064-AC-4 | verified | `test_enable_file_never_spawns`, `test_opt_in_then_restart_spawns`, `test_one_process_when_met`, `test_changed_manifest_requires_new_opt_in`, `test_project_scope_cannot_resurrect_a_revoked_global_opt_in`, `test_persisted_opt_in_resumes_on_boot` | green in #1 |
| F-064-AC-5 | partial → **verified** (both halves) | `test_duplicate_id_is_refused_at_the_registry` (registry seam: one refusal row, one child) + `test_over_capacity_refusal_names_the_third_id` (third id refused by id, stays `declared`, 2 concurrent children) | green in #1 |
| F-064-AC-6 | partial → **verified** | `test_restarts_match_audit_rows` + `test_ten_probe_cycles_keep_restarts_zero` (10 probe cycles: `restarts=0`, zero `restart` audit rows) | green in #1 |
| F-064-AC-7 | partial → **verified — desktop source-contract rung** | 4 cases in `apps/desktop-ui/tests/mcp_connections.test.ts` (tab id `tools` wired to the panel; `/mcp/connections` + `if_revision`; the seven row fields; `src/ui` primitives only) | green in #2, #3 |
| F-065-AC-1 | verified | `test_policy_roundtrip_and_ladder`, `test_policy_422_codes`, `test_stale_revision_is_409` | green in #1 |
| F-065-AC-2 | verified | `test_deny_wins_and_names_the_rule` | green in #1 |
| F-065-AC-3 | verified | `test_when_unmet_is_absent_everywhere` | green in #1 |
| F-065-AC-4 | verified | `test_simulate_matches_module_evaluate`, `test_simulate_dispatch_count_zero` | green in #1 |
| F-065-AC-5 | verified | `test_max_calls_boundary_is_three` | green in #1 |
| F-065-AC-6 | verified | `test_no_policy_yields_zero_tools_and_its_reason` | green in #1 |
| F-065-AC-7 | verified | `test_simulate_preview_masked`, `test_child_error_text_not_forwarded`, `test_tool_names_validated`, `test_role_and_run_id_bound_server_side` | green in #1 |
| F-066-AC-1 | verified | `test_no_spawn_when_unmet`, `test_one_process_when_met`, `test_persisted_opt_in_resumes_on_boot` | green in #1 |
| F-066-AC-2 | verified | `test_restart_cap_disables_durably` | green in #1 |
| F-066-AC-3 | verified | `test_stop_kills_parent_and_grandchild` | green in #1 |
| F-066-AC-4 | verified | `test_healthz_connections_block`, `test_healthz_status_degraded_only_when_failed` | green in #1 |
| F-066-AC-5 | verified | `test_restart_cap_ordinals_and_backoff` | green in #1 |
| F-066-AC-6 | verified | `test_no_new_event_name`, `test_health_transition_emits_nothing` | green in #1 |
| F-066-AC-7 | verified | `test_bundled_not_counted_single_spawn` | green in #1 |

**Grade total: 21 verified / 0 partial / 0 deferred.** Previous wave-2 grade was 18 verified / 3 partial; the three partials were F-064-AC-5 (duplicate half), F-064-AC-6 (ten-probe half) and F-064-AC-7 (rendered rung), and each is closed above.

**F-064-AC-7 rung, stated honestly.** The four desktop cases are source-contract assertions: they read `SettingsDialog.tsx` and `McpConnections.tsx` as text and match the tab wiring, the route/`if_revision` body, the seven rendered fields (`name`, `level`, `state`, `tools_count`, `restarts`, `reason`, `last_error`) and the `src/ui` primitive imports. They prove the shipped source carries the behaviour; they do **not** prove a rendered browser view. No rendered receipt was captured in this round: `apps/desktop-ui` does ship a vite dev-server and build (`apps/desktop-ui/package.json:6-10`), but the panel renders rows from a live `GET /mcp/connections` on a booted orchestrator, so a rendered journey needs a seeded backend and a Settings → Tools walk — the evidence-audit lane's deliverable, not a source-contract test. If a rendered rung is required before release, route it to that lane; it is not a defect in this wave and AC-7 is not deferred here.

## Cross-module reds — other lanes' debt (carried, not re-measured this round)

- **R1 — M-015 lane.** `services/agent-orchestrator/tests/test/test_f035_ac4_*.py` fails with `no such table: main.projects`. The table belongs to M-015's storage ladder; M-018 owns none of that schema. Owner: M-015 (backend), not this module.
- **R2 — M-012 lane.** `test_migration_three_extends_the_ladder` (M-012 migration suite) is red on the shared ladder. M-018 adds no migration (`schema` stays at v6, ADR-015 §2). Owner: M-012, not this module.

Neither red is on a file in this seat's write scope, and neither is cited as evidence for any M-018 criterion: all 21 carriers above are M-018 cases and all are green.

## Notes

- `apps/desktop-ui/tests/app_shell.test.ts` was not modified (frozen by F-064/F-066 briefs; the live M-007 oracle). Its 9 cases passed in command 3 as part of the 18 (9 + 5 providers + 4 MCP).
- `assumption:` F-064-AC-7 is accepted at the desktop source-contract rung — the highest rung this wave measured — as the re-dispatch directs; the product owner may overturn it by requiring rendered evidence from the evidence-audit lane.
- `assumption:` R1/R2 remain other lanes' debt on the strength of their owners' declarations and the previous wave's measurement; this lane did not run those suites this round because they own separate test files and their state is not evidence for M-018.
- Prior wave-2 red at `5f57142…` (`test_duplicate_id_is_refused_at_the_registry`, `registry.rejected == []`) is closed; the oracle now pins the registry refusal row and the single child.
