# M-020 Workbench UX — UAT of AC-17 / AC-20 / AC-23

Campaign key `m020`. Test manager's report on the three criteria that were keeping M-020 from release.
Suite: `docs/intel/_tests/suite.json` (revision 7, 20 cases — 12 M-020 + 8 M-002). Stamped results:
`docs/intel/_tests/_results/suite.json`; run history `docs/intel/_tests/_results/suite/`.

## 1. What was run, on what

| Run | Scope | Target | Cases | Stamped outcome |
|---|---|---|---|---|
| `agent-9455d7b9-649a-463b-9417-0693aa9194bd` | 12 (first pass) | localhost:1420 | 12 | 0 pass, 11 fail, 1 skip |
| `agent-ab015fe8-a2c4-4db0-88f2-4de7fe98d717` | 12 (repaired openers) | localhost:1420 | 12 | 0 pass, 4 fail, 8 skip (engine: 2 fail, 8 skip, 2 error) |
| `agent-ffda2b6e-3036-4cd6-8200-34bc76212804` | 4 AC-20 | **localhost:1421** (hang-API instance) | 4 | **3 pass, 1 error** — build `external-17b5a9b64f35` |
| `agent-cbb01fdb-64e7-4731-99e8-ea615c407b7f` | 8 AC-17 + AC-23 | localhost:1420 | 8 | 0 pass, 5 fail, 3 skip — build `external-a920ec4b12be` |

Provenance and limits of the evidence:

- The served app is the session checkout (`turn-worktree/…/apps/desktop-ui`, Vite PID 39724 at the time of run 3/4), **not** `D:\Works\Tools\AI-QA-Test-Studio` — port 1420 was already held by that Vite process when bring-up started, and no second instance could bind 1420 (`strictPort`). The orchestrator is `python -m app.api.server` PID 23188.
- The peer build lane committed to the served checkout **during** the runs (`e078b31c9` dropped the topbar Cấu hình button mid-run 1; `568cd976b` changed App.tsx during run 2 and crashed the page once with `TextInput is not defined`). Every run therefore carries its own build label; results from different labels are not added together.
- AC-20 was measured on a second instance of the same source (`http://localhost:1421`) whose `VITE_QA_ORCH_PORT` points at a blackhole port (`127.0.0.1:8799`, accepts and never answers), so the loading state is observable instead of flashing for a few milliseconds. Without it the loading state cannot be caught: the governed runner may not execute page script and `route` has no latency control.
- The governed runner **cannot read computed styles**: `evaluate` is refused in the campaign sandbox and `inspect` exposes box/visibility/contrast only, not `outline-*`. The focus-ring claim below is therefore evidenced by (a) the visible ring in the stamped screenshot in each theme and (b) the token/rule in source (`apps/desktop-ui/src/styles/tokens.css:220-223`, `:46`, `:121`), not by a live `getComputedStyle` value. This is a measurement gap, not a softened criterion.

## 2. Criterion by criterion

### AC-20 — loading announced as polite status, `aria-busy`, hidden spinner → **PROVEN**

Proven on build `external-17b5a9b64f35` by run `agent-ffda2b6e…`, three formally stamped PASS plus one case whose live DOM was read in full:

- `M020-AC20-1440L` — **PASS**. Rendered block read from the page: `.ui-state.ui-state--loading` with `role=status`, `aria-live=polite`, `aria-busy=true`; `span.ui-state__spinner[aria-hidden="true"]`; titles `Đang tải MCP…` / `Đang tải kết nối MCP`.
- `M020-AC20-1440D` — **PASS**, screenshot ref `ce6406b8-b9ed-408b-a851-4eb2686d9087`.
- `M020-AC20-390L` — **PASS**.
- `M020-AC20-390D` — **error** (not a product result). The runner read the exact block:
  `<div class="ui-state ui-state--loading" role="status" aria-live="polite" aria-busy="true"><span class="ui-state__spinner" aria-hidden="true"></span><p class="ui-state__title">Đang tải kết nối MCP</p></div>`,
  but the receipt validator cannot confirm ARIA attributes (no check kind for them), so no PASS could be recorded. The screenshot criterion of the case was graded PASS.

Measurement: the same four attributes, in all four viewport × theme combinations, read from the live DOM of the app; no combination departs from the criterion.

### AC-17 — popup stays a modal, five sections focusable by Tab/Enter, Tab never escapes, Esc restores focus → **NOT PROVEN — product defect**

`M020-AC17-1440D` and `M020-AC17-1440L` both **FAIL** on step 4 (Tab containment), measured identically twice on build `external-a920ec4b12be`:

