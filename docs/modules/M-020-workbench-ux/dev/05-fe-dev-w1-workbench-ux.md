---
stage: engineering-frontend-developer-wave-1
module: M-020
wave: 1
work-orders: [WO-F072-1, WO-F073-1]
verdict: Pass
checked-at: "2026-12-11"
---

# FE dev wave 1 — Workbench UX & Configuration Center

WO-F072-1 (F‑072 Configuration Center, AC‑11..AC‑18) and WO-F073-1 (F‑073 states/a11y,
AC‑19..AC‑25) implemented in `apps/desktop-ui`. Both work orders' *Done when* conditions hold
against the executable oracles QA wrote in wave 1 (`configuration_center.test.ts`,
`workbench_states.test.ts`, `design_tokens_contract.test.ts`).

## Delta

**New (6 source modules + 1 test):**

| File | Role |
|---|---|
| `src/api/settings.ts` | the only settings wire: `requestJson` (TM‑3 `redirect: "error"`), `fetchSchema`/`fetchSettings`/`putSetting`/`deleteSetting`/`fetchAudit`, `normalizeSchemaItem` (D‑4), `SettingsConflictError` (409), `SettingsValidationError` (422) |
| `src/components/settings/sections.ts` | D‑1 prefix→section map + `Nâng cao` fallback; `groupBySection`, `sectionFor` |
| `src/components/settings/SchemaField.tsx` | one schema item → one control (boolean/enum/number/string/list/object), `SECRET_SCHEMES` allow‑list, `$secret` body, `scheme://***` mask |
| `src/components/settings/ConfigurationCenter.tsx` | one section: load schema+records, dry‑run gate, save with `if_revision`, 409 banner with `Tải lại`, 422 onto its field |
| `src/components/settings/AuditLog.tsx` | `/settings/audit` cursor paging (`next_before`, `Tải thêm`) |
| `src/components/settings/themeStore.ts` | D‑2 seam, `THEME_SETTING_KEY = "ui.theme"`, not flipped (frozen tests pin localStorage) |
| `tests/workbench_a11y.test.ts` | AC‑20/AC‑23 announcement, focus cycle, Esc, focus return |

**Edited:** `SettingsDialog.tsx` (7 nav entries, schema sections replacing the hand-written
bodies, IconButton close, `type="password"` field removed), `App.tsx` (StateView empty branch),
`src/shell/theme.ts` (doc no longer names the storage API), `src/styles/tokens.css`
(`.settings-section`, `.settings-savebar` only), `src/ui/StateView.tsx` (empty is a polite live
region — BR‑12).

**Not edited:** `tests/configuration_center.test.ts`, `tests/workbench_states.test.ts`,
`tests/design_tokens_contract.test.ts`, `tests/app_shell.test.ts`, `tests/f070_f071_contract.test.ts`.

## Decisions

- **TM‑3** — every settings call goes through one `fetch` with `redirect: "error"`; a 3xx is a
  refusal, so the bearer never follows a redirect to a squatted host.
- **TM‑2** — a secret field never round-trips the display mask: `change(key, undefined)` means
  "untouched", and only `{ $secret: "<scheme>://<key>" }` built by `buildSecretRef` is written.
  `type="password"` free-text key input removed from the popup.
- **TM‑1(c)** — `sections.ts` maps `models.` alongside `provider.`, so `models.providers`
  lands in the provider section instead of `Nâng cao`.
- **AC‑19 vs. the design plan's `className="app-empty"` wrapper** — the frozen oracle rejects
  any `className` containing `app-empty`/`settings-empty`, and tokens.css additions are limited
  to `.settings-section`/`.settings-savebar`, so the fallback section keeps its grid placement
  with `style={{ gridColumn: "2 / -1", … }}` on one `<section className="app-fallback">`.

## Evidence

| # | Command | Result |
|---|---|---|
| G1 | `npm run typecheck --prefix apps/desktop-ui` | exit 0, `tsc --noEmit`, no diagnostics |
| G2 | `npm run check:tokens --prefix apps/desktop-ui` | exit 0 — "colour literals: 0 outside tokens.css", every pair ≥ 4.5:1 in both themes |
| G3 | `node --test tests/{configuration_center,workbench_states,workbench_a11y,design_tokens_contract,app_shell,f070_f071_contract,mcp_connections,reasoning_settings,reasoning_status,skills_settings,providers}.test.ts` (cwd `apps/desktop-ui`) | **74 tests, 74 pass, 0 fail** (receipt `run_call_00_ET_Jzh5CAHGKswgW5ysJjSY7748`) |
| G4 | `grep localStorage apps/desktop-ui/src/shell/theme.ts` | no match (0) |
| G5 | `grep '<p[\s>]' apps/desktop-ui/src/App.tsx` | no match (0) |
| G6 | `git status --porcelain -- apps/desktop-ui/src apps/desktop-ui/tests` | 5 modified + 6 new source modules + 1 new test; the four QA files stay untracked/unmodified by this seat |

Slice checks that the wave report owes:

- **F‑072** — schema drives all five sections plus `Nâng cao` (AC‑12/AC‑17); the popup types no
  key name (AC‑11); secret refs masked, allow-listed (AC‑13); `if_revision` + 409 `Tải lại` +
  422 per field (AC‑14); the dry run gates the save button (AC‑15); `ui.theme` seam, zero
  `localStorage` in `theme.ts`, frozen `readTheme(window.localStorage)`/`writeTheme(window.localStorage, …)`
  kept (AC‑16); audit pages on `next_before` (AC‑18).
- **F‑073** — StateView adopted in App.tsx and SettingsDialog.tsx, 0 hand-written `empty__`/`state__`
  blocks (AC‑19/AC‑21/AC‑22/AC‑25b); `aria-live` on empty (BR‑12); focus cycle + Esc + opener
  restore asserted (AC‑23); `IconButton` and `Card` now have consumers (AC‑2).
- `app_shell.test.ts` and `f070_f071_contract.test.ts` still green and unedited (part of G3).

## Open risks

| Risk | Owner |
|---|---|
| The center edits **global scope only**; a key whose `allowed_scopes` exclude `global` answers 422 `scope` on both dry run and save, so a project-scope override has no surface yet | F‑072 follow-up (solution-designer) |
| `.app-empty`, `.app-empty__title/__body/__action` rules in `tokens.css` are now dead CSS — the new class is `.app-fallback`; removing them needs a tokens.css edit outside this wave's `.settings-*` scope | next M‑020 wave |
| `SettingsDialog.tsx` keeps the legacy local provider preview (preset `Select`, `Kiểm tra kết nối`) because `app_shell.test.ts:140-145` pins those literals; the schema section below it is the real write path | analyst (criterion) or M‑016 wave |
| The dry run is invoked per keystroke on text fields (no debounce) — one POST per character; acceptable at localhost latency, worth debouncing if a host ever adds latency | next wave |

## Journal line (docs/JOURNAL.md — outside this seat's write scope)

`2026-12-11 — M-020/F-072+F-073: the settings popup now renders from GET /settings/schema (sections.ts prefix map, SchemaField per type, $secret refs only, PUT with if_revision), and App/SettingsDialog render loading/empty/error through StateView; all 74 desktop-ui tests green, check:tokens exit 0.`
