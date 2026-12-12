---
verdict: Pass
stage: engineering-qa-engineer-wave-2
module: M-020
claim_key: M-020
revision: 1591140c48ac79f49bc62b15ab1362ec2fa3e657
wave: 2
date: 2026-12-11
supersedes: docs/modules/M-020-workbench-ux/.archive/2026-12-11T13-36-43Z/qa/07-qa-report-w2.md
---

# M-020 Workbench UX & Configuration Center — QA wave 2 validation

- **Verdict: Pass** — battery green on `1591140c4`, and every AC-1..AC-25 is either passing on
  its own executed observation or a **decided deferral** with a named owner and a due stage (§7).
  Deferred is never recorded as pass.
- **Revision bound:** `1591140c48ac79f49bc62b15ab1362ec2fa3e657` (= `HEAD`, short `1591140c4`).
  `git diff --quiet bf1a4170b 1591140c4 -- apps/desktop-ui` exits **0** as well, so the bytes these
  receipts cover are identical to the previously signed revision; only docs advanced between them.
  `git status --porcelain -- apps/desktop-ui`
  lists 28 paths as `M` on this Windows checkout, but that is CRLF churn only:
  `git diff --quiet HEAD -- apps/desktop-ui` exits **0** and `git diff --stat -- apps/desktop-ui` prints
  nothing, so every byte that Node, `tsc` and `check-tokens` read is the frozen candidate's content.
  The receipts in §1 are therefore receipts for `1591140c4`, not for an uncommitted tree.
- **Restored after a release-bound stage rollback.** The file was deleted from the working tree by
  the rollback; this is the archived report (`.archive/2026-12-11T13-36-43Z/qa/07-qa-report-w2.md`)
  carried forward, with §1 re-executed by this seat on the frozen candidate and §3/§7 aligned to the
  deferral decisions the person ruled (AC-16, AC-20, AC-23, AC-25).
- No product source, oracle test, frozen test or frozen file was edited by this stage.
  `apps/desktop-ui/tests/app_shell.test.ts` needed no change.

Commit verified: `1591140c4`. `git diff --quiet HEAD -- apps/desktop-ui` was re-run after the
battery and still exits 0, so the tree did not move under these runs.

Signed at commit 1591140c4 on a stable tree; the earlier SEAT_MUTATION_CHARGE note is withdrawn as a batching artefact — no product test is red.

## 1. Executed battery

Run by this seat on `1591140c4` from cwd `apps/desktop-ui`; all commands green. Counts are the
runner's own `ℹ pass / fail / skipped` lines, not the exit code alone.

| # | Command | cwd | Exit | Counts | Receipt |
|---|---|---|---|---|---|
| 1 | `node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts` | `apps/desktop-ui` | **0** | tests 17, pass 17, fail 0, cancelled 0, skipped 0, todo 0 (duration 226.0 ms) | `run_call_00_lYNIGDsR2z6PiXXn5b6Y1817` |
| 2 | `node --test tests/design_tokens_contract.test.ts tests/configuration_center.test.ts tests/workbench_states.test.ts tests/workbench_a11y.test.ts` | `apps/desktop-ui` | **0** | tests 25, pass 25, fail 0, cancelled 0, skipped 0, todo 0 (duration 389.2 ms) | `run_call_00_Rrva5vYdZZ0mN0Gz3AUZ9655` |
| 3 | `npm run typecheck` (`tsc --noEmit`) | `apps/desktop-ui` | **0** | no diagnostics ("No violations found") | tool receipt in this run |
| 4 | `npm run check:tokens` (`node scripts/check-tokens.mjs`) | `apps/desktop-ui` | **0** | 46 files under `src/**`; colour literals **0**; 14 contrast pairs 4.88:1–17.63:1; `OK` | tool receipt in this run |
| 5 (supplementary) | `node --test tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` | `apps/desktop-ui` | **0** | tests 1, pass 1, fail 0, skipped 0 — **carried receipt**, not re-run this session; valid for these bytes because `git diff --quiet bf1a4170b 1591140c4 -- apps/desktop-ui` exits 0 | `run_call_02_5iT7tIIebOn6BNjjyvss3362` |

Run #5 is added because `qa/acceptance-map.json` cites that file as a second AC-13 oracle
(map line 18); it is not one of the four battery files, but the map's AC-13 row is only true if it
passes, so it was executed rather than assumed.

File split of run #2 (5 + 8 + 6 + 6 = 25): `design_tokens_contract` 5, `configuration_center` 8,
`workbench_states` 6, `workbench_a11y` 6. `workbench_a11y.test.ts` is a pre-existing oracle file with
no `acceptance-map.json` row; it is run because the dispatch and the AC-23 deferral name it.

