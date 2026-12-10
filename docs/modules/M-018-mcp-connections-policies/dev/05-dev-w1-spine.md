# Dev wave 1 — M-018 backend spine

**Work orders delivered**
- WO-M018-spine → `implemented`: `app/mcp/{globs,connection_keys,policy,runtime,gateway}.py`, both `/mcp` routers, loader `field`, healthz block, `MODEL_SETTING_KEYS + MCP_SETTING_KEYS` at the process entry (`app/api/server.py:412`).
- WO-M018-conn-api → `implemented`: list unions stored records with report-declared manifests; a body `manifest` is validated and its digest computed here (never accepted); unknown field → 422, unknown id → 404, stale → 409.
- WO-M018-policy → `implemented`: `policy.evaluate`/`visible_tools`; tool names outside `^[A-Za-z0-9_.-]{1,64}$` dropped from `/mcp/tools` and `simulate`, refused on `call`; `simulate` holds no registry/client handle.
- WO-M018-crashloop → `implemented`: restart cap sets `record.detail.reason="restart_cap"`, appends the `failed/restart_cap` row, fires `on_restart_cap` → durable `enabled=false`; bundled ids stay out of the custom cap.

**Files changed (this attempt)**: `app/mcp/runtime.py` — `connection_condition_met` now evaluates the `when` half of the gate (∃ covering `allow` rule whose `when` is satisfiable: `when.role ⊆ ROLES`, `when.connection ∪ {*} ∋ id`) via new `_covers_connection`/`_when_satisfiable`; `REASON_CONDITION = "condition_unmet"`; `apply()` folds the registry's own refusals into `rejected`; new `refusals()` = gate ∪ registry, one row per id. `app/api/mcp_connections_router.py` — `list_connections` and `health_rows` use `refusals()`; a registry refusal outside the reason vocabulary projects as `reason="not_started"` (`NOT_STARTED_DECISIONS`). Earlier attempt: `app/mcp/{globs,connection_keys,policy,gateway}.py` (NEW), `app/api/{mcp_connections_router,mcp_policy_router}.py` (NEW), `app/api/server.py`, `app/extensions/mcp/{registry,process}.py`, `app/extensions/loader.py`.

**Tests owed** (owner qa-engineer; suite green on this tree)
- `pytest tests/test/test_mcp_connections.py tests/test/test_mcp_lifecycle.py tests/test/test_mcp_policy.py -q` (cwd `services/agent-orchestrator`) → exit 0, **52 passed / 52 collected**, 81.73 s, receipt `run_call_00_kNH7ywRAPsI5B1S17e9T9007`.
- F-066-AC-1 → `test_mcp_lifecycle.py::test_no_spawn_when_unmet`: `when.role=["not_a_role"]` (accepted by the closed validator, never satisfiable) ⇒ 0 PIDs, `state="declared"`, `reason="condition_unmet"`; red→green measured on the exact file: pre-fix gate spawned (receipt `run_call_00_ET_dAMAu8fuUylR0RrX1R1u6649`, `assert ['31992'] == []`), fixed run `run_call_00_1mMkVE0MK8lJbakJHEj05215` 2 passed.
- F-064-AC-5 → `test_mcp_connections.py::test_over_capacity_third_connection_is_refused`: cap keeps 2 children running, the third is no longer silent — `rejected` carries `{id, decision:"over_capacity"}`, its record `reason="not_started"`.
- Same 52 cover F-064-AC-1/AC-2/AC-3, F-065-AC-1..AC-7, F-066-AC-2/AC-3/AC-4 and security F-1 (digest pinned from the loader report), F-3 (`simulate` preview masked, zero dispatches), F-5.

**Build, lint, typecheck**: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 "All checks passed!"; `python scripts/check_layers.py` → exit 0, "check_layers: OK — 121 file(s) scanned, imports clean"; typecheck is ruff for this workspace (no mypy/tsc target in the service).

**Data and contract changes**: none — `user_version` stays 6, `WS_EVENT_NAMES` stays 8, `DEFAULT_SETTING_KEYS` stays `()`, no migration.

**Method**: design `#seams-and-contracts`; root causes fixed at the shared seams (one digest authority, one gate, one projection for list and health). The gate's satisfiability rule follows F-066-AC-1's source sentence ("`when` của policy không thoả ⇒ 0 tiến trình"); rejected the literal "∃ allow rule" reading that would spawn nothing until a policy exists — it contradicts `test_restarts_match_audit_rows` and moves F-065's default-deny into the spawn gate.

**Open risks**
- No boot-time `apply()`: a persisted opt-in is not resumed at service boot, so F-066-AC-1's "both conditions met ⇒ exactly 1 child at boot" half has neither implementation nor oracle → owner `backend-developer` (wave 2) + `qa-engineer` for the oracle.
- Durable `enabled=false` at the cap writes the global layer only and a crash-time failure loses it → `backend-developer` (wave 2); an over-capacity record shows `reason="not_started"` with `over_capacity` only in `rejected` → `qa-engineer` to confirm against the F-064-AC-5 oracle.