- Opening, theming, the five sections and Esc all pass: popup is `[role=dialog][aria-modal=true][aria-labelledby=settings-title]` with `h2#settings-title "Cấu hình"` on an overlay with backdrop `Đóng cấu hình`, three shell panes still behind it (not a fourth column); `html[data-theme=dark]` / `[light]` applied; the five sections are reachable by Tab and Enter, `aria-current="page"` moves 5/5 to the section just activated; Escape closes the popup and returns focus to the `Cấu hình` rail button.
- Tab containment fails: from the last control of the content area (textboxes `skills.limits`, `skills.pins`) **Tab 5 leaves `[role=dialog]`** (no element focused at all), and **Tab 6-8 land on the background rail buttons `Dự án`, `Cấu hình`, `Hiện vật` while the modal is still open** — only 4 of 8 Tab presses stay inside. Reproduced on a second identical run, and mirrored at the other theme.
- The 390×760 pair (`M020-AC17-390L`, `M020-AC17-390D`) was **not executed** (runner step ceiling); no observation exists for them.

### AC-23 — keyboard-only walk: every control reachable by Tab, focus ring visible in both themes, Esc returns focus to the opener, no focus trap outside the dialog → **NOT PROVEN — product defect at 390×760; the 1440 half measures clean**

- At **1440×900**, both themes pass every clause in the observation — `M020-AC23-1440L` (light) reports theme `light`, the 9-control reading order, Escape restoring focus to the rail `Cấu hình` button in all three measured sections, 18 Tab/Shift+Tab presses never leaving the dialog, and a clearly visible blue focus ring in the screenshot. That case is nevertheless stamped **FAIL** because the runner added a check outside the case (comparing the theme select's inner value `light` against the label `Sáng`). That is a test-side error: the observation matches the criterion.
- At **390×760**, Escape does not restore focus to an opener: `M020-AC23-390D` measured focus after Escape landing on `body` (first section) and on the `Dự án` rail button (sections 2-3) — never on a Cấu hình opener; `M020-AC23-390L` measured the same for the section it reached. Root cause is structural: the rail (`app-rail__btn[aria-label="Cấu hình"]`) is `display:none` at ≤760px (`tokens.css:413-421`) and commit `e078b31c9` removed the topbar `Cấu hình` button, so at 390 the only opener is the Ctrl+K palette — which unmounts, leaving nothing to restore to.
- Same run, same width: the section nav row overflows and the `Nhật ký` label is clipped at the right edge of the popup (layout observation, not one of the three criteria).
- Remaining unexecuted cases: `M020-AC23-390L` (partial, step ceiling), `M020-AC23-1440D` (not run).

## 3. Case ledger (latest stamped result per case)

| tc_id | Latest status | Build | What it measured |
|---|---|---|---|
| M020-AC17-1440L | fail | a920ec4b12be | 4/8 Tab inside dialog; Tab 5+ land on rail `Dự án`/`Cấu hình`/`Hiện vật` |
| M020-AC17-1440D | fail | a920ec4b12be | same, reproduced; Esc restore + 5 sections + not-a-column pass |
| M020-AC17-390L | skip (not run) | — | step ceiling; no observation |
| M020-AC17-390D | skip (not run) | — | step ceiling; no observation |
| M020-AC20-1440L | **pass** | 17b5a9b64f35 | role=status, aria-live=polite, aria-busy=true, spinner aria-hidden |
| M020-AC20-1440D | **pass** | 17b5a9b64f35 | same + screenshot `ce6406b8-…` |
| M020-AC20-390L | **pass** | 17b5a9b64f35 | same |
| M020-AC20-390D | error | 17b5a9b64f35 | ARIA read and correct; validator cannot stamp it |
| M020-AC23-1440L | fail | a920ec4b12be | all four observations match; runner's extra check caused the FAIL |
| M020-AC23-1440D | skip (not run) | — | step ceiling |
| M020-AC23-390L | skip/error | a920ec4b12be | partial: Esc → `body`, ring visible in light |
| M020-AC23-390D | error | a920ec4b12be | Esc → `body` / `Dự án`; ring visible in dark; no PASS channel for focus |

Totals on the M-020 scope: 12 cases, **3 stamped PASS**, 3 fail, 1 skip + 1 error from budget, 2 error/no-pass from measurement channels, 1 fail from a runner-added check, 1 not run. Every case has either a stamped status or a recorded reason.

## 4. Findings for remediation

| id | Finding | Severity | Priority | Evidence |
|---|---|---|---|---|
| M020-D1 | Cấu hình modal does not contain focus: from the last control of the content area, Tab leaves `[role=dialog]` and reaches background rail buttons while the modal is open (4/8 inside). Violates AC-17 "Tab không thoát khỏi dialog" and AC-23 "không có bẫy focus ngoài dialog". The popup hand-rolls its trap (`SettingsDialog.tsx:105-143`) instead of using the `ui/Dialog` primitive that owns the behaviour. | Major (release criterion) | P1 | `M020-AC17-1440L`, `M020-AC17-1440D` stamped fail; reproduced twice; rail buttons named in the run record |
| M020-D2 | At 390×760 the popup has no restorable opener: rail hidden ≤760px, topbar `Cấu hình` button removed by `e078b31c9`; opened via Ctrl+K the palette unmounts, so Escape returns focus to `body` / a previous rail button, never to an opener. Violates AC-23 "Esc … trả focus về nút đã mở". | Major (release criterion) | P1 | `M020-AC23-390D`, `M020-AC23-390L` run records; `tokens.css:413-421`; commit `e078b31c9` |
| M020-D3 | At 390×760 the settings section nav overflows and the `Nhật ký` label is clipped. | Minor | P3 | observation in `M020-AC23-390L` |

Suggested change for M020-D1: replace the bespoke trap in `SettingsDialog` with the `ui/Dialog` primitive (or make the trap wrap from the last *enabled* focusable and include the dialog container itself in the cycle), then re-measure the same 8-Tab sequence.
Suggested change for M020-D2: keep one focusable opener at every width (restore a topbar button, or make the palette hand focus to the opener element after closing), then re-measure Escape from each section at 390×760.

## 5. Residual risk / not covered

- AC-17 at 390×760 (2 cases) and AC-23 at 1440×900 dark (1 case) were never executed — the governed runner hit its per-run step ceiling on both runs. The parts that ran at 390 (AC-23) suggest AC-17 will fail the same containment clause there, but that is inference, not measurement.
- Computed `outline-color` was not readable in the campaign browser; the token values (`#2563eb` light, `#7aa2ff` dark) are source facts plus a visible ring in the stamped screenshots.
- The served checkout changed during the runs (3 commits), so a case-by-case set of results spans two build labels; no count above adds results across builds.
- Failure-analyst confirmation of M020-D1/D2 was not run (budget); both rest on two independent reproductions by the campaign runner plus source inspection.
## 6. Gap-fill (final) — all 12 cases now executed

Two extra runs closed the ceiling gaps: `agent-f4c54308-a06a-45ab-b680-8fef1dfe53c2` (3 cases at 1420, build
`external-a920ec4b12be`: 1 pass, 2 fail) and `agent-7d8fd570-14d7-4577-b69c-1347d084f53f` (AC-20-390D alone at 1421,
build `external-17b5a9b64f35`: 1 error, the same validator limitation, now reproduced on a dedicated single-case run).

Final matrix (latest stamped result per case):

| Case | Final | Measurement |
|---|---|---|
| M020-AC17-390L | **fail** | five sections + aria-current + Esc-restore pass; Tab containment fails (focus reaches rail `Hiện vật`) |
| M020-AC17-390D | **fail** | same at theme Tối; 4/8 Tab inside the dialog |
| M020-AC17-1440L | **fail** | 4/8 Tab inside; Tab 5 unfocused, Tab 6-8 on rail `Dự án`/`Cấu hình`/`Hiện vật` |
| M020-AC17-1440D | **fail** | same, reproduced |
| M020-AC20-390L | **pass** | role=status, aria-live=polite, aria-busy=true, spinner aria-hidden |
| M020-AC20-390D | **BLOCKED** (skip) | block read correctly twice; no check kind can stamp ARIA — classified BLOCKED by run `blocked-classification-ac20-390d` |
| M020-AC20-1440L | **pass** | same four facts |
| M020-AC20-1440D | **pass** | same, screenshot `ce6406b8-…` |
| M020-AC23-390L | **error** | Esc → `body`, ring visible in light; Suy luận/Kỹ năng and the Tab sweep measured in the dark case |
| M020-AC23-390D | **error** | Esc → `body` then `Dự án`; ring visible in dark |
| M020-AC23-1440L | **fail** | all four observations match; stamped fail by a runner-added check (select value `light` vs label `Sáng`) |
| M020-AC23-1440D | **pass** | 1440×900 dark: reading order, Esc → rail `Cấu hình`, contained Tab, visible ring |

Revised criterion statements:

- **AC-20: proven** — 3 PASS + 1 error whose live DOM matches in full.
- **AC-17: not proven** — all four combinations executed and all four fail the same clause (Tab escapes the modal). The defect M020-D1 is now reproduced at **both** viewports, not only 1440.
- **AC-23: not proven** — the 1440×900 half is measured clean in both themes (one PASS, one mis-stamped FAIL); the 390×760 half fails the Esc-restore clause on both themes (D2). Both 390 cases carry `error` rather than `fail` only because the campaign has no channel that records keyboard focus position.

Caveat on the 390 records: the two AC-17 failures name rail buttons (`Dự án`, `Cấu hình`, `Hiện vật`) as the focus
targets even though `.app-rail` is `display:none` at ≤760px. The containment failure itself is unambiguous (focus leaves
`[role=dialog]`), but the named landing elements suggest the runner's viewport emulation did not collapse the rail layout;
treat the *target names* as unverified and the *escape* as verified.

Totals: 12 cases, 4 PASS, 5 FAIL, 3 error-with-observation. AC-20 is the only criterion proven.

Environment left running for a re-run: orchestrator PID 23188, Vite on 1420 (node), blackhole 8799 (PID 108), Vite 1421
(npm wrapper 30440). Stop with `Stop-Process -Id 23188`, `Stop-Process -Id 108`, `taskkill /PID 30440 /T /F`; leave the
1420 node process alone unless it is unwanted.

