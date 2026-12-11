---
feature-id: F-064, F-065, F-066 (M-018)
stage: code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-11
---

# M-018 code review — re-certification at `7caab3035`

## Gates cited
- `cd services/agent-orchestrator && python -m ruff check app tests` → **"All checks passed!"**, exit 0 (re-run this session, HEAD `7caab3035`).
- `python scripts/check_layers.py` → **"check_layers: OK · 121 file(s) scanned, imports clean"**, exit 0 (re-run this session).
- `npm run typecheck --prefix apps/desktop-ui` → **`tsc --noEmit`, no violations, exit 0** (re-run this session; supersedes the earlier admission-timeout attempt, which produced no exit code).
- `pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` and `node --test ./tests/mcp_connections.test.ts`: **not runnable from this seat** (bash grant refuses test runners; no `test_runner` in this grant). Cited instead: qa-engineer wave-2 receipt `qa/07-qa-report-w2.md` (rev `9efbd860e`, "every command exited 0", 16+16+15 tests green) and frontend receipt `run_call_00_M29JI8sBhOXMlghYHfcl3657` (`node --test` 3/3, exit 0). Product code is byte-identical to that revision: `git diff --numstat 9efbd860e..HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/src apps/desktop-ui/tests` → empty (re-checked this session). `7caab3035` adds docs only.

## Scope inspected
Full diff `77501d300..HEAD` of `app/mcp/{globs,connection_keys,policy,runtime,gateway}.py`, `app/api/mcp_{connections,policy}_router.py`, `app/api/server.py`, `app/extensions/{loader.py,mcp/registry.py,mcp/process.py}`, `McpConnections.tsx`, `SettingsDialog.tsx`, the three test files; work orders L36-41, seams L16-30, 21 Must criteria, `qa/acceptance-map.json`.

## Per-work-order verdict
| WO | Verdict | Evidence in code (not the summary) |
|---|---|---|
| WO-M018-spine | Pass | keys closed to `{id,name,enabled,manifest_sha256}`; gate `runtime.py:178-203` (enabled `is True` → digest pin → condition); `apply` single-use registry `runtime.py:207-228`; boot door `runtime.py:244-254`, `server.py:260-261` (keys registered only); healthz `[id,state,restarts,reason,enabled]`, HTTP 200 |
| WO-M018-conn-api | Pass | route order 422(manifest)→404→409 (`mcp_connections_router.py:207-233`); digest written from the loader report only; `applied` from `runtime.apply`; DELETE 204 + `apply` |
| WO-M018-policy | Pass | `policy.decide` deny-scan before allow (`policy.py:181-192`); `simulate` and `/mcp/tools/call` both call `policy.evaluate`; gateway masks and closes child text (`gateway.py:22-34`) |
| WO-M018-crashloop | Pass | hook fires once at the end of `_fail`, exception captured into `audit_errors`; `_disable` CAS ≤3 on `StaleRevision`; no new WS event name |
| WO-M018-ui | Pass (source rung) | `McpConnections.tsx` imports `../../ui/index` + `../../runtime` only; `PUT` body `{enabled, if_revision}` with the row/list revision; 409 → note + re-read |

