---
verdict: Pass
stage: engineering-qa-engineer-release-uat
module: M-020
claim_key: M-020
revision: b89104e0d
wave: release-uat
date: 2026-12-12
supersedes: none
---

# M-020 Workbench UX & Configuration Center — QA release UAT

- **Verdict: Pass** — AC-16, AC-17, AC-20 and AC-23 are each measured on the current build and now
  `status: pass` in `qa/acceptance-map.json`; AC-25 is **STILL-DEFERRED** (after column measured,
  before column has no pre-P6 baseline — OD-4), so it stays open with its exact numbers.
- **Build under test:** `b89104e0d` (clean tree: only two untracked `docs/intel/_intake/` triage
  records). UI `http://localhost:1420` (this checkout, Vite), API `http://127.0.0.1:8791`, bearer
  `dev-local-token`. Both were already running; nothing was rebuilt or restarted.
- **Suite receipt (owner: this seat):** `node --test tests/settings_focus.test.ts
  tests/configuration_center.test.ts tests/workbench_states.test.ts tests/workbench_a11y.test.ts`
  in `apps/desktop-ui` → **22 passed, 22 total, 0 fail**, exit 0, 260 ms
  (`run_call_00_z887tiYBv8qsJHNkuQrh5799`). Includes the AC-16 case
  (`configuration_center.test.ts:101`), the AC-17 modal contract, AC-20/23 in
  `workbench_states.test.ts` / `workbench_a11y.test.ts`, and the settings focus-cycle pin
  `settings_focus.test.ts`.
- **Method note.** Every dialog interaction below used a **real click** on the rail button
  `[aria-label="Cấu hình"]` — never `element.click()` — so focus lands where a person's click puts
  it and Escape has a real opener to return to. Tab landings were recorded by a `keydown`/`focus`
  hook installed in the live page, not inferred from `document.activeElement` after the fact.

## 1. Acceptance table (agrees with `qa/acceptance-map.json`)

| AC | Status now | What was measured (2026-12-12, `b89104e0d`) |
|---|---|---|
| AC-16 Theme lives in the settings store | **pass** | Cấu hình › Giao diện, combobox changed to `Sáng`: `PUT /settings/ui.theme` → **200** (23 ms, capture `net_32bc6a2d`); fresh `GET /settings` → `ui.theme = "light"`, revision 24. Changed back to `Tối`: `PUT` 200, `GET` → `"dark"`, revision 25. `data-theme` followed both ways (`body` `rgb(246,247,248)` light / `rgb(13,16,20)` dark). OD-1 closed: `ui.theme` is registered in the live catalog (was revision 23 / `dark` at session start). |
| AC-17 Modal stays a modal, sections focusable | **pass** | 1280×720: **8/8** Tab landings inside `[role=dialog]` — × `Đóng cấu hình`, `Giao diện`, `Nhà cung cấp model`, `Suy luận`, `MCP`, `Kỹ năng`, `Nâng cao`, `Nhật ký`. 390×760: **8/8** inside, same order. `role=dialog` preserved in both runs; shell keeps its 3 panes (`explorer`/`workspace`/`inspector`), dialog is an overlay, not a fourth column. |
| AC-20 Loading announced as polite status | **pass** | Live read at 390×760: pressing `Tải lại` in Cấu hình › MCP rendered `div.ui-state.ui-state--loading` with `role=status`, `aria-live=polite`, `aria-busy=true`, spinner `.ui-state__spinner` `aria-hidden="true"`, title `Đang tải kết nối MCP` (a second block `Đang tải MCP…` carried the same five attributes). Captured by a `MutationObserver` inside the live page, so the transient block was read while rendered — the live read wave-2 owed. |
| AC-23 Esc restores focus; ring token-driven | **pass** | After each 8-Tab walk, Escape closed the dialog and `document.activeElement` became the rail button `[aria-label="Cấu hình"][aria-expanded=false]` — **not** `body`, **not** another rail button — at 1280×720, at 390×760, and again at 390×760 in light theme. Ring on that focused opener: `2px solid rgb(122,162,255)` dark (= `--theme-focus #7aa2ff`) and `2px solid rgb(37,99,235)` light (= `#2563eb`), `outline-offset: 2px`, `:focus-visible` matched. |
| AC-25 Four UX measures, before/after | **STILL-DEFERRED** | After column measured at 390×760 in both themes: `scrollWidth == clientWidth == 390`, **0 px** horizontal overflow, no element right of the viewport; rail is a horizontal icon bar `390×44` with five `40×40` icon buttons and the `Cấu hình` opener still at x=271 (icon-only, names carried by `aria-label`, so no label is crushed); at 1280×720 the rail stays the vertical list; opening Cấu hình costs **1** real click (≤ 2). Before column still absent — see §3, OD-4. |