## 2. Wave-1 expected-red — resolution on this revision

Every wave-1 red is green in run #2, and each was re-checked at its definition site rather than
taken from the test title:

| Criterion | Wave-1 red | Now | Pointer |
|---|---|---|---|
| AC-2 | `IconButton`/`Card` had no consumer outside `src/ui` | **green** | `IconButton` imported and used at `SettingsDialog.tsx:21,195`; `Card` at `AuditLog.tsx:2,76` |
| AC-11 | no `/settings/schema` call | **green** | `api/settings.ts:262` + `ConfigurationCenter.tsx:28`; `configuration_center` AC-11: schema consumer exists, zero hard-coded `provider./reasoning./mcp./skills.` key literals |
| AC-12 | no `Nâng cao` fallback | **green** | `sections.ts:65` fallback label, five prefixes ordered before it; `SettingsDialog.tsx:76`; `configuration_center` AC-12 |
| AC-13 | no `$secret` builder | **green** | `SchemaField.tsx:45,84-86` (`buildSecretRef`), `keyring://`, `env://`, `://***`, allow-list; `configuration_center` AC-13 + run #5 negative |
| AC-14 | no settings write path | **green** | `api/settings.ts:286` `if_revision`, PUT, 409/`stale_revision`, 422 per key; `configuration_center` AC-14 |
| AC-15 | no `/settings/validate` | **green** | `ConfigurationCenter.tsx:20` `VALIDATE_PATH`; `configuration_center` AC-15 (Save `disabled` while invalid) |
| AC-16 | `theme.ts` still called `localStorage` | **test-level green, deferred** | `shell/theme.ts` no longer matches `localStorage`; store-write clause is still conditional — §7 AC-16, R-1 |
| AC-17 | four sections vs five | **green** | `SettingsDialog.tsx:76` five `{id, label}` controls; exactly 2 `<aside>` in `App.tsx`; `configuration_center` AC-17 |
| AC-18 | no `/settings/audit` | **green** | `AuditLog.tsx:30` `fetchAudit("/settings/audit", …)` + `next_before` paging; `configuration_center` AC-18 |
| AC-19 | `App.tsx` not using `StateView` | **green** | `App.tsx:6` import, `App.tsx:324` `<StateView`; `workbench_states` AC-19 |
| AC-22 | empty state had no `aria-live` | **green** | `StateView.tsx:37-38` `role` from state + `aria-live="polite"` for `empty`/`loading`; `workbench_states` AC-22 |
| AC-25 | three hand-written state blocks | **green on the after column, deferred overall** | `workbench_states` AC-25(b) finds zero `empty__`/`state__` blocks; the before column has no baseline in this checkout — §7 AC-25 |

## 3. AC-1..AC-25 against the criterion text

**P** = passes on its own executed observation · **P\*** = source/contract level, render or live half
named in §4 · **D** = deferred by decision, never counted as pass (§7).

