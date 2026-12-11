---
verdict: Pass
stage: engineering-solution-designer
module: M-020 Workbench UX & Configuration Center
artifact: design/00-design-plan.md
covers: F-072 (AC-11..AC-18), F-073 (AC-19..AC-25); F-070/F-071 = delivered baseline (AC-1..AC-10)
inputs: ba/00-lean-spec.md · _features/F-070..F-073/feature-brief.md · design/00-token-contract.md (approved, unchanged) · settings_router.py · commits c3b46c56e, 4fba74078
---

# Design plan — M-020 (UI/UX design + implementation design, one stage by owner decision 2026-12-11)

## Decision record

**Context and forces.** ADR-014 fixes rail 56 + topbar 48 + three panes and keeps Settings a **popup** (`docs/adr/ADR-014-workbench-shell-rail-topbar.md:1`). F-070/F-071 shipped in `c3b46c56e` (min 1100×720, Ctrl/Cmd+K, project switcher, theme choice, primitive adoption) and `4fba74078` (390×760, no horizontal overflow). F-072 must bind the popup to `GET /settings/schema`; F-073 must delete hand-written state markup. Verified seam: `apps/desktop-ui/src/api/http.ts:12` exports `getJson` only (23 lines, no write helper, no compare-and-set cursor typed client-side).

**Chosen.**
- **D-1 — the popup is a schema renderer, not a form.** `GET /settings/schema` → `sections.ts` maps a key prefix to a section (`ui.`→1, `provider.`→2, `reasoning.`→3, `mcp.`→4, `skills.`→5, any other prefix → `Nâng cao`); `ConfigurationCenter` renders one `SchemaField` per item. No settings key name is typed anywhere under `src/components/settings/**` (AC-11).
- **D-2 — theme keeps its API, changes its source.** `theme.ts` keeps `applyTheme`, `readTheme`, `writeTheme`, `THEME_CHOICES`, `themeDataAttribute`; a `ThemeStore` seam (`themeStore.ts`) is store-backed when the schema declares `ui.theme`, and localStorage while **OD-1** is open. `theme.ts` loses its `localStorage` doc sentence (grep = 0, AC-16) while `SettingsDialog` keeps the `readTheme(window.localStorage)` / `writeTheme(window.localStorage, choice)` literals pinned by `f070_f071_contract.test.ts:105-113` in the fallback path.
- **D-3 — the dialog shell stays in `SettingsDialog.tsx`.** `app_shell.test.ts:140-145` (frozen) pins `role="dialog"`, `aria-modal="true"`, `aria-labelledby="settings-title"`, `PROVIDER_PRESETS.map` inside a `<Select>`, and `Kiểm tra kết nối` *in that file*; the provider screen therefore keeps preset + connection test above its schema fields and keeps the literal markup.
- **D-4 — normalise the wire at one boundary.** `registry.py:255` emits `allowed_scopes`, AC-11 names `scopes`; `schema()` emits no `hidden` flag. `settings.ts#normalizeSchemaItem` accepts `allowed_scopes ?? scopes ?? []` and derives hidden-ness from `secret: true` only — a secret value is never placed in the DOM or a request body.

**Rejected, with reason.** (a) A raw JSON editor over `PUT /settings/{key}` — loses typed controls and per-field 422 (AC-15). (b) Five hard-coded panels (`providers.ts`-style) — the unknown-key probe of AC-11 fails. (c) A fourth pane per ADR-014 — the shell grid is frozen by `app_shell.test.ts`. (d) Rendering secrets as `<TextInput type="password">` — AC-14 forbids it; refs render as `<scheme>://***`.

**Reversal trigger.** OD-1 lands (`ui.theme` registered by M-015): flip `ThemeStore` to store-only, delete the localStorage fallback, update `f070_f071_contract.test.ts:105-113`.

