# Dev wave 1 — M-018 backend (review round: security 06 + code review 08)

## Work orders delivered
WO-M018-spine · WO-M018-conn-api · WO-M018-policy · WO-M018-crashloop → **implemented**. Every finding of the review level is answered below; two closure *oracles* are owed by their owning seat (see Open risks). `apps/desktop-ui/**` untouched.

## Findings answered (each with the artefact that settles it)
- **M18-1 / CALLER_MANIFEST_BECOMES_SPAWN_ARGV (Critical)** — fixed at cause in the previous round; the review's anchors (`set_override`, `overrides`, digest from body) no longer exist: `connection_keys.py:19-27` (manifest is `VALIDATED_ONLY_FIELDS`, not writable), `mcp_connections_router.py:166-170` (404 `unknown_connection` for any id absent from the load report), `runtime.py::apply` (argv = `spec_of(loaded[rid])` only). Oracle `test_mcp_lifecycle.py::test_put_manifest_is_not_a_declaration_source` exists and passes. Scratch: phantom+manifest → 404, 0 rows, revision unchanged; stored pin == file digest ≠ body digest.
- **M18-3 (Medium)** — fixed: `runtime.spawn_input()` reads the global layer only and is the sole input to `start()`, PUT and DELETE. Oracle `test_project_scope_cannot_resurrect_a_revoked_global_opt_in` exists and passes; scratch shows `spawn_input()` == the global rows with no child.
- **F2 BOOT_APPLY_MISSING** — fixed: `McpConnectionsRuntime.start()` (gate + single `McpRegistry.start` door, no-op when nothing persisted, durable disable honoured) wired into the lifespan on both edges. Oracle `test_persisted_opt_in_resumes_on_boot` passes.
- **F3 HEALTHZ_DEGRADED_IGNORES_ENABLED** — fixed: `/healthz` degrades only for `state=="failed"` **and** `enabled is True`; oracles flipped by QA (cap → `ok`, positive branch via `spawn_failed`).
- **F4 ENV_ALLOWLIST_BYPASS** — fixed: `process.resolve_child_ref` is `resolve_secret` only (fast path, grammar re-check and denylist deleted); `env://STUB_NAME`, `env://AWS_SECRET_ACCESS_KEY`, `env://QA_ORCH_TOKEN` refuse, `env://QA_*` resolves.
- **F5 REASON_OUTSIDE_CLOSED_SET** — fixed: `runtime.project_reason()` maps `manifest_changed`→`opt_in_required`, `not_loaded`/`bundled`/registry refusals→`not_started`; `manifest_changed` survives in `rejected` only. QA removed the `or`-oracle.
- **M18-2 (Medium) max_calls inert** — **fixed this round**: `policy.evaluate` binds the budget to `connection:<id>` when no run is bound (`policy.py:211`). Scratch: 4 × `POST /mcp/tools/call` under `max_calls:3`, no `run_id` → `[404,404,404,403]`, 4th `reason="max_calls"`.
- **M18-4 (Low) name grammar on `/tools/call`** — **fixed this round**: `is_valid_rule_id(connection)` + `is_valid_tool_name(tool)` refuse 422 `invalid_type`/`tool` before `evaluate` and the child. Scratch: `"bad name"` and `"a:b"` refused, `"lint"` reaches the lookup.
- **S1 (gate ∃-deviation vs L25)** — not a code defect: the gate asks "may this rule make this connection reachable", the evaluator decides a concrete `(connection,tool)`. Interpretation belongs to `solution-designer` if L25 should be restated.
- **S2 (`when.connection:["*"]`)** — **fixed this round**: `policy._when_holds` treats `"*"` as "any", symmetric with `runtime._when_satisfiable`; scratch: `when.connection:["*"]` → `allow`.
- **S3 (cap write)** — retry ≤3 on a concurrent revision landed last round; "the record's own layer" is moot because the spawn set is global-only (M18-3), so a narrower-layer record is never spawned and never needs disabling.
- **S4 (policy CAS)** — **fixed this round**: `PUT /mcp/policy` now requires `if_revision` (422 `invalid_type`/`if_revision`), one contract with the connections route; scratch confirms.
- **F6/F7 (acceptance map, no green receipt)** — stale: QA wave 2 re-ran the module (receipt `run_call_00_WX00RYKdf0QmXmXAzH4E6038`, 55 passed) and updated the map; this round's receipts are below.

## Files changed
This round: `app/mcp/policy.py` (budget key, wildcard `when`), `app/api/mcp_policy_router.py` (name grammar, strict CAS). Earlier rounds: `app/mcp/{runtime,connection_keys}.py`, `app/api/{mcp_connections_router,server}.py`, `app/extensions/mcp/process.py`.

## Build, lint, typecheck
- `pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` → **55 passed, 55 total**, exit 0, receipt `run_call_00_impNegxcOADIjsKEEJjV3250`.
- `python -m ruff check app tests` → exit 0, "All checks passed"; `python scripts/check_layers.py` → exit 0, `121 file(s) scanned, imports clean`.
- Scratch (real app, real seams): 7/7 for M18-2, M18-4, S2, S4; earlier 14/14 for M18-1, M18-3, F4, F-066-AC-4.
- `typecheck` — NONE declared for Python; no Rust file changed, so `cargo check` is not owed.

## Data and contract changes
none — no migration, `user_version` 6, `WS_EVENT_NAMES` 8, record `{id,name,enabled,manifest_sha256}`.

## Open risks
- **`qa-engineer`**: the M18-2 / M18-4 / S2 closure nodes belong in `services/agent-orchestrator/tests/test/test_mcp_policy.py`, which this seat's grant refuses; exact bodies sent (`msg_25ff39330001wPb8bbtY6icaUI`). Behaviour is green in product code and in scratch evidence.
- journal: "M-018 — custom MCP connections boot through `McpConnectionsRuntime.start()` and spawn only from the global record layer with the loader's own `manifest_sha256`; `reason` projects onto the closed set; child `env://` refs resolve through `resolve_secret` only; `max_calls` binds to the connection when no run is bound (M18-1..M18-4)."