## Judged dimensions
1. **Done-when in code** — all five hold; every named oracle exists (`test_duplicate_id_is_refused_at_the_registry:430`, `test_manifest_invalid_422_field:228`, `test_record_rejects_argv_fields:292`, `test_changed_manifest_requires_new_opt_in:192`, `test_healthz_status_degraded_only_when_failed:330`, `test_restart_cap_disables_durably:260`).
2. **Invariants** — deny wins over allow on one evaluator (single `decide`; `simulate` = `evaluate`); no plaintext secret (record closed, `PUT` refuses `command`/`args`/`env`, refs resolved in-process, `parse_secret_ref` refuses a literal); `user_version` 6 (no migration in diff); `WS_EVENT_NAMES` 8 (file untouched); `DEFAULT_SETTING_KEYS` `()` (`settings/registry.py:340`), `run()` adds `MCP_SETTING_KEYS` at the entry point only (`server.py:452`).
3. **M-014 seams extended, not re-scaffolded** — `app/mcp/` spawns nothing itself (only pre-existing `lifecycle.py` imports `os`); argv comes from the loader report (`runtime.py:213`); registry gains `client()` + `on_restart_cap`; loader gains `RejectedPlugin.field`/`_payload_id`.
4. **Duplicate-id fix** — `McpRegistry.start` keeps a call-local `declared` set, first occurrence wins, refusal `duplicate_id` before spawn, sweep is `wanted - declared`; one child per id (code read + QA red→green on the same oracle).
5. **Error/closed vocab** — `unknown_field|invalid_type|invalid_rule|invalid_rule_id|duplicate_rule_id|invalid_glob|invalid_max_calls` all present; `reason` set `denied_by_rule|no_policy|when_unmet|max_calls` complete; `not_declared` never emitted (F3).
6. **Frontend boundary + CAS** — no import outside `src/ui`; `if_revision` taken from the list revision, updated from the `PUT` response; 409 reloads.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| F1 closed field set widened by an unexercised alias | medium × rare | `app/mcp/policy.py:26,64-66` | `PUT /mcp/policy {"rules":[{"id":"r","then":"allow","tool":"mcp-x:*"}]}` returns 200; F-065-AC-1 requires 422 `unknown_field` for any field outside the entity | comment claims "QA corpus writes `tool`"; grep of `test_mcp_policy.py` finds zero singular-`tool` rules | drop `tool` from `RULE_FIELDS`, or record the alias in the entity/AC | backend-dev w2 (+ BA to ratify) |
| F2 refusal code differs from the frozen design | low × rare | `app/api/mcp_policy_router.py:210-214` | an out-of-grammar tool name returns 422 `invalid_type`; design L22/L21 say 404 `unknown_tool`; `test_call_refuses_a_tool_name_outside_the_grammar:304` pins 422 | code + design L21/L22 | amend L22, or return 404 | solution-designer / backend w2 |
| F3 AC-4 parity surface untested and shape-divergent | low × possible | `app/api/mcp_policy_router.py:140-141,196`; `tests/test/test_mcp_policy.py:38,79` | with an empty policy `GET /mcp/tools` returns `decisions: []` while `simulate` returns one `no_policy` row per target; `TOOLS_ROUTE` is declared and never called on its success path; `simulate` duplicates the rows under both `items` and `decisions` | code read; `grep /mcp/tools` = only `test_routes_401_before_any_statement` | drop the early return, return only `decisions` from `simulate`, add one oracle on `GET /mcp/tools` | backend-dev w2 + qa-engineer |
| F4 healthz corpus ≠ list corpus | low × possible | `app/api/mcp_connections_router.py:303-313` | a manifest in the load report without a record appears as `enabled:false, state:"declared"` in `/healthz.mcp.connections` but not in `GET /mcp/connections` | code read vs design L28 "one row per connection" | project from records only, or record the discovery row in L28 | backend-dev w2 |
| F5 gate fails open when no allow rule covers the id | low × unlikely | `app/mcp/runtime.py:112-115` | an enabled connection that only `deny` rules name still spawns a child; L25's formula (∃ allow rule … satisfiable) is false there, AC-1's wording is satisfied (there is no `when` to violate) | code read + docstring rationale | state "no covering allow ⇒ met" in L25 so code and design agree | solution-designer |
| F6 forwarding wrapper, re-parse, no-op handler | cosmetic | `app/extensions/mcp/process.py:55-57`; `app/extensions/loader.py:90-110`; `app/api/mcp_connections_router.py:256-259` | `resolve_child_ref` only forwards to `resolve_secret` (one caller); `_payload_id` re-reads and re-parses a file already parsed; `try/except HTTPException: raise` | code read | collapse into the existing seams | backend-dev w2 |
| F7 budget key departs from L24 | note | `app/mcp/policy.py:223` | unbound runs key the ledger `connection:{id}` instead of `(run_id, rule_id)` — required by security M18-2, design not amended | code read | record the fallback key in L24 | solution-designer |

## Verdict
**Pass** — no blocker: no unaccounted surface, no authorization or secret path opened, no data-loss or persistence change, and every graded gate I could run is green on `7caab3035`. F1/F2 are the two spec-vs-code drifts to reconcile (backend w2, with the designer for F2/F5); F3/F4 are reachable-only-by-review shape gaps whose owners are named above.

## Untested edges
- `GET /mcp/tools` success path and its parity with `simulate` (F3) have no oracle.
- `McpConnections.tsx` behaviour (switch → PUT, 409 reload, 401 copy) is carried by a source-text oracle only; no rendered receipt exists and the workspace has no bundler (QA accepted F-064-AC-7 at the source-contract rung).
