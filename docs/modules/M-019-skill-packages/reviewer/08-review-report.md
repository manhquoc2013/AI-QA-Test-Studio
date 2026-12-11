---
feature-id: M-019 (F-067, F-068, F-069)
stage: engineering-code-reviewer
agent: code-reviewer
verdict: pass
last-updated: 2026-12-11
---
# M-019 code review — delivery 1f72e5970 (+ docs df914a69e)

**Verdict: releasable — no blocking findings.**

Gates I ran on the delivery revision: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!"; `npm run typecheck --prefix apps/desktop-ui` → exit 0 (`tsc --noEmit`); `python scripts/check_layers.py` → exit 0, "129 file(s) scanned, imports clean". Tests are not runnable from this seat (no `test_runner`; shell grant is read-only git; `build` refuses test commands) — QA's red-free run on 1f72e5970 (36/36 pytest, 10/10 `node --test`) and security's releasable verdict are cited, not reproduced. `git diff 1f72e5970 df914a69e -- services apps crates` is empty for production code; the docs commit only adds QA's cross-project pin assertion to `test_f068`.

Scope: the whole delivery diff 331c333a3..1f72e5970 — `app/skills/{__init__,loader,install,manage,selection}.py`, `app/api/{skills_router,server}.py`, `app/extensions/{loader,manifest,skills/registry}.py`, `app/agents/runtime.py`, `app/settings/registry.py`, `apps/desktop-ui/src/components/skills/**`, and the four oracle/test files. Verified intact: `DEFAULT_SETTING_KEYS == ()` (settings/registry.py:340), no schema migration, `SkillRegistry.prepare` unchanged and still raising (extensions/skills/registry.py:176-240), `SettingsDialog.tsx` untouched by this module, no subprocess/eval/import of package content, every `/skills` route behind `_require_settings_token` (api/server.py:341), and no write root taken from a request body (skills_router.py:152,169,192,214,231 all `_default_root(request)`).

Closed blockers (evidence): audit sink passed on all six mutating verbs (`skills_router.py:42`, 173/196/217/233/256/273) against the real writer signature (`app/extensions/audit.py:96-110`); apply bound to digest+token+skill_id (`manage.py:444-460`) and the client now sends `source_sha256` (`skillsClient.ts:57,157`); write-root/link refusal on create, replace and delete (`install.py:205-206,364`, `skills/loader.py:167`) plus `_skill_id` rejecting `%2E%2E`; AC-17 route fed by `app.state.skill_trail` (`server.py:340`); pin layer resolved from a registered project (`skills_router.py:142-181`) with 403 for an unknown root, proven cross-project by `test_ac9_pin_scope_uses_a_registered_project_id`; fresh-store `if_revision` (`manage.py:582,604,613`); refused install mapped to 422/403 (`skills_router.py:225-227,65-80`); `.staging-*` and `.old-*` swept on a failed commit (`install.py:384-400`, oracle `test_ac5_staging_and_old_trees_are_swept_when_a_commit_fails`).

| label | sev | path:line | note | owner |
|---|---|---|---|---|
| trail seam not passed by the factory | major (non-blocking) | app/llm/factory.py:143-145; agents/runtime.py:191,195,325; skills/selection.py:98,107 | A runtime falls back to `current_trail()` and pins that store, so with two apps in one process A's rows land in B's store; not reachable as shipped (one `create_app()` per process, server.py:495-502), but latent for any multi-app host and a test-order hazard. `_stores` never releases a closed app. | backend-developer (next wave) |
| caps 8 MiB vs design 10 MiB | major (non-blocking) | settings/registry.py:346-364; skills/install.py:41 | `skills.limits` defaults to 8 MiB, not D-2's `skills.install_max_bytes`=10485760; the BA recorded 10 MiB as an overturnable assumption (OD-2) and 8 MiB is the stricter, safe behaviour − a decision to record: restore the two keys, or re-baseline AC-3 + D-2. | solution-designer + BA (PM sign-off) |
| route `/skills/selection` vs design `/skills/trace` | minor | skills_router.py:333 | client, router and oracle agree; design D-7 is the only outlier. | solution-designer (D-7) |
| `rolled_back` install still answers 200 | minor | skills_router.py:225 | only `refused` is mapped to 4xx, so a fully rolled-back install returns success to the panel; extend the same guard. | backend-developer |
| `_pin_scope` masks a DB fault as 403 | minor | skills_router.py:157-160 | `except Exception: rows = []` is fail-closed but reports "unregistered" for a database error. | backend-developer |
| project pin with no project falls to `global` | minor | skills_router.py:177-180 | design D-4 says `workspace` for that case. | backend-developer + designer |
| `status="ready"` and flat `skills.pins` not in the frozen docs | minor (doc) | skills/install.py:58-61; manage.py:576; design D-4/D-7 | both are oracle-pinned (`test_ac1_dry_run_reports_already_installed_and_the_frozen_ready_status`, `test_ac9…`); `_pin_map` (manage.py:139-146) reads flat and nested, so no migration is needed — the design lines must be updated. | solution-designer |
| skills panel not yet mounted | minor (foreign owner) | components/settings/SettingsDialog.tsx:380-388 | the tab still renders the pre-M-019 placeholder; design OD-1 assigns the `<SkillsPanel/>` mount to F-072 (M-020), outside this module's write boundary. | M-020 F-072 owner |

Verdict: **releasable for M-019 on 1f72e5970**, joined with QA's green run on the same revision. The rows above are release-note recommendations for the next wave, not release gates.

Untested edges: no test execution from this seat; the trail's multi-app behaviour has no oracle beyond the `_current` pointer; the caps figure awaits the designer/BA decision.
