---
feature-id: M-019 (F-067, F-068, F-069)
stage: engineering-code-reviewer
agent: code-reviewer
verdict: pass
last-updated: 2026-12-11
---
# M-019 code review — source c66b7307b at HEAD 0fe5b6afc

Gates I ran at HEAD 0fe5b6afc: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!"; `npm run typecheck --prefix apps/desktop-ui` → exit 0 (`tsc --noEmit`); `python scripts/check_layers.py` → exit 0, "129 file(s) scanned, imports clean". Tests are not runnable from this seat (no `test_runner`; shell grant is read-only git; `build` refuses test commands) — QA's wave-2 run and security's verdict on this delivery are cited, not reproduced.

Revision identity: `git diff --stat c66b7307b HEAD -- services apps crates` is only `test_f068_skill_scope_version.py` +176 lines of QA test code, so the production source reviewed here is c66b7307b unchanged; the worktree at HEAD differs from it only in the engine-owned `docs/intel/_meta.json` and `_run-contract.json`.

Scope: the delivery diff 331c333a3..c66b7307b — `app/skills/{__init__,loader,install,manage,selection}.py`, `app/api/{skills_router,server}.py`, `app/extensions/{loader,manifest,skills/registry}.py`, `app/agents/runtime.py`, `app/llm/factory.py`, `app/settings/registry.py`, `apps/desktop-ui/src/components/skills/**` and the four oracle/test files. Controls re-checked at this revision: audit sink `_audit_sink` (skills_router.py:42) on all six mutating verbs (259/293/314/330/354/373); apply bound to the previewed package — `source_sha256` required (manage.py:448), `staged.skill_id != skill_id` refused (457), token recomputed and compared (474-475) — with the client sending the digest (skillsClient.ts:58,157) and preview emitting it (manage.py:411,415); link refusal on create/replace/delete (skills/loader.py:167; install.py:206,373; manage.py:184); `_skill_id` (skills_router.py:51) on every id route; `DEFAULT_SETTING_KEYS==()` (settings/registry.py:340) with `SKILL_SETTING_KEYS` (346) used only by `run()` (server.py:507); `SettingsDialog.tsx` untouched; no M-014/M-015 file changed; `.staging-*`/`.old-*` swept on a failed commit (install.py:367,375,384-389).

Delta reviewed (c66b7307b): the per-app trail is wired end to end — `create_app` opens the store and hands `selection_trail`+`selection_app` to the factory (server.py:310,315,319,320; factory.py:117,127,154), `AgentRuntime` resolves `for_app(selection_app)` instead of `_current` (runtime.py:169,196-200), and `_stores` is a `WeakKeyDictionary` (selection.py:101-102) with `for_app` creating on first use (115-117); `install` maps every status outside installed/ready/already_installed to 4xx-or-500, so `rolled_back` is a 500 with the prior copy intact (skills_router.py:264-272); `_pin_scope(..., write=True)` refuses a project/workspace pin that names no registered project and derives the workspace key from the named project's `normalize_workspace_id` (skills_router.py:156-222,347,367; resolve.py:32); `_pins` catches only `UnknownSettingKey`/`ScopeError` (148) and the root lookups only a "no such table" `OperationalError` (103,182).

| label | sev | path:line | note | owner |
|---|---|---|---|---|
| caps 8 MiB vs design 10 MiB | major (non-blocking) | settings/registry.py:346-364; skills/install.py:41 | `skills.limits` defaults to 8 MiB, not D-2's `skills.install_max_bytes`=10485760; the BA recorded 10 MiB as an overturnable assumption (OD-2) and 8 MiB is the stricter, safe behaviour — a decision to record: restore the two keys, or re-baseline AC-3 + D-2 | solution-designer + BA (PM sign-off) |
| route, status and pin-shape doc drift | minor (design) | skills_router.py:380; skills/install.py:58-61; manage.py:576 | `/skills/selection` (client, router, oracle agree) vs D-7's `/skills/trace`; `status="ready"` and the flat `skills.pins` are oracle-pinned but unnamed in the frozen design — `_pin_map` (manage.py:139-146) reads both shapes, so no migration | solution-designer |
| `SelectionTrail.release()` has no caller | minor | skills/selection.py:119-125 | the `WeakKeyDictionary` is the real release; the explicit method is dead API — call it from the app shutdown path or drop it | backend-developer |
| "names no project" reuses `project_root_unregistered` | minor | skills_router.py:199-204 | a write pin with no project at all answers 403 with a code that says the root is unregistered; behaviour is correct, the message misleads | backend-developer |
| security Lows N-1..N-5 carried | minor (release note) | security/06-security-review.md | five Low findings recorded by the security review, owner backend-developer; none alters a reviewed control — carry them into the release note rather than re-opening this verdict | backend-developer |
| skills panel not yet mounted | minor (foreign owner) | components/settings/SettingsDialog.tsx:380-388 | the tab still renders the pre-M-019 placeholder; design OD-1 assigns the `<SkillsPanel/>` mount to F-072 (M-020), outside this module's write boundary | M-020 F-072 owner |

Verdict: **releasable for M-019 on source c66b7307b / HEAD 0fe5b6afc**, joined with QA's run on the same revision. No finding above blocks release; the rows are release-note recommendations.

Untested edges: no test execution from this seat; the per-app trail has no oracle that builds two live apps through `create_app` (QA's trail test exercises `for_app` directly); the caps figure awaits the designer/BA decision.
