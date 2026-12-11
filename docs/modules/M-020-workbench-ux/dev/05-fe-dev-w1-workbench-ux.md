---
stage: engineering-frontend-developer-wave-1
module: M-020
wave: 1
work-orders: [WO-F072-1, WO-F073-1]
verdict: Pass
rework: 1
checked-at: "2026-12-11"
---

# FE dev wave 1 — Workbench UX & Configuration Center (rework 1)

Rework of the three Changes-requested reviews. Every blocking finding is fixed inside this
stage's scope; nothing under `services/agent-orchestrator/**` was touched.

## What changed, per finding

| Finding | Fix |
|---|---|
| `WO_FILE_NOT_DELIVERED` (reviewer) | `ProjectSwitcher.tsx` now renders all three states through `StateView`, with **Thử lại** on the error (BR-13) and **Tải lại** on the empty list; `CommandPalette.tsx` renders its no-match state with `StateView` **outside** `role="listbox"` (a listbox owns options only), so the invalid ARIA nesting is gone. |
| `RESPONSIVE_FALLBACK_REGRESSION` (reviewer / orchestrator #4) | `App.tsx` no longer carries an inline `gridColumn`; the pane is `<section className="app-fallback">` and the placement lives in `tokens.css` — `.app-fallback { grid-column: 2 / -1 }` plus a `≤760px` override `{ grid-column: 1 / -1 }` inside the existing single-track block. The dead `.app-empty*` rules are deleted (nothing uses them). Divergence from the ruling, stated: the class stays `app-fallback`, not `app-empty`, because the frozen oracle `workbench_states.test.ts` (AC-19) fails on any `className` containing `app-empty` and oracle files are not mine to edit. |
| `AC-16` (QA) | Real store path behind the seam: `themeStore.ts` gains `persistThemeChoice` (`PUT /settings/ui.theme` with `if_revision`, one retry on 409) and `adoptStoredTheme`; `SettingsDialog.changeTheme` keeps `applyTheme` + `writeTheme(window.localStorage, choice)` as the mirror and then calls `persistThemeChoice(choice)`; on mount `adoptStoredTheme()` applies the store value over the mirror. While `ui.theme` is unregistered (OD-1) the write resolves `"local"`; the flip needs no source edit once M-015 registers it. |
| `SEC-R1` route B (security / orchestrator #1) | `sections.ts` declares `DOMAIN_OWNED_KEYS` (`models.providers`, `models.bindings`); `ConfigurationCenter` renders those keys **read-only** with owner + where-to-edit, never as a free-text control. `models.` still maps to the provider section, so the section is not empty. |
| `SEC-R2` (security) | `SchemaField` exposes `containsSecret`; a structured value carrying `$secret`/`secret_ref`/token-shaped keys renders read-only instead of a JSON box, so no locator reaches the DOM. |
| QA risk `AC-15` | `invalid = changedKeys.some((key) => validity[key] !== true)` — Save stays disabled until the dry run answers `valid: true`. |
| Reviewer non-blocking | 409 banner reloads with `{ keepDrafts: true }` (unwritten input survives); `AuditLog` holds the single `/settings/audit` occurrence; `workbench_a11y.test.ts` no longer asserts the exact `aria-live` expression. |
| Orchestrator #5 | Done as listed above; no oracle or frozen test file edited. |

## Evidence (all commands from `apps/desktop-ui`)

| Command | Result |
|---|---|
| `npm run typecheck` | exit 0, `tsc --noEmit`, no diagnostics |
| `npm run check:tokens` | exit 0 — "colour literals: 0 outside tokens.css", every pair ≥ 4.5:1 |
| `node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts` | **17 tests, 17 pass** (receipt `run_call_01_EljKw80OxHgiNJ3tdj033049`) — frozen pair unchanged and green |
| `node --test` over the 11 files incl. the four oracles | **74 tests, 74 pass, 0 fail** (receipt `run_call_01_XLvawg4mwsIOqSRg3UQL9090`) |

## Residual risks (owners)

| Risk | Owner |
|---|---|
| SEC-R1 service half: `store.put` still skips per-key validators — a non-UI caller can still write an unvalidated `models.providers` record | backend-developer / M-015 (recorded residual, not in this diff) |
| `src/main.tsx:10` still reads the local mirror for first paint; the store value is adopted when the popup mounts | next wave, or the `ui.theme` registration change |
| Rendered pixels at 390×760 and the live focus walk are unverified here (no webview runner); the CSS rule and the source contracts are the evidence this seat can give | qa-engineer via `browser` / `uat-evidence-capture` |
| Project/workspace-scope overrides have no surface yet (global scope only) | F-072 follow-up |

## Journal line (docs/JOURNAL.md is outside this seat's scope)

`2026-12-11 — M-020 rework: StateView adopted in ProjectSwitcher/CommandPalette, empty pane re-placed in CSS (≤760px safe), ui.theme writes through PUT when declared, domain-owned keys read-only (SEC-R1 B); 74/74 desktop-ui tests, typecheck + check:tokens exit 0.`
