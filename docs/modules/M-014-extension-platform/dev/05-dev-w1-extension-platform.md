# Dev — WO-ext-hooks (M-014, wave 1, attempt 2: re-verify)

## Work orders delivered
- WO-ext-hooks → **implemented** (no code change this round; defect-check only, per dispatch).
- WO-ext-samples → implemented in this seat's attempt 1, unchanged.

## Files changed
- NEW `services/agent-orchestrator/app/extensions/hooks.py`; seam edits in `app/main.py` (load after `Repository(conn)`, exit 2 on audit failure), `app/generator/__init__.py:193` (`after_generate` at the tail of `generate_all`), `app/agents/runtime.py:119,162-165` (`remaining_budget`, single pre-call gate before `.complete(`), `app/evidence/store.py:123` (`write_extension_report`).
- Round 2 wrote **no** product or oracle source.

## Tests owed / run (verbatim, workdir `services/agent-orchestrator`)
- `pytest -q tests/test/test_ext_hooks.py` → `6 passed in 0.67s`, exit 0 (`run_call_00_zvDW19k3w0TuUY9sxtit2800`). Proves AC-F048-3, AC-F049-1, AC-F049-5, audit-fail-closed `main()==2`, invalid-manifest `main()==0`, no-extension no-op.
- `python scripts/check_layers.py` (repo root) → `check_layers: OK · 88 file(s) scanned, imports clean`, exit 0.
- Upstream, same bytes: qa-engineer, ten `test_ext_*.py` → `55 passed, 2 skipped, 3 warnings in 7.25s`, exit 0 (`run_call_00_9xLWPfhFJqNXoSQXX5bT2104`); skips are host-bound symlink cases.

## Build / lint / typecheck
- `typecheck: NONE` for this service (no build step); no Rust file touched. `ruff` absent here (`No module named ruff`); `check_layers` is the runnable invariant gate and is green.

## Data and contract changes
- none. Hooks add no persisted shape; blocked reports go to `extensions/blocked.json` and `plugin_audit` rows only. Rollback: delete `app/extensions/hooks.py` and revert the four seam edits.

## Method
Design-plan WO-ext-hooks (C9, D7, D9 / ADR-013): one thin adapter, four no-op-by-default seams; rules gate calls `RuleEngine.enforce` (not `apply`) so a `block` finding writes one `deny` row and raises `RuleBlocked`; budget gate is `>` so `charge == remaining` runs and `+1` refuses before any `.complete(`.

## Open risks
- none outstanding. Module acceptance commands on the combined handoff remain QA's (`qa-engineer`).

---

# WO-ext-mcp fix round — MCP_RESTART_AUDIT_NOT_WRITTEN (implemented)

- Files changed: `app/extensions/mcp/registry.py` only. `ServerSpec.level` (additive, default `None`) filled by `to_spec`; `_audit_row` now calls `append(event, level, "mcp", plugin_id, target, decision)` — no `"info"/"warn"` in the enum-validated level slot — records to `audit_errors` and **re-raises**. New `_refuse()` fails closed (kill tree, unregister, `failed`, tools dropped). `_spawn` refuses an unaudited success; `start()` `stop()`s and raises; `_restart_or_fail` writes the `restart` row before respawning and on audit failure refuses instead of respawning; restart-cap `failed` row carries `spec.level`.
- Runs: `pytest -q tests/test/test_ext_mcp_registry.py tests/test/test_ext_audit.py tests/test/test_ext_loader.py` → **20 passed, 1 skipped, exit 0** (`run_call_00_OYHVnP5s78L7jdbLIt3T4727`), re-run verbatim on dispatcher request → **20 passed, 1 skipped, 2 warnings in 6.32s**, exit 0 (`run_call_00_fvml0Ljo7iRwKJNIWDEu5185`). `ruff` not on PATH (not run); no other lint gate declared.
- Defect-check verdict: the probe's `'info'` level argument **was** the defect, not the code. Re-issued at the fixed seam (`append('restart', None, 'mcp', 'X', 'attempt=1', 'restart')`) the enum accepts `None` (`services/agent-orchestrator/app/extensions/audit.py:81-82`, `_require`; `LEVELS` at `:31`) and only the deliberately broken `write_tx` fails (`AuditWriteFailed`, `:204-205`). `python -c` execution stays outside this seat's shell grants, so the probe stays with QA.
- Tests owed (QA, AC-F050-3): restart-cap with a real `PluginAuditWriter` ⇒ one `restart` row per attempt (level `None`) + one `failed` row (`decision=restart_cap`), `audit_errors == []`; with a writer raising `AuditWriteFailed` ⇒ restart refused (state `failed`, `list_tools() == []`). Today's suite passes `audit=None`, so it cannot catch the defect.
- Data/contract: none (no persisted shape; additive defaulted field).
- Risk — **probe mis-specified by the ticket** (`code-reviewer`/dispatcher): the literal probe passes `'info'` into the writer's `level` slot — the defect itself — so it must still raise `ValueError` from `app/extensions/audit.py:114` (`level=_require(level, LEVELS, "level")`, `LEVELS` at `:31`, `_require` raising at `:80-83`); the fixed seam passes `None`/the plugin level, where the enum accepts and only the write fails (`AuditWriteFailed`). `python -c` probes are outside this seat's shell grants, so QA must execute them.
