# M-019 wave 1 — skill packages (F-067/F-068/F-069) — rework 4

## Work orders delivered
- WO-M019-01 F-067 — implemented; a refused install is now a **422** (`_refusal`), never a 200 body; `dry_run` runs the duplicate check first (`already_installed`) and returns the frozen **`ready`** with a head+tail masked excerpt.
- WO-M019-02 F-068 — implemented; `apply_upgrade` recomputes `apply_token` and requires `source_sha256` + `staged.skill_id == skill_id`; a pin-selected copy is the effective row and is not also rejected; `_commit` sweeps `.staging-*` on **any** failure (`OSError` and `PackageRefused`) before restoring `.old-*`.
- WO-M019-03 F-069 — implemented; per-app trail: `SelectionTrail.open_store(app)` / `for_app(app)`, bounded at 500 keeping the newest; `create_app` opens this app's store, the runtime writes to the store it captured, the route reads `for_app(request.app)`.
- WO-M019-04 API — implemented; `_pin_scope` honours the requested layer and keys a project pin on a **registered project id resolved from `project_root` or `project_id`** (403 `project_root_unregistered` otherwise); the list route wraps it so an unknown id cannot 500; `pin_skill`/`unpin_skill` pass `if_revision=int(revision or 0)`, so a fresh store answers 200.
- WO-M019-05 UI — implemented; `SkillDiff` carries `source_sha256` and `applyUpgrade` sends it, Pin/Unpin are wired, Import is gated behind Review, client sends `project_root`/`scope` the router reads.

## Files changed (this rework)
`app/api/skills_router.py` (`_pin_scope`, `_refusal`, install 422 mapping, list guard), `app/skills/manage.py` (flat pin value, `if_revision` floor), `app/skills/install.py` (`PackageRefused` sweep in `_commit`). QA-owned oracle files untouched.

## Tests owed (owners: qa-engineer)
- `pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py tests/test/acceptance/test_f069_skill_selection_runtime.py -q` (cwd `services/agent-orchestrator`, no `-k`) plus the seam slice (settings registry/api, ext loader/registry/manifest/hooks, runtime, reasoning runtime) → **122 passed, 1 skipped, exit 0** (run_call_00_ET_YReKw3B6fTGJpI8CE5fV4376), including `test_ac9_pin_scope_uses_a_registered_project_id` and the refused-install contract case.
- UI `node --test apps/desktop-ui/tests/skills_settings.test.ts` → **10 passed, exit 0** (run_call_00_hL7qOrqnPaC1l6K63yLo8952).

## Gates run (this revision)
`python -m ruff check app tests` (cwd `services/agent-orchestrator`) → All checks passed, RUFF=0. `python scripts/check_layers.py` → OK 129 files, LAYERS=0. `npm run typecheck --prefix apps/desktop-ui` → `tsc --noEmit`, **TSC_EXIT=0**. `DEFAULT_SETTING_KEYS == ()` → `()` + `['skills.limits','skills.pins','skills.selection']`, PIN OK.
HTTP probes (scratch, not committed): refused install → **422 `io_error`**, unknown root → **403 `project_root_unregistered`**, list → 200 (`HTTP PROBE OK`); pin via `project_root` → **200**, stored at project A `{'SK-9': '1.0.0'}` and absent at project B `{}`, ghost root → 403 (`PIN PROBE OK`). Trail probe: distinct stores per app, 3-row ring keeps `['2','3','4']` (`TRAIL OK`, previous revision, code unchanged since).

## Data and contract changes
No schema migration; `DEFAULT_SETTING_KEYS` stays `()`. Wire contract now: project-scope pin = `{version, scope:"project", project_root}` stored as flat `{"<id>": "<version>"}` at `("project", <registered id>)`; refused mutations are 4xx (`403` only for `builtin_read_only`/`project_root_unregistered`). Rollback = revert the three files.

## Method
One resolver for pin scope, one refusal mapper for the whole router, one commit routine that sweeps its own staging for both failure types. Rejected: storing a pin against a raw path or an empty id, letting a refused report ride a 200, and `if_revision=None` against a fresh store.

## Design items left to solution-designer (code deliberately unchanged)
`skills.limits` stays one object at 8 MiB (D-2 says two keys at 10 MiB), the route stays `/skills/selection` (D-7 says `/skills/trace`), and the dry-run status stays `ready`; the strict shipped behaviour is kept so D-2/D-7 should be amended.

## Open risks
1. `qa-engineer`: no oracle drives the UI pin control end to end or the install-side junction refusal through the router (library and HTTP paths both exercised by my probes).
2. `business-analyst` R-1: operation events still ride `decision` on the six-value `plugin_audit.event` CHECK.
