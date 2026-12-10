# Dev wave 1 — M-018 backend (review + evidence-audit round)

## Work orders delivered
WO-M018-spine · WO-M018-conn-api · WO-M018-policy · WO-M018-crashloop → **implemented**. Every finding of the review and evidence levels is answered below. `apps/desktop-ui/**` untouched.

## Findings answered
- **REGRESSION_BOOT_UNGUARDED_KEY (evidence audit, blocker)** — **fixed this round at cause**: `app/api/mcp_connections_router.py` gained `keys_registered(app)` (asks `app.state.settings_registry`, the `_models_health` pattern) and it guards all three edges — `health_rows()` returns `[]`, `_settings()` answers 503 `not_registered` instead of raising, and `server.py`'s lifespan only calls `mcp_connections.start()` when the catalog carries both keys. A default `create_app()` (`DEFAULT_SETTING_KEYS = ()`) now boots and serves `/healthz` exactly as before M-018.
- **M18-1 / CALLER_MANIFEST_BECOMES_SPAWN_ARGV (Critical)** — fixed at cause (earlier round); the review's anchors are gone: `connection_keys.py:19-27` (`manifest` is `VALIDATED_ONLY_FIELDS`, not writable), `mcp_connections_router.py` 404 `unknown_connection` for any id absent from the load report, `runtime.apply` builds argv from `spec_of(loaded[rid])` only, no `set_override`. Oracle `test_put_manifest_is_not_a_declaration_source` passes.
- **M18-3** — fixed: `runtime.spawn_input()` reads the global layer only and is the sole input to `start()`, PUT and DELETE; oracle `test_project_scope_cannot_resurrect_a_revoked_global_opt_in` passes.
- **F2 BOOT_APPLY_MISSING** — fixed: `McpConnectionsRuntime.start()` on both lifespan edges, now catalog-guarded; oracle `test_persisted_opt_in_resumes_on_boot` passes.
- **F3** — fixed: `/healthz` degrades only for `state=="failed"` **and** `enabled is True`; F4 — `resolve_child_ref` is `resolve_secret` only (fast path deleted); F5 — `project_reason()` maps `manifest_changed`→`opt_in_required`, `not_loaded`/`bundled`→`not_started`.
- **M18-2 (Medium)** — fixed: `policy.evaluate` binds `max_calls` to `connection:<id>` when no run is bound. **M18-4 (Low)** — fixed: `/mcp/tools/call` validates the connection id and tool name (422 `invalid_type` / `field:"tool"`) before `evaluate` and the child. **S2** — `policy._when_holds` reads `when.connection:["*"]` as "any", symmetric with the gate. **S4** — `PUT /mcp/policy` requires `if_revision`. Their closure nodes (QA-authored) are in `test_mcp_policy.py` and pass.
- **S1** — not a defect: the gate asks "may this rule make this connection reachable", the evaluator decides a concrete pair; restating L25 is `solution-designer`'s call. **S3** — the cap write retries ≤3 on a concurrent revision, and "the record's own layer" is moot because the spawn set is global-only (M18-3). **S5** — QA replaced the `or`-oracle. **C-1/C-2** — reconciled: the 58-node M-018 battery and the cross-module half are both green below.
- **Not M-018 (owner noted):** `test_f035_ac4_*ladder*` / `test_data_contract` red with `no such table: main.projects` (pre-existing, `migrations.py:366`); the 4 F-064-AC-7 desktop rows still have no declared command in `_gates.json` (`qa-engineer`).

## Files changed
This round: `app/api/mcp_connections_router.py` (catalog guard), `app/api/mcp_policy_router.py` (guard + name grammar + strict CAS), `app/api/server.py` (guarded boot edge), `app/mcp/policy.py` (budget key, wildcard `when`). Earlier rounds: `app/mcp/{runtime,connection_keys}.py`, `app/extensions/mcp/process.py`.

## Checks (all on the current tree)
- M-018 exact files: `pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` → **58 passed, 58 total**, exit 0, `run_call_00_I1J1QTFIBlNaUdCg0mKG4880`.
- The 41-node cross-module red set: `pytest tests/test/api/test_ws_bridge.py tests/test/api/test_f026_hardening.py tests/test/api/test_f026_oracle_gaps.py -q` → **18 passed**, exit 0, `run_call_00_ET_5tMGiD052OWLSAZKE3vl6872` (was 4 failed / 3 errors in the audit).
- Remaining `/healthz` callers with non-MCP catalogs: `pytest tests/test/test_settings_api.py tests/test/test_settings_registry.py tests/test/test_llm_factory.py -q` → **38 passed**, exit 0, `run_call_00_ET_8D8VFvPizdsTGL1mySIu3362`.
- `python -m ruff check app tests` → exit 0, "All checks passed"; `python scripts/check_layers.py` → exit 0, `121 file(s) scanned, imports clean`.
- Scratch (real app): 7/7 M18-2/M18-4/S2/S4; 14/14 M18-1/M18-3/F4/F-066-AC-4.
- **Publication state (blocks the gate, not the code):** the boot guard is the only uncommitted delta — `git diff --stat` over app+tests shows 3 files (+35/−2) — and `git log -1` is still `437101fdc`. The evidence-auditor has now replayed `REGRESSION_BOOT_UNGUARDED_KEY` three times because it re-runs the **committed** revision, where `runtime.start()`/`health_rows` resolve `mcp.connections` unguarded. Consent to commit the three files was given to `software-project-manager` in `msg_26012fb6a001SC3VYwEpGcH0si` (paths yielded); this seat holds no commit grant. On the current tree the audit's whole command set is **56 passed / 56**, `run_call_00_JCHsuXZsoNmCw6nJ74tj3251`.

## Data and contract changes
none — no migration, `user_version` 6, `WS_EVENT_NAMES` 8, `DEFAULT_SETTING_KEYS` `()`, record `{id,name,enabled,manifest_sha256}`. The module is inert without its catalog keys.

## Open risks
- `qa-engineer`: the desktop F-064-AC-7 rows and the `projects`-table reds are outside this module's fix; `solution-designer` may want L25 restated (S1).
- journal: "M-018 — custom MCP connections boot through `McpConnectionsRuntime.start()` and spawn only from the global record layer with the loader's own `manifest_sha256`; `reason` projects onto the closed set; child `env://` refs resolve through `resolve_secret` only; `max_calls` binds to the connection when no run is bound; boot, `/healthz` and the `/mcp` routes are inert unless `mcp.connections`/`mcp.policy` are in the catalog."
