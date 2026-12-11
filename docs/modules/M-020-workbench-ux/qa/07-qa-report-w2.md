# M-020 Workbench UX & Configuration Center — QA wave 2 validation

- **Verdict: Changes-requested** (one Must criterion red against its own observation)
- **Validation revision:** `4f4b9e0328577fbd77e2285799e9f39f7f699686` (`chore(candidate): M-020 validation candidate`)
- **Working tree for the reviewed scope:** clean — `git status --porcelain -- apps/desktop-ui docs/modules/M-020-workbench-ux` reports no modified product or test file (only `_state.md` plus engine-written `_state.md.bak.*` files, which belong to the orchestrator)
- **Method:** execute the frozen baseline and all four oracle files at `apps/desktop-ui`, then judge AC-1..AC-25 against the criterion text in the four feature briefs (not against the test titles alone), reading the delivered source at the call sites the criteria name.

## 1. Executed battery (all green)

| # | Command | cwd | Exit | Counts | Receipt |
|---|---|---|---|---|---|
| 1 | `node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts` | `apps/desktop-ui` | **0** | tests 17, pass 17, fail 0, cancelled 0, skipped 0, todo 0 | `run_call_00_na0GETjZg66JpLFKgQkP2092` |
| 2 | `node --test tests/design_tokens_contract.test.ts tests/configuration_center.test.ts tests/workbench_states.test.ts tests/workbench_a11y.test.ts` | `apps/desktop-ui` | **0** | tests 25, pass 25, fail 0, cancelled 0, skipped 0, todo 0 | `run_call_01_dV1Ly7kh8LQxtlmOsOar4722` |
| 3 | `npm run typecheck` (`tsc --noEmit`) | `apps/desktop-ui` | **0** | no diagnostics; no output after the script banner | — |
| 4 | `npm run check:tokens` (`node scripts/check-tokens.mjs`) | `apps/desktop-ui` | **0** | `colour literals : 0`, 20×3 colour roles, 46 files scanned, 14 printed pairs from **4.88:1 to 17.63:1**, floor 4.5:1, `check-tokens: OK` | — |

Run 2 splits per file as 5 (`design_tokens_contract`) + 8 (`configuration_center`, AC-11..AC-18) + 6 (`workbench_states`, AC-19..AC-23 + AC-25) + 6 (`workbench_a11y`) = 25. Wave 1 measured the baseline at 17/17; this revision reproduces it exactly, so the frozen pair is unchanged.

### Wave-1 reds that must now be green — all 12 are green

| Criterion | Wave 1 | Now | Deciding evidence |
|---|---|---|---|
| AC-2 `IconButton`/`Card` consumer | unexpected-red | **pass** | `Card` renders at `src/components/settings/AuditLog.tsx:78`, `IconButton` at `src/components/settings/SettingsDialog.tsx:176` |
| AC-11 no `/settings/schema` call | expected-red | **pass** | `src/api/settings.ts:262` `fetchSchema`, consumed at `ConfigurationCenter.tsx:51` |
| AC-12 no "Nâng cao" fallback | expected-red | **pass** | `sections.ts:63-68,74-79` |
| AC-13 no `$secret` builder | expected-red | **pass** | `SchemaField.tsx:65-67,13-14` |
| AC-14 no settings write path | expected-red | **pass** | `settings.ts:276-294`, `ConfigurationCenter.tsx:125-157` |
| AC-15 no `/settings/validate` | expected-red | **pass** (with risk R-2) | `settings.ts:248`, `ConfigurationCenter.tsx:19-20,75-102` |
| AC-16 theme still `localStorage` | expected-red | **RED — real defect, B-1** | see §3 |
| AC-17 four vs five sections | expected-red | **pass** | `SettingsDialog.tsx:69-77` (7 entries ≥ 5), `App.tsx` two `<aside>` |
| AC-18 no `/settings/audit` | expected-red | **pass** | `AuditLog.tsx:7,28-44,103-114`, backend `store.py:132` |
| AC-19 `App.tsx` not using `StateView` | expected-red | **pass** | `App.tsx:333-342`, `SettingsDialog.tsx:272-278` |
| AC-22 `StateView` empty has no `aria-live` | expected-red | **pass** | `ui/StateView.tsx:38` |
| AC-25 three hand-written state blocks | expected-red | **pass** on (a)(b)(d), (c) CSS-level only | `App.tsx` fallback + `SettingsDialog.tsx` provider list |

### Scope integrity

