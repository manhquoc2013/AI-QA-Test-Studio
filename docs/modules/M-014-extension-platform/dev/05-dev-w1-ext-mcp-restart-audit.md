# Dev wave 1 — WO-ext-mcp fix round (MCP_RESTART_AUDIT_NOT_WRITTEN)

## Work orders delivered
- WO-ext-mcp (fix round, reviewer blocking finding) → **implemented** (`registry.py` only).

## Files changed
- `services/agent-orchestrator/app/extensions/mcp/registry.py`
  - `ServerSpec.level: Optional[str] = None`, filled by `to_spec` from `source["level"]` (absent in manifest dicts ⇒ `None` = the writer's neutral value).
  - `_audit_row(event, plugin_id, target, decision, level=None)` now calls `append(event, level, "mcp", plugin_id, target, decision)`: no state word (`"info"`/`"warn"`) in the enum-validated `level` slot, event stays in the event slot. A failure is recorded in `audit_errors` **and re-raised** — no longer swallowed.
  - New `_refuse(spec, client, reason)`: fail closed (kill tree, unregister client, `failed`, pid/started cleared, tools dropped, `loaded[id].reason`).
  - `_spawn`: unaudited successful spawn ⇒ `_refuse(..., "audit_failed")` + raise; `start()` stops on such a raise, and the end-of-start `loaded` row failure also `stop()`s then raises.
  - `_restart_or_fail`: audit the `restart` row **before** the respawn (still `append`, never `append_once` ⇒ always appended, one row per attempt); an audit failure ⇒ `_refuse(..., "audit_failed")`, no respawn. Restart-cap `failed` row carries `spec.level`; a failure there leaves the already-`failed` state (never respawns).

## Tests owed (QA, not run as code here)
- `pytest -q tests/test/test_ext_mcp_registry.py` (workdir `services/agent-orchestrator`) — AC-F050-3: restart-cap run with a **real** `PluginAuditWriter` must persist exactly one `restart` row per attempt (level `None`, event `restart`) plus one `failed` row (`decision=restart_cap`), and `audit_errors == []`; with a writer that raises `AuditWriteFailed`, the restart must be refused (state `failed`, tools `[]`, no extra spawn in the ledger). Today's suite builds `McpRegistry(audit=None)` only, so it cannot catch the original defect.
- Verbatim reviewer probe (owed — see open risks): `from services/agent-orchestrator`, `python -c "from app.extensions.audit import PluginAuditWriter; PluginAuditWriter(lambda fn: fn(None)).append('restart','info','mcp','X','attempt=1','restart')"`.

## Checks I ran
- `pytest -q tests/test/test_ext_mcp_registry.py tests/test/test_ext_audit.py tests/test/test_ext_loader.py` → **20 passed, 1 skipped, exit 0** (`run_call_00_OYHVnP5s78L7jdbLIt3T4727`); skip is the host-bound symlink case. Verbatim re-run on dispatcher request: `20 passed, 1 skipped, 2 warnings in 6.32s`, exit 0 (`run_call_00_fvml0Ljo7iRwKJNIWDEu5185`).
- Defect-check: the probe's `'info'` level argument was the defect, not the code. At the fixed seam the level is `None`/`spec.level`, accepted by `services/agent-orchestrator/app/extensions/audit.py:81-82` (`_require`, `LEVELS` at `:31`); only the broken `write_tx` fails, as `AuditWriteFailed` (`:204-205`).
- `ruff check app/extensions/mcp/registry.py` → not run: `ruff` is not on PATH in this environment (no venv installed); no other lint gate is declared for this package.

## Data and contract changes
none (no persisted schema, no public signature removed; `ServerSpec.level` is an additive defaulted field).

## Method
Reviewer's required correction, taken literally: real level or `None`; `AuditWriteFailed` refuses the restart; restart/failed always append. Rejected: extending `LEVELS`/relaxing `_require` in `audit.py` (out of scope, and it would hide the same defect class).

## Open risks
- **Probe is mis-specified by the ticket, owner `code-reviewer`/dispatcher**: the literal probe calls `PluginAuditWriter.append` directly with `'info'` in the `level` slot — the exact defect under repair — so it must still raise `ValueError` at `app/extensions/audit.py:114` (`_require` at `:80-83`, `LEVELS` at `:31`) after any in-scope fix; satisfying it would require loosening the writer's closed enum, which the same work order forbids ("do not touch other product code"). The fixed seam (`McpRegistry._audit_row`, probe 3 in the ticket's intent) passes `None`/the plugin level and no longer raises. QA should run the enum-accepting variant (`append('restart', None, 'mcp', 'X', 'attempt=1', 'restart')` ⇒ `AuditWriteFailed`, not `ValueError`) plus the restart-row test above.
- I could not execute any `python -c` probe: this seat's shell grants refuse it (policy block). The probe evidence must come from QA/verifier.
- Untested-by-suite restart-audit row remains QA-owned (`services/agent-orchestrator/tests/test/test_ext_mcp_registry.py`).
