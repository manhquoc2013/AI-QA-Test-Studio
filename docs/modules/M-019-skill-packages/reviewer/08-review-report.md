---
feature-id: M-019 (F-067, F-068, F-069)
stage: engineering-code-reviewer
agent: code-reviewer
verdict: changes-requested
last-updated: 2026-12-11
---
# M-019 code review — revision 331c333a3

Gates: `python -m ruff check app tests` exit 0 ("All checks passed"); `npm run typecheck --prefix apps/desktop-ui` exit 0 (tsc --noEmit); `python scripts/check_layers.py` exit 0 ("129 file(s) scanned, imports clean"). NOT run: the 3 pytest oracles and `node --test tests/skills_settings.test.ts` — no test capability in this seat (bash grant is read-only git, build refuses tests, no test_runner); dev receipts (11/8/9/6 passed) are cited, not reproduced.

Scope: all 31 changed paths of 331c333a3 read in full. Verified intact: `DEFAULT_SETTING_KEYS == ()` (settings/registry.py:340), no migration touched, `prepare` unchanged and still raising (extensions/skills/registry.py:176-240), `SettingsDialog.tsx` not in the diff, no subprocess/eval/import in app/skills/**, every route behind `_require_settings_token` (api/server.py:332).

| label | sev | path:line | failure | correction | owner |
|---|---|---|---|---|---|
| audit absent on API | blocker | api/skills_router.py:151-160 (no `audit` token in file) | all 8 routes pass `audit=None` → 0 plugin_audit rows; refused install = HTTP 4xx, no `deny` row. BR-3/design:15/AC-2 false; tests inject a fake sink | pass `PluginAuditWriter` from app state | backend-dev w2 |
| apply gate unenforced | blocker | skills/manage.py:425-429,438; skillsClient.ts:111-122,36-47 | `apply_token` never verified, digest check skipped when `source_sha256` absent and client never sends it → swap after preview installs; `_commit` uses `staged.skill_id` so SK-A body with package B writes `skills/B/` | verify token binding server-side | backend-dev+UI |
| write-root/link (D-9) | blocker | router:155,175,195; manage.py:485-490; install.py:268-284 | `root` from request body picks the absolute write root; link refusal covers 2 components of uninstall only, none of install/apply create+replace | anchor root to service root; lstat every component | backend-dev (+sec) |
| AC-17 read-back dead | blocker | router:255-265; agents/runtime.py:314 | `app.state.skill_trail` only read, never set (design:34's factory.py/hooks.py untouched) → route always `{"steps":[]}`; oracle checks only `runtime.selection_traces` (test_f069:411) | wire the trail; oracle reads the route | backend-dev w2 |
| UI⇄API mismatch | blocker | skillsClient.ts:97,106,122,142,152; router:151,171,191,207,227,233,248 | client sends `projectRoot`/body `scope`, server reads `project_root`/query `scope`; pin scope_id raw vs resolved at 140 → project installs land in base root, pins never apply (AC-6/AC-9) | snake_case keys, one resolved scope_id | backend-dev+UI |
| caps ≠ frozen D-2 | major | settings/registry.py:346-364; install.py:41 | default 8 MiB not `10485760`; `skills.install_max_bytes`/`_max_entries` replaced by `skills.limits`; `skills.selection` (359-364) read by nothing (AC-3) | restore names/10 MiB, drop dead key | backend-dev |
| select duplicates prepare | major | registry.py:272-303 vs 196-234 | design:5 requires `select` to call `prepare` per candidate; gate copy-pasted, skips charge validation (190) - two owners of `>` | call prepare, map reason | backend-dev |
| pinned winner rejected | major | manage.py:232-245 | AC-9 case: the copy made effective at 255 is also emitted `reason_code="pinned"`, plus the effective one - contradictory row | skip `pinned_copy` in loop | backend-dev |
| audit labels | major | manage.py:450,473,493 | `event="upgrade"/"uninstall"` outside closed enum → ValueError fallback records `loaded`; builtin refusal `deny` logged as `loaded`; pin/unpin write no row (515-554, BR-3) | `deny` for refusals, `loaded`+decision otherwise; audit pins | backend-dev |
| commit leaks staging | major | install.py:277-284 | `.staging-*` copy survives OSError before replace; no sweep exists; loader then reports it as a rejected row | remove `fresh` on rollback, sweep stale | backend-dev |
| UI unreachable, tautological test | major | settings/SettingsDialog.tsx:380-388; tests/skills_settings.test.ts:167; SkillsSection.tsx:200-207 | tab still shows the M-019 placeholder, `<SkillsPanel/>` mounted nowhere; AC-1 assert matches pre-existing `id: "skills"` (SettingsDialog:61) so it cannot fail; pin field has no action | F-072 mounts panel; assert the mount | F-072 owner |
| route name | major | router:255; skillsClient.ts:20 | frozen `GET /skills/trace` (design:15,24) shipped as `/skills/selection` | align or re-baseline | backend-dev |
| unbounded trail | major | selection.py:86-94 | design:24 `max_entries=500` missing; `to_state()` unused | trim; use to_state | backend-dev |
| pins fail open / misc | minor | router:110-119; skillsClient.ts:153-156; registry.py:264 | settings fault → `{}` so pins silently dropped; `selectionTraces` typed `SkillRow[]`; select defaults budget `10**9` | surface the fault; fix type; require budget | backend-dev |

Verdict: **not releasable** — five blockers break frozen ACs on the shipped surface (audit, apply gate, write-root/link, AC-17 read-back, UI⇄API); the green oracles pass because they drive library seams with fakes and never touch the router, client or mount.

Untested edges: no pytest/node run by this seat; router, UI client and `app.state.skill_trail` have no oracle; `_commit`'s OSError path and two-project-dir install untested; reparse refusal covered only at the `skills` component.
