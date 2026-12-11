# M-020 Workbench UX & Configuration Center — QA wave 2 validation (re-review)

- **Verdict: Pass** — battery green and every AC-1..AC-25 is pass or explicitly unverifiable-with-owner.
- **Revision:** `68d3b252fa9c2a5bffcff4848bf247b870b8475a`; `git status --porcelain -- apps/desktop-ui` empty, so the receipts below are for the reviewed bytes. Earlier receipts on `4f4b9e0` are superseded.
- No product source, oracle test or frozen test was edited by this stage. `apps/desktop-ui/tests/app_shell.test.ts` needed no change.

## 1. Executed battery

| # | Command | cwd | Exit | Counts | Receipt |
|---|---|---|---|---|---|
| 1 | `node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts` | `apps/desktop-ui` | **0** | tests 17, pass 17, fail 0, skipped 0 | `run_call_00_mPY3YC93cnqNPUoE43uF1213` |
| 2 | `node --test tests/design_tokens_contract.test.ts tests/configuration_center.test.ts tests/workbench_states.test.ts tests/workbench_a11y.test.ts` | `apps/desktop-ui` | **0** | tests 25, pass 25, fail 0, skipped 0 (5+8+6+6) | `run_call_01_ARG5r0InGMzE4ZqWuEnP4299` |
| 3 | `npm run typecheck` | `apps/desktop-ui` | **0** | `tsc --noEmit`, no diagnostics | — |
| 4 | `npm run check:tokens` | `apps/desktop-ui` | **0** | 46 files, `colour literals : 0`, 14 pairs 4.88:1–17.63:1, `OK` | — |

## 2. Earlier findings — resolution on this candidate

- **B-1 / AC-16 — closed.** The store path is real and called: `SettingsDialog.tsx:150-157` `changeTheme` keeps `applyTheme` + the localStorage mirror, then calls `persistThemeChoice`; `:96` adopts the stored row on open. `themeStore.ts:62-93` gates on the schema declaring `ui.theme`, reads the row's `revision`, PUTs with `if_revision` and retries once on 409; `:96-106` reads the row back. Verified by reading the call sites, not only the test. My earlier demand to delete the localStorage literal was partly wrong: `f070_f071_contract.test.ts:105-113` (frozen) pins that literal and design D-2 (`design/00-design-plan.md:18`) prescribes the mirror-while-OD-1 shape — the additive path is the form both permit. Residual is OD-1 only (U-5).
- **R-2 (AC-15 pending validate) — closed.** `ConfigurationCenter.tsx:77-79` `invalid = changedKeys.some((key) => validity[key] !== true)`; an unanswered dry run keeps Save disabled at `:265`.
- **Reviewer's blocking items — closed.** `.app-fallback` is CSS (`tokens.css:388-390`) with a `≤760px` override `:442-444`; no inline `gridColumn` in `App.tsx`; `CommandPalette.tsx:95-101` renders its empty state outside `role="listbox"`; `ProjectSwitcher.tsx` renders states through `StateView` with a retry, `ui-note` left only on a `<caption>` and the "Đang chọn" cell.
- **N-4 widens (Low).** SEC-R1 route B adds `DOMAIN_OWNED_KEYS` (`sections.ts:114-123`, `models.providers`/`models.bindings`) — two key literals in `settings/**`. It is an owner/read-only exception list, not a field list, so AC-11 holds; but a stale entry silently makes a key read-only and the AC-11 oracle would not catch it.
- **SEC-R2 (AC-13) — closed.** `SchemaField.containsSecret` (`:39-48`, depth-guarded) makes any structured value holding `$secret`, a `secret_ref`-shaped key or a token-shaped key render read-only (`:265-269`), so no credential locator reaches the DOM. The secret branch of AC-13 is stronger than the wave-1 oracle asserts.
- **AC-14 "không làm mất dữ liệu đã nhập"** — satisfied: the 409 reload calls `load({ keepDrafts: true })` (`ConfigurationCenter.tsx:199`) and the draft reset is gated on it (`:56-59`).
- **Re-dispatch delta: none.** The candidate was re-issued at the same revision `68d3b252f` with `apps/desktop-ui` clean; the §1 receipts are for these exact bytes and the baseline re-run reused them. No finding changed.

