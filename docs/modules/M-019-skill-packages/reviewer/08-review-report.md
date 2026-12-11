---
feature-id: M-019 (F-067, F-068, F-069)
stage: engineering-code-reviewer
agent: code-reviewer
verdict: pass
last-updated: 2026-12-11
---
# M-019 code review — candidate c66b7307b (delivery 1f72e5970 + per-app trail delta)

Gates I ran at HEAD c66b7307b: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!"; `npm run typecheck --prefix apps/desktop-ui` → exit 0 (`tsc --noEmit`); `python scripts/check_layers.py` → exit 0, "129 file(s) scanned, imports clean". Tests are not runnable from this seat (no `test_runner`; shell grant is read-only git; `build` refuses test commands) — QA's wave-2 run and security's verdict on this delivery are cited, not reproduced.

Scope: `git diff --stat 1f72e5970 c66b7307b` touches only `app/api/{skills_router,server}.py`, `app/agents/runtime.py`, `app/skills/selection.py`, `app/llm/factory.py` (plus docs); `git diff --stat 1f72e5970 c66b7307b` over `app/extensions`, `app/settings`, `components/settings`, `skills/{install,manage,loader}.py` is empty, so every control verified on 1f72e5970 still holds at its line: audit sink `_audit_sink` (skills_router.py:42) on all six mutating verbs (259/293/314/330/354/373); apply bound to the previewed package — `source_sha256` required (manage.py:448), `staged.skill_id != skill_id` refused (457), token recomputed/compared (474-475) — with the client sending the digest (skillsClient.ts:58,157) and preview emitting it (manage.py:411,415); link refusal on create/replace/delete (skills/loader.py:167; install.py:206,373; manage.py:184); `_skill_id` (skills_router.py:51) on every id route; `DEFAULT_SETTING_KEYS==()` (settings/registry.py:340) with `SKILL_SETTING_KEYS` (346) used only by `run()` (server.py:507); SettingsDialog.tsx untouched; no M-014/M-015 file changed.

Delta reviewed (c66b7307b): the per-app trail is now wired end to end — `create_app` opens the store before the factory and hands over `selection_trail`+`selection_app` (server.py:315-321), `LLMFactory.__init__`/`runtime_for` carry it (factory.py:117,127,154) and `AgentRuntime` resolves `for_app(selection_app)` instead of `_current` (runtime.py:169,196-200), with `_stores` a `WeakKeyDictionary` keyed by the app (selection.py:101-102) and `for_app` creating on first use (115-117) — so two apps in one process no longer share rows and a closed app's rows are collectable. `install` maps every non-`installed/ready/already_installed` status to 4xx-or-500 (skills_router.py:264-272), so a `rolled_back` transaction is a 500 with the prior copy intact. `_pin_scope(..., write=True)` (156-222, 347, 367) refuses a project/workspace pin that names no registered project instead of widening it to global, and derives the workspace layer from the named project's `normalize_workspace_id` (resolve.py:32); `_pins` now catches only `UnknownSettingKey`/`ScopeError` (144-153) and `_registered_roots` only a "no such table" `OperationalError` (96-108), so a storage fault fails loud instead of becoming an empty pin map or a false 403.

| label | sev | path:line | note | owner |
|---|---|---|---|---|
| caps 8 MiB vs design 10 MiB | major (non-blocking) | settings/registry.py:346-364; skills/install.py:41 | `skills.limits` defaults to 8 MiB, not D-2's `skills.install_max_bytes`=10485760; the BA recorded 10 MiB as an overturnable assumption (OD-2) and 8 MiB is the stricter, safe behaviour — a decision to record: restore the two keys, or re-baseline AC-3 + D-2 | solution-designer + BA (PM sign-off) |
| route, status and pin-shape doc drift | minor (design) | skills_router.py:380; skills/install.py:58-61; manage.py:576 | `/skills/selection` (client, router, oracle agree) vs D-7's `/skills/trace`; `status="ready"` and the flat `skills.pins` are oracle-pinned but unnamed in the frozen design — `_pin_map` (manage.py:139-146) reads both shapes, so no migration | solution-designer |
| `SelectionTrail.release()` has no caller | minor | skills/selection.py:119-125 | the `WeakKeyDictionary` is the real release; the explicit method is dead API — call it from the app shutdown path or drop it | backend-developer |
| "names no project" reuses `project_root_unregistered` | minor | skills_router.py:199-204 | a write pin with no project at all answers 403 with a code that says the root is unregistered; behaviour is correct, the message misleads | backend-developer |
| skills panel not yet mounted | minor (foreign owner) | components/settings/SettingsDialog.tsx:380-388 | the tab still renders the pre-M-019 placeholder; design OD-1 assigns the `<SkillsPanel/>` mount to F-072 (M-020), outside this module's write boundary | M-020 F-072 owner |

Verdict: **releasable for M-019 on c66b7307b** (source 1f72e5970 + this delta), joined with QA's run on the same revision. No finding above blocks release; the rows are release-note recommendations.

Untested edges: no test execution from this seat; the new per-app trail has no oracle that builds two live apps through `create_app` (QA's trail test exercises `for_app` directly); the caps figure awaits the designer/BA decision.
