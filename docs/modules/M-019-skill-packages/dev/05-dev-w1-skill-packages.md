# M-019 wave 1 — skill packages (F-067/F-068/F-069) — rework 5

## Work orders delivered
- WO-M019-01 F-067 — implemented; install is a 200 only for `installed|ready|already_installed`, `refused` is 4xx and `rolled_back` (or any unnamed status) is a **500**, never a success body.
- WO-M019-02 F-068 — implemented; `_registered_roots`/`_pin_scope` catch only `sqlite3.OperationalError("no such table")`, so a locked/corrupt store surfaces instead of answering 403.
- WO-M019-03 F-069 — implemented; **trail seam**: `create_app` opens `app.state.skill_trail` before the factory and passes `selection_trail`+`selection_app`; `LLMFactory` forwards both; `AgentRuntime` resolves `for_app(app)`, never `_current`; `_stores` is a `WeakKeyDictionary` (released with its app) with an explicit `release(app)`.
- WO-M019-04 API — implemented; per D-4 a project-layer *write* with no project is refused 403 instead of widening the pin to `global`, `scope=workspace` keys the named project's workspace path (was an uncaught 500), and `_pins` catches only `UnknownSettingKey|ScopeError` so a fault cannot silently drop every pin.
- WO-M019-05 UI — unchanged; `rolled_back` already labelled (`skillsSettings.ts:59`), so the new 500 renders its code.

## Files changed
`app/api/skills_router.py`, `app/skills/selection.py`, `app/agents/runtime.py`, `app/llm/factory.py`, `app/api/server.py`; QA-owned oracles untouched.

## Tests owed (owner: qa-engineer)
- `pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py tests/test/acceptance/test_f069_skill_selection_runtime.py -q` → **45 passed** (run_call_00_ScOJ7OGfyRUBLbLzIagi8178).
- Seam slice (`test_llm_factory`, `test_agent_runtime_contracts`, `test_ext_{skill_registry,loader,manifest,hooks}`, `test_settings_{registry,api}`, `test_reasoning_runtime`, `test_model_{bindings,providers,connection_test}`) → **130 passed, 1 skipped** (run_call_00_WX9s33yIzpsvvjiSPtGa2573).
- Owed, no oracle today: two apps read only their own `/skills/selection`; `rolled_back` ≠ 200; project pin with no project ≠ global write; pin-store fault ≠ "no pins".

## Build, lint, typecheck
`ruff check app tests` All checks passed; `scripts/check_layers.py` OK 129 files; `npm run typecheck` `tsc --noEmit` exit 0; `node --test apps/desktop-ui/tests/skills_settings.test.ts` 10 passed (run_call_00_1HwY0kuxkSALlnSJZGcn7792).
Scratch probe `PROBE OK`: app A's runtime built *after* app B booted writes A's store and `GET /skills/selection` returns it; `release` drops it; `rolled_back` → 500 `io_error`; malformed-DB lookup → 500; `_pin_scope` read `("global","")`, write refused, `("project","P-1")`, `("workspace", <path>)`.

## Data and contract changes
No migration; `DEFAULT_SETTING_KEYS` stays `()`. Install 500 carries `{code, offending_entry, detail}`; a project pin with no project is 403. Rollback = revert the five files.

## Method
Rejected: `_current` capture, blanket `except Exception`, widening a pin to `global`. Caps 8 MiB/one key vs D-2's two at 10 MiB, `/skills/selection` vs D-7 `trace`, `ready` and flat `skills.pins` stay as shipped — oracles pin them (`test_f068:985,993`, F-067 AC-1, `manage._pin_map`) and the plan contradicts itself (D-2 vs WO-04's "three keys") → `solution-designer`+`business-analyst` amend D-2/D-7; 8 MiB is the stricter side.

## Open risks
1. `qa-engineer`: the four behaviours above have no oracle; my probe is their only evidence.
2. Panel not mounted — OD-1 gives that to F-072 (`M-020`), not this order.
