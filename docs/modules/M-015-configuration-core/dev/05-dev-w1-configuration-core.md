# dev wave 1 — M-015 configuration core
## Work orders delivered
`WO-settings-registry` / `WO-settings-resolve` / `WO-settings-api` → **implemented** (F-054/055/056-AC-1..7 + BR-F056-7), plus the code-review blocker **fixed**: `AC_VIOLATION` — an unregistered-key PUT opened a write transaction before refusing.
## Files changed this round
`app/settings/store.py`: `put()` and `delete()` now resolve `self._catalog.get(key)` **before** `write_tx`, so the refusal precedes `BEGIN IMMEDIATE`; the in-transaction lookup stays the authority (the catalog is immutable at runtime, so the pre-check cannot go stale). `app/settings/resolve.py`: a workspace path that normalizes to `""` (e.g. `/`) now raises `ScopeError("invalid_scope_id")` instead of reaching the v6 `scope_id=''` CHECK as a 500 — the reviewer's `note:`, judged cheap and in scope. `migrations.py` untouched: the CHECK is correct, the guard belongs in `check_scope`. Earlier wave: `app/api/{settings_router,server,events}.py`, `app/storage/migrations.py`, the two §5-granted foreign-test adaptations.
## Receipts — verbatim
1. Trace probe (session scratch `probe_no_tx_on_unknown_key.py`, not in the repo):
   `PUT /settings/svc.absent -> 422 unknown_key` / `statements before the 422: []` / `PUT /settings/svc.grad -> 200 | first statement: ['BEGIN IMMEDIATE']` / `PUT workspace '/' -> 422 invalid_scope_id` / `PROBE OK: no statement before the unknown_key 422; control still begins a transaction`. The control line proves the empty list is not vacuous.
2. `cd services/agent-orchestrator && python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q` → `35 passed in 2.42s`, **exit 0** (run_call_00_SPNp7XpJ…; 35 = QA's 32 + the three wave-2 oracles, all green against this fix).
3. `python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py` → `All checks passed!`, **exit 0**. Standing gate: `python scripts/check_layers.py` → `OK — 103 file(s) scanned, imports clean`, exit 0.
## Data and contract changes
None this round: no schema line, route shape, status code or payload moved. The 422 `unknown_key` body, its message, the absent row, the absent audit entry and the absent event are all unchanged — only the transaction no longer opens. Rollback: revert the three hunks; nothing persisted depends on them.
## Method
Design plan §3/§5 rev 4 (OD-1..OD-3, TM-1..TM-6). No `NOVEL`. The fix keeps the fail-fast registry guarantee at the earliest seam that can carry it — the store entry point — rather than duplicating the lookup in the router, so any future caller inherits it.
## Open risks
- **F2 owner-hold (§7)**: `apps/desktop-ui/src/types/sop.ts` still lists 7 event names; executing owner `M-020 workbench-ux`, release gate `software-project-manager`.
- **security F-1 (Low, open)**: `store.py` audit masking is keyed to the current catalog, so a `$secret` row whose key left the registry would return its locator; owner `backend-developer`, next wave — outside this work order's "nothing else".
- assumption unchanged: `DEFAULT_SETTING_KEYS = ()` (OD-3); `actor="local:operator"` from the store default, never the router (TM-6).