## 3. AC-1..AC-25 against the criterion text

**P** = passes on its own observation · **P\*** = source/contract level, render or live half named in §4 · **U** = unverifiable here with a named owner.

| AC | V | Evidence pointer |
|---|---|---|
| 1 tokens, 0 literals, ≥4.5 | P | battery #4: 0 literals, 14 pairs 4.88–17.63 |
| 2 twelve primitives, each consumed | P | `design_tokens_contract` AC-2; `Card` `AuditLog.tsx:78`, `IconButton` `SettingsDialog.tsx:176` |
| 3 theme → `data-theme`, survives reload | P | baseline `theme choice sets or clears data-theme…` (run #1) |
| 4 no legacy token names | P | `design_tokens_contract` AC-4 |
| 5 rail 56 / topbar 48 / 280-1fr-340, rail first | P | baseline + AC-5 supplement |
| 6 min window 1100×720 | P | baseline `1440x900 with a 1100x720 floor` |
| 7 Ctrl/Cmd+K palette, Enter, Esc restores | P | baseline palette test; `App.tsx` palette block |
| 8 project switcher real list | P | baseline; `ProjectSwitcher.tsx:132-155` |
| 9 390×760 no h-scroll, panes scroll alone | P\* | baseline ×2; `tokens.css:442-444`. Rendered scrollbar = U-1 |
| 10 Settings `role=dialog`/`aria-modal`, trap, no 4th column | P | baseline `settings_popup_and_provider_catalog`; `SettingsDialog.tsx:161-194` |
| 11 fields from `GET /settings/schema` | P\* | `settings.ts` `fetchSchema` → `ConfigurationCenter.tsx:51-57,68,208-219`; no field list. U-3; N-4 |
| 12 five sections in order + `Nâng cao`, none hidden | P | `sections.ts:63-79`; nav `SettingsDialog.tsx:69-77`; fallback tab always renders |
| 13 secret only `$secret`, `<scheme>://***` | P | `SchemaField.tsx:13-29,65-67,184-229`; mask badge `:213-217`. Risk R-3 |
| 14 PUT + `if_revision`, 409 banner+reload, 422 per key | P | `settings.ts:158-190,280-293`; `ConfigurationCenter.tsx:133-150,186-193` |
| 15 Save gated by dry run | P | `ConfigurationCenter.tsx:19,77-102,265` |
| 16 theme written via settings store | P\* | `themeStore.ts:62-106`; `SettingsDialog.tsx:96,150-157`. End-to-end = U-5 (OD-1) |
| 17 five sections by keyboard, trap, Esc, focus back | P\* | `SettingsDialog.tsx:69-77,96-127`; two `<aside>` in `App.tsx`. Live walk = U-2 |
| 18 audit newest first, key/scope/actor/time, `next_before` | P | `AuditLog.tsx:28-44,79-114`; service `app/settings/store.py:132` `ORDER BY id DESC` (read this revision) |
| 19 panes/popups use `StateView`, no hand-written state | P | `App.tsx:323-331`, `SettingsDialog.tsx`, `ProjectSwitcher`, `CommandPalette:95-101`; zero `empty__`/`state__` blocks |
| 20 loading: status + polite + busy + hidden spinner | P | `ui/StateView.tsx:21,37-41` |
| 21 error: alert + reason + recovery re-calling | P | `StateView.tsx:23,37,43-44`; retries at `ConfigurationCenter.tsx:170`, `AuditLog.tsx:57`, `McpConnections.tsx:312+` |
| 22 empty: status + guidance/action + live region | P | `StateView.tsx:22,38`; every empty site has description or action |
| 23 keyboard path, ring both themes, Esc restores | P\* | `workbench_a11y` AC-23 ×3; `tokens.css` `:focus-visible` 2px `var(--theme-focus)`; ring ≥3:1 (AC-24). Live = U-2 |
| 24 text ≥4.5, ring/icons ≥3 | P | battery #4 + `design_tokens_contract` AC-24 (4 focus declarations) |
| 25 four measures with before+after | P\* | after: 1 action, 0 hand-written blocks, single-column `≤760px`, 0 violations. Before column = U-4 (OD-4) |

## 4. Unverifiable here — gap and owner

| # | Claim | Owner |
|---|---|---|
| U-1 | Rendered pixels, no h-scrollbar at 390×760 (AC-9, AC-25c) | qa-engineer, `browser`/`uat-evidence-capture` on the Tauri webview |
| U-2 | Live keyboard/focus walk (AC-17, AC-23) | qa-engineer, `focus_walk` on the packaged webview |
| U-3 | AC-11 render with an unknown-key fixture | qa-engineer; a DOM runner (jsdom/vitest) is a tooling decision for user/tech-lead |
| U-4 | AC-25 "before" column, OD-4 (`ba/00-lean-spec.md:60`) | qa-engineer + user |
| U-5 | AC-16 end-to-end store write, OD-1 (`design/00-design-plan.md:122`) | M-015 registers `ui.theme`; then qa re-observes — D-2's reversal trigger says no product edit is needed |

## 5. Remaining flags

- **R-3 (Low, AC-13):** a pasted raw key with no `://` stays in the input's own value until cleared (`SchemaField.tsx:189-203,218-225`); never sent, never persisted. AC-13's own observation (masked text, wire body) holds.
- **N-3 (Low, AC-17):** the popup hand-rolls `role="dialog"`/trap rather than rendering `<Dialog>`; the oracle's "inherits the primitive" message is satisfied by the `../../ui` import. Trap logic shown correct by reading.
- **N-5 (Low, AC-24):** `check-tokens` measures roles; a status-dot fill is covered by inspection only.
- **note:** `qa/acceptance-map.json` still carries wave-1 `expected-red` rows for AC-2, AC-11..AC-19, AC-22, AC-25; flipping them is outside this stage's write scope — take the statuses from §3.

## 6. Verdict

**Pass.** Baseline 17/17, oracle 25/25, typecheck 0, `check:tokens` 0 on `68d3b252f`; 20 ACs pass outright, 6 pass at contract level with the render/live half owned above; AC-16's store path is delivered and its end-to-end observation is owned by OD-1 (M-015), and AC-25's before column by OD-4 (qa-engineer). No failing AC remains.

## 7. Acceptance-map metadata repair (gate `acceptance_criterion_deferred`)

Targeted edit only — no `status`, binding or `test_name` changed anywhere in the map:

- `AC-20` (line 24) and `AC-23` (line 27) gained `"due_stage": "utility-evidence-auditor"`. AC-20 keeps `status: "pass"`; AC-23 keeps its existing `note` about the missing `focus_walk` scenario.
- JSON re-validated by executing a scratch test that parses the file and asserts both entries: cwd the session scratch directory, `node --test acceptance_map_json.test.mjs` → **exit 0**, tests 1 / pass 1 / fail 0, printing `entries=28 due_stage=["AC-20:utility-evidence-auditor","AC-23:utility-evidence-auditor"]` (receipt `run_call_00_ET_IsP3gJ9ECXVzN8d59XWY2187`). A shell one-liner (`python -c` / `node -e`) is outside this seat's grants.
- Same-reason deferrals **not** edited, kept byte-identical per the ruling and named for routing: **AC-11** (render a fixture containing an unknown key), **AC-17** (live focus walk), **AC-25(c)** (rendered overflow at 390×760) — all need a DOM/browser runner this lane lacks. **AC-25's "before" column** defers for a different reason (OD-4 baseline absent, owner qa-engineer + user). Each can take the same `due_stage` on request.