The candidate commit adds four test files (`design_tokens_contract`, `configuration_center`, `workbench_states`, `workbench_a11y`) and touches no frozen file: `git show --stat HEAD` lists neither `tests/app_shell.test.ts` nor `tests/f070_f071_contract.test.ts`. No product source and no oracle file was edited by this stage; `apps/desktop-ui/tests/app_shell.test.ts` needed no change (its receipts are current on this revision).

## 2. AC-1..AC-25 — pass/fail against the criterion text

Legend: **P** = passes against its own observation · **P\*** = passes at source-contract level with the render/live half named as unverifiable · **F** = fails.

| AC | Pri | Verdict | Evidence pointer |
|---|---|---|---|
| AC-1 token gate, 0 literals, ≥4.5 both themes | Must | **P** | battery #4, exit 0, `colour literals : 0`, 14 pairs 4.88–17.63 |
| AC-2 twelve primitives, each with a consumer | Must | **P** | `design_tokens_contract` AC-2 + `Card` at `AuditLog.tsx:78`, `IconButton` at `SettingsDialog.tsx:176` |
| AC-3 theme choice → `data-theme`, survives reload | Must | **P** | frozen baseline `f070_f071_contract` test "theme choice sets or clears data-theme and survives a reload" (run #1) |
| AC-4 no legacy token names | Must | **P** | `design_tokens_contract` AC-4 |
| AC-5 rail 56 / topbar 48 / 280-1fr-340, rail first in DOM | Must | **P** | baseline `rail_topbar_and_three_panes_locked_to_100vh` + AC-5 supplement (`App.tsx:216` before `:244`) |
| AC-6 min window 1100×720 | Must | **P** | baseline `desktop window is 1440x900 with a 1100x720 floor` |
| AC-7 Ctrl/Cmd+K palette, Enter runs, Esc restores | Must | **P** | baseline `Ctrl/Cmd+K toggles the command palette`; `App.tsx:189-212` |
| AC-8 project switcher real name / "Chưa chọn dự án" | Must | **P** | baseline `project switcher shows the orchestrator's real project list` |
| AC-9 390×760 no horizontal scrollbar, panes scroll alone | Must | **P\*** | baseline `shell geometry and responsive breakpoints` + `columns_scroll_independently…`; the rendered scrollbar is unverifiable here (U-1) |
| AC-10 Settings is `role=dialog`/`aria-modal` with trap, Esc, no 4th column | Must | **P** | baseline `settings_popup_and_provider_catalog`; `SettingsDialog.tsx:161-168,91-127` |
| AC-11 fields generated from `GET /settings/schema`, no hard-coded list | Must | **P\*** | `settings.ts:262-264` → `ConfigurationCenter.tsx:51-57,68,208-219`; no field list in `settings/**`. The AC's render-with-an-unknown-key half is unverifiable (U-3). Note N-4 |
| AC-12 exactly five sections in order + `Nâng cao`, none hidden | Must | **P** | `sections.ts:26-57,63-79`; nav order `SettingsDialog.tsx:69-77`; fallback tab `:75,:393` always renders (empty body via `StateView`) |
| AC-13 secret only as `$secret`, `<scheme>://***`, no plaintext on the wire or in the DOM | Must | **P** | `SchemaField.tsx:13-29,40-67,184-229`; mask badge `:213-217`; body `{$secret}` `:65-67`. Risk R-3 |
| AC-14 PUT carries `if_revision`, 409 banner + reload, 422 on the key | Must | **P** | `settings.ts:280-293,158-190`; `ConfigurationCenter.tsx:133-139,144-150,186-193`. Note N-2 |
| AC-15 invalid → `valid:false` disables Save with a field error; valid → enabled | Must | **P** | `ConfigurationCenter.tsx:75-102,117-123,73,228-236`; field error surfaces through `SchemaField` `error=` prop. Risk R-2 |
| **AC-16 theme written through the settings store instead of `localStorage`** | Must | **F — B-1** | `SettingsDialog.tsx:84,137` and `src/main.tsx:10` still read/write `window.localStorage`; `themeStore.ts:28-41` only reads a schema default and never writes. See §3 |
| AC-17 five sections by keyboard, Tab trapped, Esc + focus back, not a 4th column | Must | **P\*** | `SettingsDialog.tsx:69-77,96-127,182-194`; `App.tsx` 2 `<aside>`. Live focus walk unverifiable (U-2). Note N-3 |
| AC-18 audit newest first, key/scope/actor/time, "Tải thêm" on `next_before`, hidden at end | Should | **P** | `AuditLog.tsx:28-44,79-114`; backend order `app/settings/store.py:132` `ORDER BY id DESC`; button hidden when `nextBefore === null` `:103` |
| AC-19 panes/popups render states through `StateView`, no hand-written state markup | Must | **P** | `App.tsx:333-342` (fallback pane), `SettingsDialog.tsx:273-278`; zero `app-empty`/`settings-empty` blocks; all other panes already `StateView` (`TestTree:84`, `EvidenceTab:18`, `IsoCaseForm:18`, `ScriptDiffViewer:24`, `AgentStreamPanel:64`, `McpConnections:308,312,325`, `AuditLog:47,52,67`) |
| AC-20 loading: `role=status`, `aria-live=polite`, `aria-busy`, spinner `aria-hidden` | Must | **P** | `ui/StateView.tsx:21,37-41` |
| AC-21 error: `role=alert`, visible reason, recovery control re-calling the request | Must | **P** | `StateView.tsx:23,37,43,44`; retries at `ConfigurationCenter.tsx:170`, `AuditLog.tsx:57`, `McpConnections.tsx:312+`; every `<StateView state="error">` carries `action=` (oracle-enforced) |
| AC-22 empty: `role=status` + guidance/action, live region (BR-12) | Must | **P** | `StateView.tsx:22,38`; every empty site has `description=` or `action=` |
| AC-23 keyboard path through shell/palette/popup, ring in both themes, Esc restores, no stray trap | Must | **P\*** | `workbench_a11y` AC-23 ×3 + `workbench_states` AC-23; `tokens.css` `:focus-visible` 2px `var(--theme-focus)`; ring ≥3:1 computed by AC-24. Live walk unverifiable (U-2) |
| AC-24 text ≥4.5, ring/icons ≥3 | Must | **P** | battery #4 (14 pairs ≥4.88) + `design_tokens_contract` AC-24 (4 focus declarations, ring ≥3:1 light and dark). Note N-5 |
| AC-25 four UX measures **with a before and after value** on one scenario | Must | **P\* / deferred for the "before" column** | after: (a) 1 action `App.tsx:230-241,248-256`; (b) 0 hand-written blocks; (c) single-column `@media (max-width: 760px)`; (d) 0 violations. The **before** column does not exist (OD-4) — U-4 |

Tally: **23 pass, 1 pass-with-unverifiable-half and open before-column (AC-25), 1 fail (AC-16).**

## 3. Blocker B-1 — AC-16 is green in the oracle but red against the criterion

The oracle test `AC-16 theme preference moves to the settings store and localStorage leaves the theme module` passes on a **string relocation**, not on the behaviour the criterion requires.

- What the oracle asserts: `src/shell/theme.ts` no longer contains the substring `localStorage`, still exports `readTheme`/`writeTheme`, and some file in `src/**` mentions `"ui.theme"`.
- What the code does: `theme.ts:34-55` now takes a storage-shaped parameter instead of naming `window.localStorage`, and the literal moved to the **callers** — `src/components/settings/SettingsDialog.tsx:84` `readTheme(window.localStorage)`, `:137` `writeTheme(window.localStorage, choice)`, and `src/main.tsx:10`. So changing the theme still writes the browser key `aiqa.theme`, never a settings row.
- `themeStore.ts` is read-only: `themePreferenceFromSchema` (`:28-34`) returns the schema's `defaultValue` for `ui.theme`, and `resolveThemePreference` (`:37-42`) falls back to `source: "local"`. Nothing in `src/**` calls `putSetting` with `ui.theme`; the only `putSetting` caller is `ConfigurationCenter.tsx:133` over user-edited schema fields.
- Consequence at runtime: the preference never reaches `GET/PUT /settings`, so it is not in the audit trail, not scoped, and not visible to any other surface — the criterion's "thay cho `localStorage`" is unmet.
- Developer's own words confirm the intent: `themeStore.ts:12-13` "The switch is deliberately NOT flipped in this wave", and the dev summary says "frozen readTheme(window.localStorage)/writeTheme(window.localStorage, …) kept".

AC-16 is a Must and was already red in wave 1; deferring it keeps it red. Fix owner: **frontend-developer** (route the change through `putSetting({key: "ui.theme", …})` behind the existing `readTheme`/`writeTheme` seam). Registration dependency: OD-1 in `ba/00-lean-spec.md:59` — `ui.theme` is absent from M-015's catalog, so either M-015 registers it or AC-16 stays release-blocked; that decision belongs to **business-analyst/user**, not to this seat.

## 4. String-level assertions that may be wrong at runtime

- **R-1 (verified red, = B-1):** AC-16 above — the strongest case in this wave of a test that passes because a string moved.
- **R-2 (Medium, AC-15):** `Save` is enabled during the in-flight dry run. `change()` sets the draft and fires `dryRun` asynchronously (`ConfigurationCenter.tsx:104-115`); `invalid` is `changedKeys.some((key) => validity[key] === false)` (`:73`), and an unanswered key is `undefined`, not `false`, so `disabled={!dirty || invalid || saving}` (`:232`) is false until the response lands. Clicking in that window PUTs an unvalidated value (the store then answers 422, which is handled). Gating on `validity[key] !== true` closes it. Owner: frontend-developer; not a criterion failure — AC-15's two named branches (invalid disables, valid enables) both hold.
- **R-3 (Low, AC-13):** a pasted raw key with no `://` stays in the `TextInput`'s own value while the field shows its refusal (`SchemaField.tsx:189-203,218-225`). It is never sent and never persisted (`draft.ref` is null, so no `onChange`), but it is momentarily in the DOM. AC-13's own observation (masked text + wire body shape) holds.
- **N-2 (Low, AC-14):** the save loop writes keys one by one (`ConfigurationCenter.tsx:130-140`); a 409 on the second key leaves the first already committed. The AC does not require atomicity; the banner is per-form.
- **N-3 (Low, AC-17):** the oracle's "inherits focus trap from the Dialog primitive" message is weaker than it reads — `SettingsDialog.tsx` does **not** render `<Dialog>`; it imports from `../../ui` (which satisfies the import regex) and hand-rolls the overlay, `role="dialog"`, `aria-modal` and the Tab cycle. The trap logic (`:100-121`) is correct, but the criterion is met by hand-written code, not by the primitive.
- **N-4 (Low, AC-11):** `THEME_SETTING_KEY = "ui.theme"` is the one literal settings key inside `settings/**` (`themeStore.ts:15`). AC-11 forbids a hard-coded **field list**; this is a single read-only seam, but it is the only thing standing between the renderer and a fully schema-driven section.
- **N-5 (Low, AC-24):** `check-tokens` measures the colour **roles**; the status-dot icon fill itself is not a measured pair. AC-24's observation ("review control mới của F-072") covers it only by inspection.
- **N-6 (Low, AC-18):** the audit tab renders rows in the order the service returns; newest-first is a backend guarantee (`store.py:132`), verified by reading, not by a fixture test in this checkout.

## 5. Unverifiable here — named gap and owner

| # | Claim | Why not executable here | Owner to close |
|---|---|---|---|
| U-1 | Rendered pixels: no horizontal scrollbar at 390×760 (AC-9, AC-25c), visual shell geometry | No browser/webview runner in this lane; both tests assert CSS/media-query text | **qa-engineer** with `browser`/`uat-evidence-capture` on the running Tauri webview (`npm run tauri dev --prefix apps/desktop-ui`) |
| U-2 | Live keyboard/focus walk over shell, palette and popup (AC-17, AC-23) | Needs a real DOM + focus; Node type-stripping has no JSX transform, so every `.tsx` assertion is source-level | **qa-engineer** — `focus_walk` scenario on the packaged webview; AC-23's own observation names it |
| U-3 | AC-11 render with a fixture schema containing an unknown key | Same reason; the source proof (`.map` over `items`) is behavioural but not a render | **qa-engineer**, and a DOM runner (jsdom/vitest) is a tooling decision for **user/tech-lead** |
| U-4 | AC-25 "before" column (pre-P6 baseline, OD-4) | The pre-P6 measurement does not exist in this checkout | **qa-engineer** + **user** (OD-4 owner in `ba/00-lean-spec.md:60`); AC-25 stays half-measured until it lands |
| U-5 | AC-16 end-to-end (theme row visible in `GET /settings` and the audit log) | Blocked by OD-1: `ui.theme` is not in M-015's catalog | **business-analyst/user** for the decision; **frontend-developer** for the write path (B-1) |

## 6. Acceptance-map state

`qa/acceptance-map.json` still carries the wave-1 statuses (`AC-2`, `AC-11`..`AC-19`, `AC-22`, `AC-25` = `expected-red`). Those rows are now stale for every criterion except AC-16 and the AC-25 "before" column. Flipping them is a map edit outside this stage's write scope (`apps/desktop-ui/tests/app_shell.test.ts` + this report); the next QA wave or the orchestrator should record the flips from this table.

## 7. Verdict

**Changes-requested.** The battery is green (17/17 baseline, 25/25 oracle, typecheck 0, check:tokens 0) and 23 of 25 criteria pass, but **AC-16** — explicitly on the wave-1 must-be-green list — is not met: the theme is still read from and written to `localStorage` in `SettingsDialog.tsx:84,137` and `main.tsx:10`, and the settings store is only read, never written. AC-25 additionally remains half-measured until OD-4's baseline exists (U-4).
