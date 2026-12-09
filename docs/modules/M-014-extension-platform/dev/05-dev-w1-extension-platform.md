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