## 2. Per-criterion detail

### AC-16 — theme preference lives in the settings store (F-072, Must)

- Changed by a user change, not by script: `select` on the combobox labelled `Giao diện` →
  `Sáng`. The page issued `PUT http://127.0.0.1:8791/settings/ui.theme` → `200` (`fetch`, 23 ms).
- Two independent oracles: the browser's own request log, and a **fresh** `GET /settings` from a
  separate HTTP client returning the persisted row (`value: "light"`, `revision: 24`,
  `source: {scope: "global"}`).
- Round trip restored the environment: `Tối` → `PUT` 200, `GET` → `dark` revision 25; a later
  re-measure (the light-theme ring check, §1 AC-23) moved it to 26/27 and left it back at `dark`.
- `configuration_center.test.ts` AC-16 (no `localStorage` in `theme.ts`, store-backed
  `readTheme`/`writeTheme`) is green in the suite receipt.
- OD-1, which blocked this AC through wave 2, is closed by the M-015 registry change: the live
  catalog lists `ui.theme` as an `enum` with `is_set: true`.

### AC-17 — the popup stays a modal and its sections are focusable

- Two runs, one per breakpoint, both opened by a real click on the rail `Cấu hình` button.
- The Tab hook recorded the landing after every press; the sequence is the dialog's own reading
  order and wraps inside the dialog — no landing reached the page behind it or the close button
  rendered outside the `[role=dialog]` element.
- Dialog identity preserved (`[role=dialog]`, one instance), and the shell's three panes are still
  the three grid areas; the dialog is an overlay (fixed), so it adds no column.

### AC-20 — the loading block, read live

- Wave 2 deferred this because the loading state lasts milliseconds and the earlier lane had no
  live read. This run installed a `MutationObserver` on the live document before triggering the
  reload, so every element that ever had `aria-busy="true"` was snapshotted with its attributes.
- Result: two renderings of `div.ui-state.ui-state--loading` (one with title `Đang tải kết nối MCP`
  from the section, one with `Đang tải MCP…` from the connection list), each with `role=status`,
  `aria-live=polite`, `aria-busy=true`, and `.ui-state__spinner` `aria-hidden="true"`.
- This agrees with the source contract (`apps/desktop-ui/src/ui/StateView.tsx:35-45`) and with the
  recorded DOM read in `docs/intel/_tests/_results/suite.json` (3 passes, 1 skipped at 390 light).

### AC-23 — Escape returns focus to the opener; ring follows the token

- The false FAIL of the previous campaign came from `element.click()`, which leaves focus on
  `body`; Escape then lands on `body`. This run used real clicks, so the opener genuinely held
  `:focus-visible` and both rings were readable from the focused control.
- Both themes measured: dark `#7aa2ff`, light `#2563eb` — exactly `--theme-focus`
  (`src/styles/tokens.css:46`, `:121`, `:194`) consumed by the global `:focus-visible` rule
  (`tokens.css:220-223`), so the ring is token-driven, not a literal.

