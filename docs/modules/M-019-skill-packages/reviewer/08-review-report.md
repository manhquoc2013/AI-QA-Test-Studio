---
feature-id: M-019 (F-067, F-068, F-069)
stage: engineering-code-reviewer
agent: code-reviewer
verdict: pass
last-updated: 2026-12-11
---
# M-019 code review — delivery 1f72e5970 (HEAD 68bc95b95)

**Verdict: releasable — no blocking findings.**

Gates I ran at HEAD: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!"; `npm run typecheck --prefix apps/desktop-ui` → exit 0 (`tsc --noEmit`); `python scripts/check_layers.py` → exit 0, "129 file(s) scanned, imports clean". Tests are not runnable from this seat (no `test_runner`; shell grant is read-only git; `build` refuses test commands) — QA wave 2's 36/36 pytest + 10/10 `node --test` on this revision and security's releasable verdict are cited, not reproduced.

Scope: delivery diff 331c333a3..68bc95b95 — `app/skills/{__init__,loader,install,manage,selection}.py`, `app/api/{skills_router,server}.py`, `app/extensions/{loader,manifest,skills/registry}.py`, `app/agents/runtime.py`, `app/settings/registry.py`, `apps/desktop-ui/src/components/skills/**`, the four oracle/test files. `git diff 1f72e5970 68bc95b95 -- services apps crates` shows only QA's +19-line cross-project pin assertion in `test_f068`, so the review applies to source 1f72e5970 unchanged.

Controls verified in the code (not taken from the prior report): audit sink `_audit_sink` (skills_router.py:42) passed on all six mutating verbs — install 220, preview 246, apply 267, uninstall 283, pin 307, unpin 326; apply bound to the previewed package — `source_sha256` required (manage.py:448), `staged.skill_id != skill_id` refused (457), token recomputed and compared (474-475) — and the client sends the digest (skillsClient.ts:58,157), which preview emits (manage.py:411,415); link refusal on create/replace/delete via `refuse_linked_components` (skills/loader.py:167) at install.py:206 and per target at 373, and for uninstall/preview/apply at manage.py:184; `_skill_id` (skills_router.py:48) applied on every id route (236,258,279,298,318); `DEFAULT_SETTING_KEYS==()` (settings/registry.py:340) with `SKILL_SETTING_KEYS` (346) imported at server.py:65 and used only by the shipped `run()` (501); `git diff --stat 331c333a3 68bc95b95` over `apps/desktop-ui/src/components/settings` and over `app/extensions`+`app/settings` is empty — SettingsDialog.tsx untouched, no M-014/M-015 seam widened; staging sweep at install.py:367,375,384-389 (`except (OSError, PackageRefused)`, rmtree each recorded tree, restore `.old-*`, re-raise the caller's reason).

| label | sev | path:line | note | owner |
|---|---|---|---|---|
| trail seam not passed by the factory | major (non-blocking) | app/llm/factory.py:143-145; agents/runtime.py:191,195,325; skills/selection.py:98,107 | a runtime falls back to `current_trail()` and pins that store, so with two apps in one process A's rows land in B's; not reachable as shipped (one `create_app()` per process, server.py:495-502), and `_stores` never releases a closed app | backend-developer (next wave) |
| caps 8 MiB vs design 10 MiB | major (non-blocking) | settings/registry.py:346-364; skills/install.py:41 | `skills.limits` defaults to 8 MiB, not D-2's `skills.install_max_bytes`=10485760; the BA recorded 10 MiB as an overturnable assumption (OD-2) and 8 MiB is the stricter, safe behaviour — a decision to record: restore the two keys, or re-baseline AC-3 + D-2 | solution-designer + BA (PM sign-off) |
| route, status and pin-shape doc drift | minor (design) | skills_router.py:333; skills/install.py:58-61; manage.py:576 | `/skills/selection` (client, router, oracle agree) vs D-7's `/skills/trace`; `status="ready"` and the flat `skills.pins` are oracle-pinned but unnamed in the frozen design — `_pin_map` (manage.py:139-146) reads both shapes, so no migration | solution-designer |
| `rolled_back` install answers 200; `_pin_scope` masks a DB fault; project pin with no project → `global` | minor | skills_router.py:225 (only `refused` mapped); 157-160 (`except Exception: rows = []`); 177-180 (D-4 says `workspace`) | three small behaviour gaps, each fail-safe and none reachable on a normal path | backend-developer |
| skills panel not yet mounted | minor (foreign owner) | components/settings/SettingsDialog.tsx:380-388 | the tab still renders the pre-M-019 placeholder; design OD-1 assigns the `<SkillsPanel/>` mount to F-072 (M-020), outside this module's write boundary | M-020 F-072 owner |

Verdict: **releasable for M-019 on 1f72e5970 / HEAD 68bc95b95**, joined with QA's green run on the same revision. The rows above are release-note recommendations, not release gates.

Untested edges: no test execution from this seat; the trail's multi-app behaviour has no oracle beyond the `_current` pointer; the caps figure awaits the designer/BA decision.