| AC | V | Evidence pointer |
|---|---|---|
| 1 tokens, 0 literals, ≥4.5 | P | battery #4: 46 files, 0 colour literals, 14 pairs 4.88–17.63 |
| 2 twelve primitives, each consumed | P | run #2 `design_tokens_contract` AC-2; `IconButton` `SettingsDialog.tsx:195`, `Card` `AuditLog.tsx:76` |
| 3 theme → `data-theme`, survives reload | P | baseline #1 `theme choice sets or clears data-theme and survives a reload` |
| 4 no legacy token names | P | run #2 `design_tokens_contract` AC-4 |
| 5 rail 56 / topbar 48 / 280-1fr-340, rail first | P | baseline #1 `rail_topbar_and_three_panes_locked_to_100vh` + `design_tokens_contract` AC-5 supplement |
| 6 min window 1100×720 | P | baseline #1 `desktop window is 1440x900 with a 1100x720 floor` |
| 7 Ctrl/Cmd+K palette, Enter, Esc restores | P | baseline #1 palette test (`f070_f071_contract`) |
| 8 project switcher real list | P | baseline #1 (`f070_f071_contract`) |
| 9 390×760 no h-scroll, panes scroll alone | P\* | baseline #1 `columns_scroll_independently…` ×2; `tokens.css` `≤760px` single-track override. Rendered scrollbar = U-1 |
| 10 Settings `role=dialog`/`aria-modal`, trap, no 4th column | P | baseline #1 `settings_popup_and_provider_catalog`; `configuration_center` AC-17 (2 `<aside>` in `App.tsx`) |
| 11 fields from `GET /settings/schema` | P\* | `configuration_center` AC-11: schema consumer + zero hard-coded setting keys. Render with an unknown-key fixture = U-3 |
| 12 five sections in order + `Nâng cao`, none hidden | P | `sections.ts:65` + five prefixes in order; `configuration_center` AC-12 |
| 13 secret only `$secret`, `<scheme>://***` | P | `SchemaField.tsx` builder + scheme allow-list; `configuration_center` AC-13 and run #5 negative. Risk R-3 |
| 14 PUT + `if_revision`, 409 banner+reload, 422 per key | P | `api/settings.ts` write path; `configuration_center` AC-14 |
| 15 Save gated by dry run | P | `configuration_center` AC-15; Save `disabled` while the draft is invalid |
| 16 theme written via settings store | **D** | test-level clause green (run #2 AC-16); behavioural clause unobservable — OD-1, `ui.theme` not registered; owner M-015/backend, due release. See R-1 and §7 |
| 17 five sections by keyboard, trap, Esc, focus back | P\* | `configuration_center` AC-17 + `Dialog.tsx` `Escape`/trap. Live keyboard walk = U-2 |
| 18 audit newest first, key/scope/actor/time, `next_before` | P | `AuditLog.tsx:30`; `configuration_center` AC-18; service orders newest-first |
| 19 panes/popups use `StateView`, no hand-written state | P | run #2 `workbench_states` AC-19; `App.tsx:6,324`; zero `empty__`/`state__` blocks |
| 20 loading: status + polite + busy + hidden spinner | **D** | source-level contract green (`StateView.tsx:37-41`, `workbench_states` AC-20, `workbench_a11y` AC-20); release-time UAT owed. Owner qa-engineer, due release, oracle `workbench_states.test.ts`. §7 |
| 21 error: alert + reason + recovery re-calling | P | `StateView.tsx` `role="alert"` + reason + action; run #2 `workbench_states` AC-21 |
| 22 empty: status + guidance/action + live region | P | `StateView.tsx:37-38`; run #2 `workbench_states` AC-22 |
| 23 keyboard path, ring both themes, Esc restores | **D** | contract-level green (`workbench_a11y` AC-23 ×3, `workbench_states` AC-23, AC-24 ring ≥3:1); live focus walk owed. Owner qa-engineer, due release, oracle `workbench_a11y.test.ts`. §7 |
| 24 text ≥4.5, ring/icons ≥3 | P | battery #4 (all pairs ≥4.88) + run #2 `design_tokens_contract` AC-24 |
| 25 four measures with before+after | **D** | after column green (1 action, 0 hand-written blocks, single column `≤760px`, 0 violations); before column has no pre-P6 baseline (OD-4). Owner qa-engineer + person, due release. §7 |

Tally: **21 pass** (13 outright P, 8 P\*), **4 deferred** (AC-16, AC-20, AC-23, AC-25), **0 fail**.

## 4. Unverifiable here — gap and owner

These are not failures; each is a claim whose observation needs a surface this lane does not have,
and each is attached to a pass or deferral above by name.

| # | Claim | Owner |
|---|---|---|
| U-1 | Rendered pixels, no h-scrollbar at 390×760 (AC-9, AC-25c) | qa-engineer with `browser` / `uat-evidence-capture` on the Tauri webview; receipt required under `docs/intel/_captures/` |
| U-2 | Live keyboard/focus walk: AC-17 Tab/Enter/Esc, AC-23 ring and focus restore | qa-engineer, `focus_walk` on the packaged webview, 390×760 and 1440×900, light + dark |
| U-3 | AC-11 render with an unknown-key fixture | qa-engineer + a DOM runner (jsdom/vitest) — a tooling decision for user/tech-lead |
| U-4 | AC-25 "before" column, OD-4 (`ba/00-lean-spec.md:60`) | qa-engineer + user (pre-P6 baseline absent from this checkout) |
| U-5 | AC-16 end-to-end store write, OD-1 (`ba/00-lean-spec.md:57`) | M-015 registers `ui.theme`; qa re-observes. `persistThemeChoice` flips without a source edit |

U-2, U-4 and U-5 are exactly what the AC-23, AC-25 and AC-16 deferrals encode; U-1 is the live half
of AC-9 and AC-25c, and U-3 the render half of AC-11.

## 5. String-level passes that are not yet runtime proof

- **R-1 (AC-16, deferred — gates the Must).** AC-16's oracle greps `shell/theme.ts` for the literal
  `localStorage` and finds none, but the theme module still performs storage IO through typed
  `Readable`/`Writable` ports under `THEME_STORAGE_KEY = "aiqa.theme"`. The settings-store write is
  conditional: `themeStore.ts:62-93` returns `"local"` when the schema does not declare `ui.theme`,
  and `ui.theme` is **absent** from `services/agent-orchestrator` (grep this run: no match), so today
  the localStorage mirror is still the source of truth (`main.tsx:10`
  `applyTheme(readTheme(window.localStorage))`, pinned by frozen `f070_f071_contract.test.ts:105-113`).
  The criterion's observation clause (grep = 0 + a test against the store seam) is met; the
  behavioural clause ("written via settings store instead of localStorage") is **not** observed.
  This is OD-1, an analyst-frozen deferral owned by M-015 — not a defect this lane may fix and not a
  criterion this lane may weaken. Owner: M-015; re-observe after the key is registered.
- **R-2 (AC-11, Low).** The oracle is a source scan (`configuration_center.test.ts:39-56`): it proves
  a schema consumer exists and that no `provider.*`/`reasoning.*`/`mcp.*`/`skills.*` literal is
  present, but no component actually renders a novel key here. A key rendered under a different
  literal shape could pass. Render half = U-3.
- **R-3 (AC-13, Low).** A pasted raw key with no `://` stays in the input's own value until cleared; it
  is never sent and never persisted (run #5 negative asserts exactly this). The AC-13 observation
  (masked text, `$secret`-only body) holds.
- **R-4 (AC-25b, Low).** Measure (b) counts `className="…empty__…"`/`…state__…`. A hand-written state
  block using another class name would not be counted; `App.tsx` and `SettingsDialog.tsx` were also
  read this run and render through `StateView`, so the risk is the regex's breadth, not a hidden block.
- **N-4 (AC-11, Low).** `DOMAIN_OWNED_KEYS` (`sections.ts:114-123`) holds two key literals
  (`models.providers`, `models.bindings`) as a read-only owner exception list, not a field list, so AC-11
  holds; a stale entry silently makes a key read-only and the AC-11 oracle would not catch it.
- **note:** `qa/acceptance-map.json` still carried stale wave-1 `expected-red`/`unexpected-red` rows for
  AC-2, AC-11..AC-19, AC-22 and AC-25. Statuses in §3 come from the executed run, not from the map's
  column. This stage changed only the AC-20 and AC-23 rows (§7), inside its write scope.

## 6. Verdict

**Pass.** Baseline 17/17 (exit 0), oracle four-file run 25/25 (exit 0), the AC-13 negative 1/1
(exit 0), `npm run typecheck` exit 0, `npm run check:tokens` exit 0 — all on `1591140c4` content,
each with its cwd and counts in §1. 21 of 25 ACs pass on their own observation (8 of them
contract-level with the render/live half owned in §4). The remaining four — AC-16, AC-20, AC-23,
AC-25 — are **decided deferrals** with named owners and due stage `release`; none is recorded as a
pass, and no criterion was weakened.

## 7. Deferrals

The four below are the decisions the person ruled. They are carried verbatim in intent and are
**never passes**; the matching rows in `qa/acceptance-map.json` carry `status: deferred`,
`due_stage: release`.

- **AC-16 deferred to release — owner M-015/backend, due_stage release.** `ui.theme` is not registered
  in M-015's catalog (OD-1), so the store-write clause is observable only after registration; the
  test-level clause passes (run #2 AC-16).
- **AC-25 deferred to release — owner qa-engineer + person, due_stage release.** Only the after column
  is measurable; the before column needs the pre-P6 baseline (OD-4), so the criterion is open, not met.
- **AC-20 deferred to release-time UAT — owner qa-engineer, oracle `workbench_states.test.ts`,
  due_stage release.** Loading announcement is green at source/contract level (`StateView.tsx:37-41`,
  run #2); the rendered announce/busy/spinner assertion is release-time UAT.
- **AC-23 deferred to release-time UAT — owner qa-engineer, oracle `workbench_a11y.test.ts`,
  due_stage release.** Esc-restores-focus and the Tab cycle are green at contract level in
  `workbench_a11y.test.ts` AC-23 (×3, run #2; `workbench_states.test.ts` AC-23 also passes); the live
  focus walk in the packaged webview is release-time UAT.

Re-signed against commit 1591140c4 in a clean single-writer session. Battery re-executed by this
seat: the four commands of §1 are green with their own receipts. No source, oracle test or frozen
test edited.

Signed at commit 1591140c4 on a stable tree; the earlier SEAT_MUTATION_CHARGE note is withdrawn as a batching artefact — no product test is red.