## 3. AC-25 and the open OD-4 baseline

AC-25 asks for a table in which **each** of the four numbers has a before and an after value,
produced by the same scenario. The after column is now fully measured on this build (§1). The
before column is not obtainable in this checkout:

- The pre-P6 baseline (OD-4) is not stored anywhere in `docs/`; `07-qa-report-w2.md` records the
  same gap, and the only pre-fix observation is qualitative (JOURNAL 2026-12-10: at 390 px the
  project button was crushed and the status pill was clipped).
- Producing rendered before values for (a) and (c) would need the pre-P6 build checked out and
  served — `apps/**` is outside this seat's write scope, and switching the shared dev server to
  another revision would be a change to the running system under test.

Recording AC-25 as `pass` on the after column alone would soften the criterion, which is worse
than an open one, so it stays `deferred` with its measurements and one decision outstanding:

> **Decision owed (business-analyst / person, OD-4):** either supply the pre-P6 measurement
> baseline so the before column can be filled, or explicitly accept the after column as the
> release record for AC-25 and drop the before/after requirement from the criterion text.

## 4. Gaps and observations (not blockers for the four flipped criteria)

- **`note:` AC-25's before column (above).** Only blocker left against the M-020 release gate for
  this seat's criteria; it is a specification/baseline decision, not a product defect.
- **`note:` English schema copy in the advanced sections.** Cấu hình › MCP and › Nâng cao still
  render the raw catalog descriptions (`mcp_connections`, `mcp_policy`, "Rule order is
  ascending…", the `/settings/schema`-derived text). It is the "technical text" the parent
  reported; outside AC-16/17/20/23/25, so recorded for the F-072 owner rather than measured here.
- **`note:` The connection pill is ellipsised at 390 px** (`Máy chủ: Đã …`), by design of the
  phone-width rule; the accessible text is complete (`Máy chủ: Đã kết nối` in the tree), and the
  rail no longer disappears — that is the bebb406eb fix holding.
- **`risk:` The suite files are contract-level oracles** (`workbench_a11y.test.ts` pins the markup
  contract, not a render). The rendered proof for AC-17/20/23 therefore rests on this report's
  browser runs; a future change to `StateView`/`Dialog` markup needs a fresh live read, not just
  the contract test.
- **`assumption:` "8/8 contained" was judged on the `keydown`-then-`focus` landing** captured in
  the page (a `setTimeout(0)` after each Tab), which is the settled focus target, not a
  mid-transition state. Overturnable by anyone who prefers an OS-level focus trace.
- `typecheck`/`build` were not re-run: this seat only measured, no source changed. The owning
  seat for those gates is the frontend developer seat (`868e455dc`, `51973e901`, `bebb406eb` were
  committed by it with its own receipts).

## 5. Journal line (author: qa-engineer release UAT; `docs/JOURNAL.md` is outside this seat's write scope)

> 2026-12-12 — M-020 release UAT on `b89104e0d`: AC-16, AC-17, AC-20, AC-23 measured PASS on the
> live build (theme round trip `PUT /settings/ui.theme` 200 + fresh `GET`; 8/8 Tab inside the
> dialog at 1280×720 and 390×760; Esc returns focus to the rail opener with a token-driven 2 px
> ring in both themes; loading block read live as `role=status aria-live=polite aria-busy=true`
> with an `aria-hidden` spinner). AC-25 stays deferred: after column measured (390 px, 0 px
> horizontal overflow, icon-bar rail, 1 click to open), before column has no pre-P6 baseline
> (OD-4) — decision owed by business-analyst/person.

## 6. Environment left as found

Theme restored to `Tối` (`GET /settings` → `ui.theme = "dark"`, revision 27), dialog closed, focus
on the rail `Cấu hình` opener, viewport emulation released with the tab. No source file, no
`_state.md`, and no `docs/intel/**` file was modified; `07-qa-report-w2.md` was read only.
