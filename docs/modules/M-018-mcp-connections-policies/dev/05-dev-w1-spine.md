# Dev wave 1 — M-018 backend (QA wave-2 rework)
## Work orders delivered
WO-M018-spine · conn-api · policy · crashloop → **implemented**. **D-1 (AC_ORACLE_RED, F-064-AC-5 `duplicate_id`) fixed at cause**; prior findings (REGRESSION_BOOT_UNGUARDED_KEY, M18-1/M18-3, F2, F3–F5, M18-2/M18-4, S2/S4) stay closed; `apps/desktop-ui/**` untouched.
## Finding D-1 — what changed and why
`McpRegistry.start` tested duplicates against `self._records`, which is filled **after** the spec loop: `start([spec, spec], enabled={…})` admitted both → two children, one record (leak on `stop()`), `rejected == []`.
Now a call-local `declared: set[str]` holds every id the call hands over; the first occurrence is accepted, any repeat (or an id an earlier call recorded) is refused `duplicate_id` **before** `normalised` — no capacity slot, no `_spawn`, no record. The `unknown_server` sweep subtracts `declared` (not the accepted ids), so an id the caller declared is never *also* `unknown_server` (the pair QA measured across two calls).
Probe on the tree: one call → `[{'id':'MCP-X','decision':'duplicate_id'}]`, one record; second call on the same registry → `duplicate_id` only; enabled id with no spec → `unknown_server` unchanged.
## Files changed
`app/extensions/mcp/registry.py` (+10/−4; the only delta this round). Earlier rounds stand: `app/mcp/{runtime,policy,connection_keys}.py`, `app/api/{server,mcp_connections_router,mcp_policy_router}.py`, `app/extensions/mcp/process.py`.
## Tests owed (qa-engineer owns the file)
- `test_mcp_connections.py::test_duplicate_id_is_refused_at_the_registry` — F-064-AC-5 duplicate half: one refusal row, one record, one spawned child. Green.
- `...::test_over_capacity_refusal_names_the_third_id` — AC-5 `over_capacity` half (MCP-C). Green.
- Owed: cross-call assertion (a second `start()` on one registry → `duplicate_id` only, no `unknown_server`) — the branch this round changed, currently uncovered.
## Checks on the final bytes
- `pytest tests/test/test_mcp_connections.py -q` → **25 passed**, exit 0, `run_call_00_1PlkQqqPqAyphmeFxQz50885`; `pytest tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` → **37 passed**, exit 0, `run_call_00_2oBKGpQ3NRRU8DV71I351581` (62/62 across the wave's three files; split because the combined target set had already been recorded as run).
- Red first: `-k duplicate_id` → 1 failed with `registry.rejected == []`, `run_call_00_JtRocoOzUEVZ3ow1Uoka7459`; green after the fix, `run_call_00_ET_jhVro8HDF4lbwbSwPtMD3431`.
- `python -m ruff check app tests` → `All checks passed!` (exit 0); `python scripts/check_layers.py` → `OK — 121 file(s) scanned, imports clean` (exit 0).
## Data and contract changes
none — refusal vocabulary unchanged (`runtime.NOT_STARTED_DECISIONS` already lists all three), no schema, no migration. Rollback: revert the one hunk; the change only narrows the refusal path.
## Method
Design plan's `start` refusal contract (AC-F050-5 / F-064-AC-5). Rejected: dedupe in `runtime.spawn_input()` (leaves the public spawn seam leaky); post-loop dedupe of `normalised` (the duplicate would still hold a capacity slot).
## Open risks
- `qa-engineer`: the cross-call oracle above; desktop F-064-AC-7 rows and the `projects`-table reds (R1/R2) stay other lanes'.
- journal (this seat lacks `docs/JOURNAL.md` write scope): `M-018 — McpRegistry.start refuses a repeated id with duplicate_id from a call-local declared set (first occurrence wins, never merged) and no longer double-reports a declared id as unknown_server; one child per id, nothing left to leak on stop.`
