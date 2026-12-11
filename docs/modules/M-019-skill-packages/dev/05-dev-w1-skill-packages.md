# M-019 wave 1 — skill packages (F-067/F-068/F-069) — rework 3

## Work orders delivered
- WO-M019-01 F-067 — implemented; `dry_run` now runs the duplicate check first (identical content → `already_installed`) and returns the frozen status **`ready`**, with a head+tail masked excerpt (`first 200 … last 200`) so a padded instruction cannot hide.
- WO-M019-02 F-068 — implemented; the pin winner is no longer also listed in `rejected` (only the copies it displaced are), and `_commit` sweeps every `.staging-*` tree on an OSError before restoring `.old-*`.
- WO-M019-03 F-069 — implemented; the trail is **per app**: `SelectionTrail` keeps one store per app (`open_store(app)` / `for_app(app)`, bounded at 500, newest kept), `create_app` opens this app's store on the stable `PROCESS_TRAIL` handle, and the runtime writes to the store it captured at construction — app B can neither read nor clear app A's rows, and `GET /skills/selection` reads `for_app(request.app)` only.
- WO-M019-04 API — implemented; pin/unpin resolve their layer through a registered project **id** (`_pin_scope`, 403 `project_root_unregistered`) exactly like the inventory read, never a raw path; reads still anchor on resolved roots.
- WO-M019-05 UI — implemented; `SkillDiff` carries `source_sha256` and `applyUpgrade` sends it (apply is no longer always 422), the panel has wired Pin/Unpin controls that render the current pin, and Import stays gated behind the Review consent block.

## Files changed (this rework)
`apps/desktop-ui/src/components/skills/{skillsClient.ts,SkillsSection.tsx}`, `app/skills/{install.py,manage.py,selection.py}`, `app/agents/runtime.py`, `app/api/{skills_router.py,server.py}`. QA-owned oracle files untouched.

## Tests owed (owners: qa-engineer)
- `pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py tests/test/acceptance/test_f069_skill_selection_runtime.py -q` (cwd `services/agent-orchestrator`, no `-k`) plus the seam slice (settings registry/api, ext loader/registry/manifest/hooks, runtime, reasoning runtime) → **115 passed, 1 skipped, exit 0** (run_call_00_ET_3sCDwVosQeLVzTbyXduU8501, after the per-app trail change).
- Trail isolation proved directly (simplified scratch script, not committed): two stores never alias, one app's rows are invisible to the other, and a 3-row ring keeps `['2','3','4']` after five appends → `TRAIL OK`, plus two `create_app` instances report distinct `for_app` lists.
- UI `node --test apps/desktop-ui/tests/skills_settings.test.ts` → **9 passed, exit 0** (run_call_00_vzGSwiWPfYTZPdy8KIwl7107) — includes the exact apply-body assertion for `source_sha256`.

## Gates run
`python -m ruff check app tests` (cwd `services/agent-orchestrator`) → All checks passed, exit 0. `python scripts/check_layers.py` → OK 129 files, LAYERS_EXIT=0. Typecheck on this revision: `npm run typecheck --prefix apps/desktop-ui` never left the host-memory admission queue (cancelled after 536 s, zero output — environment, not code), so the same compiler was run directly: `node node_modules/typescript/bin/tsc --noEmit` in `apps/desktop-ui` → **TSC_EXIT=0** (290 s). `DEFAULT_SETTING_KEYS == ()` pin re-run → `()` and `['skills.limits','skills.pins','skills.selection']`, PIN OK.
A repo-root `ruff --config …` invocation also lints foreign-dirty M-017 test files (`test_f047_evidence_v2.py`, `test_generator_api_test.py`) that this module never touched and that the declared in-service command excludes; not fixed here.

## Data and contract changes
No schema migration. Additive: `SkillDiff.source_sha256` (client), `_pin_scope`, `SelectionTrail.max_entries`, `fresh_trail`, `install_package(dry_run=)` with statuses `installed|already_installed|ready|refused`, head+tail `_excerpt`. Rollback = revert these files. `DEFAULT_SETTING_KEYS` stays `()`; `SKILL_SETTING_KEYS` is passed only by the shipped `run()` boot (and by tests that ask for it).

## Method
Review deltas applied at the shared cause: one resolver for pin scope, one bounded trail owned by the app, one commit routine that both refuses links and sweeps its own staging. Rejected: a per-request raw-path scope id (N-2), a client-side digest default (server must stay authoritative), truncating only the head.

## Design items left for solution-designer (code deliberately unchanged)
The shipped contract keeps the **stricter** behaviour the oracles bind: `/skills/selection` stays the route name (D-7 says `/skills/trace`) and the caps stay one `skills.limits` object defaulting to **8 MiB** (D-2 names two keys at 10 MiB) — D-2/D-7 should be amended to match, not the code.

## Open risks
1. `qa-engineer`: no oracle yet asserts the UI pin control end-to-end or the install-side junction refusal through the router (both implemented; the library-level `_commit` case is covered).
2. `business-analyst` R-1: operation events still ride `decision` on the six-value `plugin_audit.event` CHECK.