**Method.** `schema-driven form rendering` (subset of JSON-Schema form generation) over FastAPI route contracts — checkable against AC-11..AC-18 and BR-7..BR-11; alternatives above; every threshold traced in the acceptance mapping (the lean spec's NFR table is blank, so targets come from the ACs — noted as an assumption in the envelope).

## Quality-attribute scenarios

| Scenario | Stimulus | Response measure | Source |
|---|---|---|---|
| QA-1 schema-driven | server adds a key on an unmapped prefix | rendered under `Nâng cao`, zero source edit | AC-11, AC-12 |
| QA-2 stale write | another writer bumps the row | 409 banner, form keeps input, no partial write | AC-15 |
| QA-3 keyboard-only | Tab/Shift+Tab inside the open popup | cycle stays in popup, Esc closes, focus returns to the opener | AC-17, BR-14 |
| QA-4 announcement | slow `/settings/schema` | `role="status"` + `aria-live="polite"` + `aria-busy`, one announcement | AC-20 |
| QA-5 contrast | both themes | text ≥ 4.5:1, border/icon ≥ 3:1 | AC-24 |
| QA-6 window | 390×760 | zero horizontal scrollbar | AC-23, `4fba74078` |

## Five screens (Settings popup, ADR-014)

Shell geometry behind every screen: rail 56 / topbar 48 / three panes, inert under the overlay. Popup: `nav` (five section buttons + `Nâng cao`) │ content column │ save bar. States: **L** loading schema, **E** empty, **X** error, **P** populated, **409** stale revision, **422** field validation.

| # | Screen (prefix) | Purpose | Layout regions | States |
|---|---|---|---|---|
| S1 | **Giao diện** (`ui.*`) | theme + UI-level prefs | nav · content list · save bar | L `StateView loading` "Đang tải cấu hình" · E `StateView empty` "Chưa có khoá `ui.*` nào" · X `StateView error` + `Button` "Thử lại" · P `SchemaField` rows + revision `Badge` · 409 banner `role="alert"` "Bản ghi vừa thay đổi" + `Button` "Tải lại" · 422 `Field` error on the control |
| S2 | **Nhà cung cấp** (`provider.*`) | model provider per D-3 | nav · preset `Select` + `Button` "Kiểm tra kết nối" · schema fields · save bar | L/E/X/P as S1 · 409 as S1 · 422 `Field` error under the offending control |
| S3 | **Suy luận** (`reasoning.*`) | reasoning budget/effort | nav · schema fields · save bar | L/E/X/P · 409 · 422 |
| S4 | **MCP** (`mcp.*`) | `mcp.policy` + connection table (already `StateView` at `apps/desktop-ui/src/components/settings/McpConnections.tsx:308`, primitive at `apps/desktop-ui/src/ui/StateView.tsx:31`) | nav · connection `Table` · schema fields · save bar | L/E/X/P · 409 · 422 |
| S5 | **Kỹ năng** (`skills.*`) | `skills.limits/pins/selection`; install UI stays M-019 | nav · schema fields · M-019 note · save bar | L/E/X/P · 409 · 422 |
| S6 | **Nâng cao** (catch-all) | every unmapped prefix, in key order | nav · schema fields (raw-type fallback) · save bar | L/E/X/P · 409 · 422 |

Baseline reuse — no new colour, spacing or radius; each element names its token/primitive:
popup panel `.settings-dialog` + `--theme-bg-panel`/`--theme-shadow-floating` · section nav `.settings-nav__btn` + `--theme-space-2`/`--theme-line-1`/`--theme-accent` · rows `.settings-stack`/`.settings-row`/`.settings-content__title` + `--theme-space-*` · inputs `TextInput`, `Select`, `Switch`, `Field` (label/hint/`role="alert"` error) · buttons `Button`/`IconButton` · status `Badge`, `Table`, `StateView` (12 primitives, `design/00-token-contract.md`) · focus ring = global `:focus-visible` 2px `--theme-focus` (tokens.css:220) · only new CSS: `.settings-section`, `.settings-savebar`, composed from `--theme-space-*`/`--theme-line-1`/`--theme-bg-*`.

## Seams and contracts (verified anchors)

| Seam | Exact contract |
|---|---|
| `GET /settings/schema` (settings_router.py `schema`) | `{"items":[{key, type, default, allowed_scopes, secret, restart, description, enum?}]}` → `normalizeSchemaItem` (D-4) |
| `GET /settings?key=&scope=&scope_id=` (`list`/`explain`) | per-key `{key, scope, scope_id, present, value, set_at, effective, revision, etag}`; `revision` is the CAS cursor |
| `PUT /settings/{key}` (`put`) | body `{value, scope?, scope_id?, if_revision}` — `if_revision` mandatory int ≥ 0 (settings_router.py:132-146); 200 `{revision, etag}` · **409** `{code:"stale_revision", current_revision, etag}` (settings_router.py:247-250) · **422** `{code, key, field, expected}` |
| `DELETE /settings/{key}` (`delete`) | `If-Match` header carries the revision (`_parse_if_match`, settings_router.py:172) |
| `GET /settings/audit` (`audit`) | `{"items":[…], "next_before": …}` — keyset pagination, no 409/422 |
| `POST /settings/validate` (`validate`) | `{valid, errors[]}` — pre-save check, never a write |
| CORS origin | `runtime.ts#runtimeConfig` (port + bearer token) — `settings.ts` reuses it, no new transport |
| Secrets | `{"$secret": "keyring://…"` \| `"env://…"}` only; rendered `<scheme>://***`; literal refused server-side (`registry.py:143-160`) → the UI offers a scheme `Select` + masked preview, never a free-text secret |

## Compatibility and rollback

Additive only: no persisted shape changes (the store already holds these keys), no public contract change (`services/agent-orchestrator/app/api/settings_router.py:1` untouched), no migration. Rollback = revert the two work orders; `apps/desktop-ui/src/api/http.ts:12` `getJson` stays the only reader until the new client lands, and the popup keeps its pre-F-072 tabs until the first commit.

## Work orders (wave 1 — both orders run concurrently, files disjoint)

| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-F072-1 | engineering-frontend-developer-wave-1 | `apps/desktop-ui/src/api/settings.ts` (NEW), `apps/desktop-ui/src/components/settings/sections.ts` (NEW), `…/settings/SchemaField.tsx` (NEW), `…/settings/ConfigurationCenter.tsx` (NEW), `…/settings/AuditLog.tsx` (NEW), `…/settings/themeStore.ts` (NEW), `…/settings/SettingsDialog.tsx`, `apps/desktop-ui/src/shell/theme.ts`, `apps/desktop-ui/src/styles/tokens.css` (`.settings-section`, `.settings-savebar` only), `apps/desktop-ui/tests/configuration_center.test.ts` (NEW) | #seams-and-contracts; D-1..D-4 | AC-11..AC-18 | `node --test apps/desktop-ui/tests/configuration_center.test.ts` · `npm run typecheck --prefix apps/desktop-ui` · `npm run check:tokens --prefix apps/desktop-ui` | schema drives all five sections + `Nâng cao`; a 409 keeps the form and a 422 lands on its `Field`; zero plaintext secret in source/DOM/body; `grep localStorage src/shell/theme.ts` = 0; `app_shell.test.ts` still green and unedited |
| WO-F073-1 | engineering-frontend-developer-wave-1 | `apps/desktop-ui/src/App.tsx`, `apps/desktop-ui/src/shell/ProjectSwitcher.tsx`, `apps/desktop-ui/src/shell/CommandPalette.tsx`, `apps/desktop-ui/tests/workbench_states.test.ts` (NEW), `apps/desktop-ui/tests/workbench_a11y.test.ts` (NEW) | #stateview-adoption-map, #accessibility | AC-19..AC-25 | `node --test apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts` · `npm run typecheck --prefix apps/desktop-ui` · `node --test apps/desktop-ui/tests/app_shell.test.ts` | adoption map fully discharged; `<p` = 0 in `App.tsx`; focus cycle/Esc/return asserted; `app_shell.test.ts` untouched |

`app_shell.test.ts` is a frozen declared oracle — never edited by either order. `credentials` note: the popup reads `runtimeConfig.token` the same way `McpConnections.tsx` does; no credential is persisted in the renderer beyond the existing runtime injection.

## StateView adoption map

| Call site (verified) | Today | Replacement |
|---|---|---|
| `App.tsx:323-331` | `<section className="app-empty">` + `h2` + `<p>` + button | `<section className="app-empty" aria-label>` wraps `<StateView state="empty" title action>` — keeps the `grid-column: 2/-1` placement (tokens.css:385) and removes `<p` (AC-19 a) |
| `SettingsDialog.tsx:383-386` | `<p className="settings-empty">Kỹ năng…</p>` | `<StateView state="empty" title="Chưa cài kỹ năng nào" description="… M-019">` — owned by WO-F072-1 (single writer for that file) |
| `ProjectSwitcher.tsx:108-119` | three `<p className="ui-note">` (loading / empty / error) | three `<StateView>` (loading keeps `role="status"`, error `role="alert"`) |
| `CommandPalette.tsx:112` | `<p className="palette__empty">` inside the listbox | `<StateView state="empty" className="palette__empty">` **outside** `role="listbox"` (a `status` inside a listbox is invalid ARIA) |
| `TestTree.tsx:84-88`, `AgentStreamPanel.tsx:63-67`, `EvidenceTab.tsx:18`, `ScriptDiffViewer.tsx:24`, `IsoCaseForm.tsx:18`, `McpConnections.tsx:307-330` | already `StateView` | no change — reference pattern |
| `SettingsDialog.tsx:370`, `SkillsSection.tsx:179`, `McpConnections.tsx:405,411` | transient `role="status"`/`role="alert"` notes | not state regions — stay as notes (AC-19 b counts state regions only) |

## Accessibility

Focus: opening the popup moves focus to the active section's first control (`tabIndex={-1}` heading as the initial target on S1); Tab order = section nav → content controls → save bar → close; the cycle never leaves the popup (AC-17/BR-14); Esc closes and returns focus to the opener `IconButton`. Regions: `role="dialog" aria-modal="true" aria-labelledby="settings-title"` (frozen literals, D-3); nav is `aria-current="page"` on the active button; every region reachable by keyboard, no mouse-only affordance. Announcements: loading = `StateView` `role="status" aria-live="polite" aria-busy`, spinner `aria-hidden="true"` (StateView.tsx:37-41 — already conformant, asserted not redesigned); empty = `role="status"`; error = `role="alert"`; 409 banner = `role="alert"`, 422 = `Field` `role="alert"` bound by `aria-describedby`. Contrast: text ≥ 4.5:1, border/icon ≥ 3:1 in both themes — enforced by `scripts/check-tokens.mjs` (exit 1 on a pair below target), no new colour introduced. Ctrl/Cmd+K palette and its `Dialog` focus trap are preserved untouched (`c3b46c56e`, `CommandPalette` keeps `<Dialog>`).

## Acceptance mapping (AC-11..AC-25)

AC-1..AC-10 are the delivered F-070/F-071 baseline (commits `c3b46c56e`, `4fba74078`) — not re-designed here.

| AC | Screen / component | Oracle |
|---|---|---|
| AC-11 | S1..S6 `ConfigurationCenter` over `normalizeSchemaItem` — no field name typed in `src/components/settings/**` | `configuration_center.test.ts`: schema fixture with an undeclared key renders under `Nâng cao`; grep of `settings/` for hard-coded key literals = 0 |
| AC-12 | `sections.ts` prefix map; five labels in fixed order + `Nâng cao` last | test asserts the ordered label list and that an `x.y` key lands in the last section |
| AC-13 | S1..S5 save bar: `PUT` with `if_revision`, 409 banner + "Tải lại" | test: 409 branch exists, no optimistic mutation, retry re-reads |
| AC-14 | `SecretField` — scheme `Select` + `<scheme>://***`, body `{"$secret": …}` | test: no `type="password"` for secrets, no `<scheme>://` literal value in body, no `secret` value in JSX |
| AC-15 | 422 → `Field` error on that control; other fields keep input | test: `{code,key,field,expected}` maps to `Field` error text; `aria-describedby` wired |
| AC-16 | `theme.ts` + `themeStore.ts`, `SettingsDialog` theme control | test: `grep localStorage` in `theme.ts` = 0; `THEME_CHOICES`, `applyTheme`, `readTheme`, `writeTheme` still exported; store path used when `ui.theme` present |
| AC-17 | Focus cycle / Esc / focus return in `SettingsDialog` | `workbench_a11y.test.ts`: dialog literals, `tabIndex={-1}` initial target, keydown handler for `Escape` + Tab wrap, opener ref restore |
| AC-18 | `AuditLog.tsx` tab: `/settings/audit` pages via `next_before` | test: pagination by cursor, no offset, `StateView` empty |
| AC-19 | adoption map (all rows discharged) — `(a)` 0 hand-written state regions, `(b)` 0 hand-written state markup | `workbench_states.test.ts`: `StateView` in App/ProjectSwitcher/CommandPalette; `<p` = 0 in `App.tsx`; `settings-empty` = 0 |
| AC-20 | `StateView` loading branch, already conformant (`apps/desktop-ui/src/ui/StateView.tsx:38`) | test: `role={…}` + `aria-live={…polite…}` + `aria-busy` + spinner `aria-hidden="true"` present |
| AC-21 | `StateView` empty branch, all five screens + panes | test: `state="empty"` with `title`/`description` at each adopter; no bare empty paragraph remains |
| AC-22 | error branch → `role="alert"` + retry `Button` | test: `DEFAULT_ROLE.error = "alert"`; each error site passes an `action` |
| AC-23 | shell CSS: rail 56 / topbar 48, no horizontal overflow at 390×760 | `app_shell.test.ts` (frozen, unedited) + `check-tokens.mjs`; responsive media block untouched |
| AC-24 | tokens only, both themes | `node apps/desktop-ui/scripts/check-tokens.mjs` → contrast pairs ≥ 4.5:1 text / ≥ 3:1 border-icon, no literal colour outside tokens.css |
| AC-25 | not-UI (report, OD-4 owner qa-engineer) | measures (a) Ctrl/Cmd+K reach + shell, (b) hand-written state regions from the adoption map, (c) 390×760 overflow, (d) contrast violations = 0 |

## Risks and open decisions

| ID | Item | Owner | Design stance (carried, not decided) |
|---|---|---|---|
| OD-1 | `ui.theme` not registered by M-015 → AC-16's store path cannot be exercised end-to-end | M-015 (design/backend) | D-2 ships `ThemeStore` with the localStorage fallback; `S1` shows the theme control from the store the day the key appears; no source edit needed then |
| OD-2 | Label of the fifth Configuration Center section | business-analyst | draft label `Kỹ năng` (matches `SettingsDialog.tsx:382`); `sections.ts` holds it in one constant so a relabel is one line |
| OD-4 | AC-25 "before" baseline absent from this checkout | qa-engineer | carried unchanged; (b) is computable from the adoption map above |
| risk | lean-spec NFR table is blank, so QA-1..QA-6 targets are AC-sourced | business-analyst | targets are the AC texts; no invented number |


