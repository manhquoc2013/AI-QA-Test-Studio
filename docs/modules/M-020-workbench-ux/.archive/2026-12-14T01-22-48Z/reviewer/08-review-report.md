---
feature-id: M-020 (F-072, F-073)
stage: engineering-code-reviewer
agent: code-reviewer
module: M-020
claim_key: M-020
revision: 8466d55328bca03fdddf5fe310f097534c529d4c
verdict: Pass
date: 2026-12-12
last-updated: 2026-12-12
---
Re-signed on HEAD; product bytes equal QA's UAT build (`git diff --stat 40514b131 HEAD -- apps/desktop-ui/src apps/desktop-ui/tests services/agent-orchestrator/app` → empty, exit 0). The bf1a4170b receipt predated the 12-12 fixes e078b31c9…40514b131; this one does not.
**Gates cited** — `npm run typecheck` (apps/desktop-ui) exit 0, no diagnostics; `npm run check:tokens` exit 0, 49 files, colour literals 0 outside tokens.css, 14 pairs 4.88–17.63:1 ≥ 4.5. Oracle suite not executed by this seat (test execution is the QA grant): `qa/07-qa-report-release-uat.md:25-31` records 22/22 pass on exactly these bytes, `qa/acceptance-map.json` 29/29 `pass`, live reads for AC-16/17/20/23 and AC-25 before/after at `:40-44`.
**Scope** — `git diff 4f4b9e032 1591140c4 -- apps/desktop-ui` (12 files) plus the 12-12 commits; read at definition: settings.ts, sections.ts, SchemaField.tsx, ConfigurationCenter.tsx, AuditLog.tsx, themeStore.ts, SettingsDialog.tsx, theme.ts, StateView.tsx, CommandPalette.tsx, ProjectSwitcher.tsx, App.tsx:250-913, tokens.css:380-490, all four oracle files.
**WO file lists** — all 15 declared files exist (F-072 settings.ts, sections.ts, SchemaField.tsx, ConfigurationCenter.tsx, AuditLog.tsx, themeStore.ts, SettingsDialog.tsx, theme.ts, tokens.css, configuration_center.test.ts; F-073 App.tsx, ProjectSwitcher.tsx, CommandPalette.tsx, workbench_states.test.ts, workbench_a11y.test.ts). Undeclared: `ui/StateView.tsx:38` (aria-live on empty), `api/http.ts` helpers, and the 12-12 in-module additions `api/runs.ts`, `api/models.ts`, `workbench/TestTree.tsx`, `settings/providers.ts`, `tests/settings_focus.test.ts`, `tests/workbench_data_paths.test.ts` — suite-covered but the design plan's list needs amending (solution-designer).
**D-2 seam** — holds: the flip `b22f9dcac` touched only `settings/registry.py (+20)`, `api/server.py (+24)`, `tests/test/test_settings_ui_theme.py`; zero `apps/desktop-ui` bytes, so the switch needed no source edit. `ui.theme` is live (`registry.py:377-381`, `server.py:113-116`).
**D-1 map** — `sections.ts:26-57` keeps ui → providers (`provider.`, `models.`) → reasoning → mcp → skills; `:63-68` Nâng cao fallback; `:74-79` unmapped keys land there; the alias reorders nothing; `models.providers|bindings` render read-only (`:114-123`, `ConfigurationCenter.tsx:234-252`).
**Adoption map** — `App.tsx` `<p` count 0; StateView at `App.tsx:534,548,557,571` and rail panels `:699-855`; `CommandPalette.tsx:94-121` puts no-match outside `role="listbox"` (options only); `ProjectSwitcher` loading/error/empty each through StateView with Thử lại. Matches the design table.
**409/422** — banner `role="alert"` with `Tải lại` keeping drafts (`ConfigurationCenter.tsx:206-218` → `:55-60`), 422 merged per field `:164-165`, no draft clear on failure `:158-171`; `records` revisions come from `fetchSettings` `:51-53`, so `if_revision` is real. Input preserved in both paths.
**Developer risks** — inline gridColumn: acceptable, placement is CSS-owned (`.app-fallback` tokens.css:388,463; residual inline alignContent/justifyItems App.tsx:477-482 is cosmetic); dead `.app-empty`: fixed, `.settings-empty` residue remains (finding 4); un-debounced dry run: acceptable (Save gated on `validity===true` `:88,273`, a stale response can only disable); global-scope-only: acceptable (single-user desktop, per-launch token, AC scope "settings/audit belong to the current user").
**Findings**
| label | impact × likelihood | path:line | failure scenario | evidence | correction | owner |
| suggestion | theme store write swallowed | medium × rare | themeStore.ts:85-92, SettingsDialog.tsx:222 | a failed PUT leaves the local theme applied; next open `adoptStoredTheme` reverts it with no message | `void persistThemeChoice(choice)` discards the `"local"` outcome | surface the store outcome beside the select | frontend |
| suggestion | partial write on a multi-key save | medium × rare | ConfigurationCenter.tsx:145-158 | 409 on key N after key N−1 wrote; pressing Save again re-conflicts until Tải lại | AC-14 defines banner + reload, which is implemented | name the keys written, or save with per-key confirmation | frontend |
| suggestion | stale comments assert `ui.theme` is unregistered | low × likely | shell/theme.ts:9-13, themeStore.ts:55-60 | the next reader trusts a false status | registry declares it (`registry.py:377-381`) | update the text | frontend |
| nit | dead CSS, unused export, late `MASK_SUFFIX` | trivial | tokens.css:697, themeStore.ts:47, SchemaField.tsx:311 | none | `.settings-empty` has no consumer (QA AC-25 note); `resolveThemePreference` has no caller | delete / move | frontend |
**Verdict: Pass** — no blocking defect on 8466d5532; the four findings are recommendations under this Pass.
**Untested edges** — my own live focus walk not repeated (QA's `role=dialog` 8/8 + Esc restore cited); AC-14/AC-19 oracles are source-scan, so a mutation could pass them silently (QA U-3); AC-18 pagination source-only; security's TM-1/TM-2 remain open design-stage threats, owned by the release gate.
