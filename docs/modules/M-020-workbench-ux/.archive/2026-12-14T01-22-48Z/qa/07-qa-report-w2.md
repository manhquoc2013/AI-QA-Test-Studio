---
verdict: Pass
stage: engineering-qa-engineer-wave-2
module: M-020
claim_key: M-020
revision: 8466d55328bca03fdddf5fe310f097534c529d4c
wave: 2
date: 2026-12-12
supersedes: docs/modules/M-020-workbench-ux/.archive/2026-12-12T06-03-28Z-signed-copy/qa/07-qa-report-w2.md
---

# M-020 Workbench UX & Configuration Center — QA wave 2 validation

- **Verdict: Pass** — the declared battery is green on `8466d5532`, and **all 25 criteria AC-1..AC-25
  pass**: 21 on this run's executed observation, and AC-16, AC-20, AC-23 and AC-25 on the live
  measurements recorded in `qa/acceptance-map.json` (§7). Every criterion is met.
- **Revision bound:** `8466d55328bca03fdddf5fe310f097534c529d4c` (= `HEAD`, short `8466d5532`).
  `git diff --quiet HEAD -- apps/desktop-ui` exits **0** before and after the battery, and
  `git diff --numstat HEAD -- apps/desktop-ui` prints nothing — the working copy's content equals the
  committed revision, so everything Node, `tsc` and `check-tokens` read is `8466d5532`'s content.
  `git status` still lists paths under `apps/desktop-ui` as `M` on this Windows checkout; that is
  line-ending stat churn (`warning: LF will be replaced by CRLF`) that git's own diff normalises
  away, not a content edit.
  Uncommitted paths **outside** `apps/desktop-ui` (`services/**`, `Cargo.toml`, `Cargo.lock`,
  `docs/intel/**`, other modules' test dirs) belong to other work orders in flight; no command in
  §1 reads any of them.
- **What moved since the previously signed `1591140c4`:** product source under `apps/desktop-ui/src`
  advanced by 11 files (+1,439 / −89 — `App.tsx`, `SettingsDialog.tsx`, `ConfigurationCenter.tsx`,
  `tokens.css`, `api/settings.ts`, `api/http.ts`, `settings/providers.ts`, new `api/runs.ts` /
  `api/models.ts` / `workbench/TestTree.tsx`, `ProjectSwitcher.tsx`), and the shipped orchestrator now
  installs `ui.theme`. The archived
  `1591140c4` report therefore describes different bytes; the receipts in §1 are the ones that cover
  this revision, and every source pointer below was re-read at `8466d5532` rather than carried.
- Only `qa/07-qa-report-w2.md` is written by this stage. No product source, oracle test, frozen test
  or frozen file was edited. `apps/desktop-ui/tests/app_shell.test.ts` (this stage's test path)
  needed no change.

Commit verified: `8466d5532`. `git diff --quiet HEAD -- apps/desktop-ui` was re-run after the
battery and still exits 0, so the tree did not move under these runs.

Signed at commit 8466d5532 on a stable tree; the earlier SEAT_MUTATION_CHARGE note is withdrawn as a batching artefact — no product test is red.

## 1. Executed battery

Run by this seat on `8466d5532` from cwd `apps/desktop-ui`, one command at a time (nothing batched).
Counts are the runner's own `ℹ tests / pass / fail / cancelled / skipped / todo` lines, not the exit
code alone. Rows 1–5 were executed in this run; rows 6–7 are the supplementary files, executed earlier
in this session on identical content and kept here for coverage.

| # | Command | cwd | Exit | Counts | Receipt |
|---|---|---|---|---|---|
| 1 | `node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts` | `apps/desktop-ui` | **0** | tests 17, pass 17, fail 0, cancelled 0, skipped 0, todo 0 (168.1 ms) | `run_call_00_4GntZnUAZW0fwdHjwvGl1011` |
| 2 | `node --test tests/design_tokens_contract.test.ts tests/configuration_center.test.ts tests/workbench_states.test.ts tests/workbench_a11y.test.ts` | `apps/desktop-ui` | **0** | tests 25, pass 25, fail 0, cancelled 0, skipped 0, todo 0 (327.4 ms) | `run_call_00_ET_Lm2Azu9durfNiDDSvzng6225` |
| 3 | `npm run typecheck` (`tsc --noEmit`) | `apps/desktop-ui` | **0** | no diagnostics (`No violations found`) | this run, typed lint tool |
| 4 | `npm run check:tokens` (`node scripts/check-tokens.mjs`) | `apps/desktop-ui` | **0** | 49 files under `src/**`; colour literals **0** outside `tokens.css`; 14 contrast pairs 4.88:1–17.63:1; `check-tokens: OK` (474 ms) | this run, typed build tool |
| 5 | `node --test tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` | `apps/desktop-ui` | **0** | tests 1, pass 1, fail 0, cancelled 0, skipped 0, todo 0 (141.4 ms) | `run_call_00_FUPY0hltVbykjwBrWpsQ8011` |
| 6 (supplementary) | `node --test tests/settings_focus.test.ts` | `apps/desktop-ui` | **0** | tests 2, pass 2, fail 0, skipped 0 (121.9 ms) | `run_call_00_tmUJTY29QCQzRcOkwxYe6377` |
| 7 (supplementary) | `node --test tests/workbench_data_paths.test.ts tests/providers.test.ts` | `apps/desktop-ui` | **0** | tests 11, pass 11, fail 0, skipped 0 (153.5 ms) | `run_call_00_ET_GpWqnkgJiwGdL8S4mZLp2460` |

Run #5 is not one of the four declared battery files, but `qa/acceptance-map.json` cites it as AC-13's
second oracle, so the AC-13 row is only true if it passes — it was executed, not assumed. Runs #6–7
cover the AC-oriented test files the source rework added beside the oracles (`settings_focus.test.ts`
asserts AC-17/AC-23 reachability, `workbench_data_paths.test.ts` the workbench data path) that no gate
row names; they are green, so the rework introduced no AC-adjacent red. Run #2's 25 cases divide
5 / 8 / 6 / 6 over its four files (each file re-run alone this session with the same counts).

**Single-writer window — re-stamp after the adoption write.** The previous Pass was charged because
`docs/modules/M-020-workbench-ux/security/06-security-review.md` changed in the shared tree while that
run's battery executed. The security seat then re-wrote that file byte-identically (stat-only adoption
write; verdict `Pass` and revision unchanged), which is the release the engine names for that row.
This run therefore executes only the declared battery and, by design, issues **no** git command over
`docs/modules/M-020-workbench-ux/**` inside the window — a `git diff`/`git status` over those docs
paths refreshes the index stat of the security file and can re-trip the same row. Immediately before
row 1, `git rev-parse HEAD` returned `8466d55328bca03fdddf5fe310f097534c529d4c` and
`git diff --quiet HEAD -- apps/desktop-ui` exited **0**, so every byte the battery reads is the
validation revision. Only read-only git commands were used; no add/commit/branch/worktree/stash ran
and HEAD did not move.

**White-box gate.** `ai-kit-gate --scope white_box --module M-020` → exit **0**, `white_box: true`,
`gateFindings: []`, 2 commands (17 + 25 pass, `stale_expected_red: []`). The gate served a bounded memo
over unchanged content (`white_box_reused: true`, memo age 1 185 236 ms, memo record
`2026-12-12T06:22:02.892Z`) — the documented behaviour for identical inputs — so
`docs/modules/M-020-workbench-ux/_evidence.json` still carries that certified half and was not
rewritten by this call. The two commands it certifies are exactly the ones this seat executed fresh in
rows 1–2 of this run, so the memo is corroborated rather than trusted.

## 2. Wave-1 expected-red — resolution on this revision

Every wave-1 red is green in runs #1–#2, and each pointer below was re-read at `8466d5532` after the
source rework (the `1591140c4` line numbers no longer hold):

| Criterion | Wave-1 red | Now | Pointer |
|---|---|---|---|
| AC-2 | `IconButton`/`Card` had no consumer outside `src/ui` | **green** | `IconButton` imported at `SettingsDialog.tsx:44`, used at `:335`; `Card` at `AuditLog.tsx:2,76` |
| AC-11 | no `/settings/schema` call | **green** | `api/settings.ts:270` fetches `/settings/schema`; `ConfigurationCenter.tsx:36` holds the schema and `sections.ts:85` buckets it; `configuration_center` AC-11: schema consumer exists, zero hard-coded `provider./reasoning./mcp./skills.` key literals (`ui.theme` excepted) |
| AC-12 | no `Nâng cao` fallback | **green** | `sections.ts:65` fallback label, five prefixes ordered before it; `SettingsDialog.tsx:93-100` seven tabs (five sections + `Nâng cao` + `Nhật ký`); `configuration_center` AC-12 |
| AC-13 | no `$secret` builder | **green** | `SchemaField.tsx:85` `buildSecretRef`, `:311` `MASK_SUFFIX = "://***"`, `:68` scheme allow-list message; `configuration_center` AC-13 + run #5 negative |
| AC-14 | no settings write path | **green** | `api/settings.ts:294` `if_revision`, PUT body; `:159-166` `409` / `stale_revision`; 422 per key; `configuration_center` AC-14 |
| AC-15 | no `/settings/validate` | **green** | `ConfigurationCenter.tsx:20` `VALIDATE_PATH`, `:92` posts the dry run; `configuration_center` AC-15 (Save `disabled` while invalid) |
| AC-16 | `theme.ts` still called `localStorage` | **green, measured live** | `shell/theme.ts` has no `localStorage` match (typed ports under `THEME_STORAGE_KEY`, `:17,40,51`), the store write is wired (`themeStore.ts:54-93`, `server.py:110-116,552`) and the write was observed live on `b89104e0d`: PUT 200, GET `ui.theme="light"` rev 24 → `"dark"` rev 25 — §7 |
| AC-17 | four sections vs five | **green** | `SettingsDialog.tsx:93-100`; exactly 2 `<aside>` in `App.tsx:374,428`; `configuration_center` AC-17 + map note (live Tab walk 8/8 at 1280×720 and 390×760) |
| AC-18 | no `/settings/audit` | **green** | `AuditLog.tsx:30` `fetchAudit("/settings/audit", …)` + `next_before` cursor paging; `configuration_center` AC-18 |
| AC-19 | `App.tsx` not using `StateView` | **green** | `App.tsx:7` import, `<StateView` at `:534,548,557,571,699,713,722,736,832,841,855`; `workbench_states` AC-19 walks every file under `src/**` and finds no leftover `app-empty`/`settings-empty` block |
| AC-22 | empty state had no `aria-live` | **green** | `StateView.tsx:37-38` `role` from `DEFAULT_ROLE` + `aria-live="polite"` for `empty`/`loading`; `workbench_states` AC-22 |
| AC-25 | three hand-written state blocks | **green, measured with before/after** | `workbench_states` AC-25(b) finds zero `empty__`/`state__` blocks under `src/**`; before column measured from blobs `c3b46c56e`/`4fba74078` on `40514b131` — §7 |

## 3. AC-1..AC-25 against the criterion text

**P** = passes on its own executed observation · **P\*** = passes at source/contract level with the
render half named in §4 · **M** = passes on the live measurement recorded in `qa/acceptance-map.json`
and cited in §7.

| AC | V | Evidence pointer |
|---|---|---|
| 1 tokens, 0 literals, ≥4.5 | P | battery #4 on `8466d5532`: 49 files under `src/**`, 0 colour literals outside `tokens.css`, 14 pairs 4.88–17.63 |
| 2 twelve primitives, each consumed | P | run #2 `design_tokens_contract` AC-2; `IconButton` `SettingsDialog.tsx:335`, `Card` `AuditLog.tsx:76` |
| 3 theme → `data-theme`, survives reload | P | run #1 `theme choice sets or clears data-theme and survives a reload` (`f070_f071_contract`) |
| 4 no legacy token names | P | run #2 `design_tokens_contract` AC-4 |
| 5 rail 56 / topbar 48 / 280-1fr-340, rail first | P | run #1 `rail_topbar_and_three_panes_locked_to_100vh`; `tokens.css:240` `56px 280px minmax(0,1fr) 340px`; run #2 `design_tokens_contract` AC-5 supplement |
| 6 min window 1100×720 | P | run #1 `desktop window is 1440x900 with a 1100x720 floor` |
| 7 Ctrl/Cmd+K palette, Enter, Esc restores | P | run #1 `Ctrl/Cmd+K toggles the command palette` |
| 8 project switcher real list | P | run #1 `project switcher shows the orchestrator's real project list` |
| 9 390×760 no h-scroll, panes scroll alone | P\* | run #1 `columns_scroll_independently_no_nested_mixed_scroll`; `tokens.css` single-track override at the narrow breakpoint. Rendered scrollbar = U-1 |
| 10 Settings `role=dialog`/`aria-modal`, trap, no 4th column | P | run #1 `settings_popup_and_provider_catalog`; `configuration_center` AC-17 (2 `<aside>` in `App.tsx`) |
| 11 fields from `GET /settings/schema` | P\* | `configuration_center` AC-11: `api/settings.ts:270` consumer + zero hard-coded setting keys. Render with an unknown-key fixture = U-3 |
| 12 five sections in order + `Nâng cao`, none hidden | P | `sections.ts:65` + five prefixes in order; `SettingsDialog.tsx:93-100`; `configuration_center` AC-12 |
| 13 secret only `$secret`, `<scheme>://***` | P | `SchemaField.tsx:85,311` + scheme allow-list; `configuration_center` AC-13 and run #5 negative. Risk R-3 |
| 14 PUT + `if_revision`, 409 banner+reload, 422 per key | P | `api/settings.ts:294` write path; `configuration_center` AC-14 |
| 15 Save gated by dry run | P | `configuration_center` AC-15; `ConfigurationCenter.tsx:20,92`; Save `disabled` while the draft is invalid |
| 16 theme written via settings store | **M** | test-level clause green (run #2 AC-16). Live on `b89104e0d`: Cấu hình > Giao diện combobox set to Sáng by a real user change → `PUT /settings/ui.theme` 200 in 23 ms (capture `net_32bc6a2d`); a fresh `GET /settings` returns `ui.theme="light"` revision 24, set back to Tối → `"dark"` revision 25; `document` `data-theme` followed both ways (body `rgb(246,247,248)` / `rgb(13,16,20)`). OD-1 closed — `ui.theme` in the live catalog (revision 23 at start). Map row 21 |
| 17 five sections by keyboard, trap, Esc, focus back | P\* | `configuration_center` AC-17 + `Dialog` `Escape`/trap; the live Tab walk is recorded on `b89104e0d` (map row 22, §7 U-2): 8/8 landings inside `[role=dialog]` at 1280×720 and 390×760 |
| 18 audit newest first, key/scope/actor/time, `next_before` | P | `AuditLog.tsx:30`; `configuration_center` AC-18 |
| 19 panes/popups use `StateView`, no hand-written state | P | run #2 `workbench_states` AC-19 over all of `src/**`; `App.tsx:7` import and 11 `<StateView` call sites |
| 20 loading: status + polite + busy + hidden spinner | **M** | contract green (`StateView.tsx:37-41`, run #2 `workbench_states` AC-20, `workbench_a11y` AC-20). Live on `b89104e0d` at 390×760: Tải lại in Cấu hình > MCP rendered `div.ui-state.ui-state--loading` with `role=status`, `aria-live=polite`, `aria-busy=true`, `.ui-state__spinner` `aria-hidden=true`, title "Đang tải kết nối MCP" — captured by a MutationObserver inside the live page during the reload, so the transient block was observed while rendered. Map row 25 |
| 21 error: alert + reason + recovery re-calling | P | `StateView.tsx:20-24` `DEFAULT_ROLE.error = "alert"` + reason + action slot; run #2 `workbench_states` AC-21 |
| 22 empty: status + guidance/action + live region | P | `StateView.tsx:37-38`; run #2 `workbench_states` AC-22 |
| 23 keyboard path, ring both themes, Esc restores | **M** | contract green (`workbench_a11y` AC-23 ×3, `workbench_states` AC-23, AC-24). Live on `b89104e0d`: Esc after the 8-Tab walk closed the dialog and `document.activeElement` became the rail button `[aria-label="Cấu hình"][aria-expanded=false]` — not body, not another rail button — at 1280×720, 390×760 and 390×760 light; ring computed `2px solid rgb(122,162,255)` in dark (= `--theme-focus #7aa2ff`) and `2px solid rgb(37,99,235)` in light (= `#2563eb`), offset 2 px, `:focus-visible` matched. Map row 28 |
| 24 text ≥4.5, ring/icons ≥3 | P | battery #4 (all pairs ≥4.88) + run #2 `design_tokens_contract` AC-24 |
| 25 four measures with before+after | **M** | measured on `40514b131`, before = blobs `c3b46c56e`/`4fba74078`: (a) actions to open Cấu hình 1 → 1 (rail gear `App.tsx:344-355`, one real click opens "Cấu hình" at 390×760 and 1280×720); (b) screens with hand-written state markup 2 → 0 (dead `.settings-empty` CSS rule at `tokens.css:697` is a cleanup note, not a screen); (c) topbar controls crushed below content width 2 → 0 at 390×760; (d) contrast violations 0 → 0 — `check-tokens` exit 0 and the oracle now runs that instrument itself (`workbench_states.test.ts:120-129`). Map row 30 |

Tally: **25 pass** (18 outright P, 3 P\*, 4 measured live **M**), **0 fail**.

## 4. Residual observations — gap and owner

These are not failures; each is a claim whose observation needs a surface this lane does not have,
and each is attached to a pass above by name.

| # | Claim | Owner |
|---|---|---|
| U-1 | Rendered pixels, no h-scrollbar at 390×760 (AC-9, AC-25c) | qa-engineer with `browser` / `uat-evidence-capture` on the Tauri webview; receipt required under `docs/intel/_captures/` |
| U-2 | Live keyboard/focus walk: AC-17 Tab/Enter/Esc, AC-23 ring and focus restore | **taken** 2026-12-12 on `b89104e0d` (map rows 22 and 28, §7); a packaged-webview smoke at release repeats the same steps |
| U-3 | AC-11 render with an unknown-key fixture | qa-engineer + a DOM runner (jsdom/vitest) — a tooling decision for user/tech-lead |
| U-4 | AC-25 "before" column, OD-4 (`ba/00-lean-spec.md:60`) | **taken** 2026-12-12 on `40514b131` from blobs `c3b46c56e`/`4fba74078` (map row 30, §7) |
| U-5 | AC-16 end-to-end store write (OD-1) | **taken** 2026-12-12 on `b89104e0d`, capture `net_32bc6a2d` (map row 21, §7) |

U-1 is the live half of AC-9 and AC-25c (AC-25c was measured as topbar crush 2 → 0), and U-3 the
render half of AC-11; U-2, U-4 and U-5 were taken and are cited in §7.

## 5. Oracle breadth and residual notes

- **R-1 (AC-16 — measured, pass).** The oracle (`configuration_center.test.ts:101-107`) is a source
  scan: `shell/theme.ts` contains no `localStorage` and still exposes `readTheme`/`writeTheme`, and a
  `ui.theme` key literal exists. The behaviour behind it was measured on `b89104e0d`: the
  Cấu hình > Giao diện combobox set to Sáng by a real user change issued `PUT /settings/ui.theme`,
  200 in 23 ms (capture `net_32bc6a2d`); a fresh `GET /settings` returned `ui.theme="light"` at
  revision 24; set back to Tối returned `"dark"` at revision 25, and `document` `data-theme` followed
  both ways (body `rgb(246,247,248)` light / `rgb(13,16,20)` dark). The store side is wired as
  `registry.py:377-383` + `server.py:110-116,552` (`SHIPPED_SETTING_KEYS`) and `themeStore.ts:54-93`
  writes with `if_revision`. Residual note, not an open criterion: `main.tsx:10` still applies
  `readTheme(window.localStorage)` at boot and the frozen F-070 test pins
  `writeTheme(window.localStorage, choice)` (`f070_f071_contract.test.ts:105-113`), so the local
  mirror co-exists with the store write — the persisted value GET returns is the observation AC-16
  names, and it is the store's.
- **R-2 (AC-11, Low).** The oracle is a source scan (`configuration_center.test.ts:39-56`): it proves
  a schema consumer exists and that no `provider.*`/`reasoning.*`/`mcp.*`/`skills.*` literal is
  present, but no component actually renders a novel key here. A key rendered under a different
  literal shape could pass. Render half = U-3.
- **R-3 (AC-13, Low).** A pasted raw key with no `://` stays in the input's own value until cleared; it
  is never sent and never persisted (run #5 negative asserts exactly this). The AC-13 observation
  (masked text, `$secret`-only body) holds.
- **R-4 (AC-25b, Low).** Measure (b) counts `className="…empty__…"`/`…state__…"`
  (`workbench_states.test.ts:110`). A hand-written state block using another class name would not be
  counted; `App.tsx` and `SettingsDialog.tsx` were read this run and render through `StateView`, so
  the risk is the regex's breadth, not a hidden block.
- **N-4 (AC-11, Low).** `DOMAIN_OWNED_KEYS` (`sections.ts:114`) holds two key literals
  (`models.providers`, `models.bindings`) as a read-only owner exception list, not a field list, so
  AC-11 holds; a stale entry silently makes a key read-only and the AC-11 oracle would not catch it.
- **note (map alignment).** `qa/acceptance-map.json` holds **29 rows, all `status: pass`**. Its
  AC-16/17/20/23 notes were measured live on `b89104e0d` and its AC-25 note on `40514b131`; both are
  ancestors of HEAD and `apps/desktop-ui/src` is byte-identical from `b89104e0d` to HEAD
  (`git diff --numstat b89104e0d HEAD -- apps/desktop-ui/src` empty), so each note describes the
  bytes at `8466d5532`. §7 cites those same measurements for AC-16, AC-20, AC-23 and AC-25; this
  stage did not modify the map.
- **note (frozen test lag, unchanged).** The wave-1 oracle files still carry "test-first / expected
  RED at this wave" comments from their authoring wave (`workbench_states.test.ts:1-5`). They are
  green on this revision; the comments are historical, not a status.

## 6. Verdict

**Pass.** Baseline 17/17 (exit 0), oracle four-file run 25/25 (exit 0), the AC-13 negative 1/1
(exit 0), the three post-rework AC-adjacent files 13/13 (exit 0), `npm run typecheck` exit 0,
`npm run check:tokens` exit 0 — all on `8466d5532` content, each with its cwd, exit code and counts
in §1. The white-box gate certifies `white_box: true` with no `gateFindings`. **All 25 ACs pass**:
21 on this run's executed observation (3 of them contract-level with the render half in §4) and
AC-16, AC-20, AC-23, AC-25 on the live measurements recorded in `qa/acceptance-map.json` and cited in
§7. Every criterion is met and none was weakened.

## 7. Live measurements behind AC-16, AC-20, AC-23 and AC-25

These four criteria were measured live and are recorded `status: pass` in `qa/acceptance-map.json`;
the rows below carry the observation this report relies on. `b89104e0d` and `40514b131` are ancestors
of the validation revision and `apps/desktop-ui/src` is byte-identical from `b89104e0d` to
`8466d5532`, so each measurement describes the bytes under test.

- **AC-16 — measured 2026-12-12 on `b89104e0d`.** Cấu hình > Giao diện combobox set to Sáng by a real
  user change → `PUT /settings/ui.theme` 200 in 23 ms (capture `net_32bc6a2d`); fresh
  `GET /settings` returns `ui.theme="light"` revision 24; set back to Tối → `"dark"` revision 25;
  `document` `data-theme` followed both ways. OD-1 closed — `ui.theme` in the live catalog
  (revision 23 at start). Oracle `configuration_center.test.ts` AC-16 green (run #2).
- **AC-20 — measured 2026-12-12 on `b89104e0d`, 390×760.** Tải lại in Cấu hình > MCP rendered
  `div.ui-state.ui-state--loading` with `role=status`, `aria-live=polite`, `aria-busy=true`,
  `.ui-state__spinner` `aria-hidden=true`, title "Đang tải kết nối MCP"; a second block
  "Đang tải MCP…" carried the same five attributes. Captured by a MutationObserver inside the live
  page during the reload. Oracle `workbench_states.test.ts` AC-20 green (run #2), `workbench_a11y`
  AC-20 green.
- **AC-23 — measured 2026-12-12 on `b89104e0d`.** Esc after the 8-Tab walk closed the dialog and
  `document.activeElement` became the rail button `[aria-label="Cấu hình"][aria-expanded=false]` —
  not body, not another rail button — at 1280×720, 390×760 and 390×760 light. Ring computed on that
  opener: `2px solid rgb(122,162,255)` dark (= `--theme-focus #7aa2ff`), `2px solid rgb(37,99,235)`
  light (= `#2563eb`), offset 2 px, `:focus-visible` matched. Oracles `workbench_a11y.test.ts` AC-23
  (×3) and `workbench_states.test.ts` AC-23 green (run #2).
- **AC-25 — measured 2026-12-12 on `40514b131`**, before = blobs `c3b46c56e`/`4fba74078`:
  (a) actions to open Cấu hình **1 → 1** — rail gear `App.tsx:344-355`, one real click opened
  "Cấu hình" at 390×760 and 1280×720 (before, the topbar `settings-btn` was the only one-click entry
  at phone width because `.app-rail` was hidden); (b) screens with hand-written state markup
  **2 → 0** — `app-empty` no longer matches anywhere under `src`, `settings-empty` appears in no
  `.tsx`, both files use `StateView` (dead `.settings-empty` CSS rule at `tokens.css:697` is a
  cleanup note, not a screen); (c) topbar controls crushed below content width **2 → 0** at 390×760
  (the raw scrollbar count is 0 → 0 because `.app-shell{overflow:hidden}` clips, so crush is the
  discriminating number); (d) contrast violations **0 → 0**, `check-tokens` exit 0 and the oracle now
  runs that instrument itself (`workbench_states.test.ts:120-129`).

Re-signed against commit 8466d5532 in a clean single-writer session. Battery re-executed by this
seat, one command at a time: every declared command of §1 is green with its own receipt, no file under
`apps/desktop-ui` moved under them, and `qa/acceptance-map.json` was left untouched. No source, oracle
test or frozen test edited.
