---
verdict: Pass
stage: engineering-qa-engineer-release-uat
module: M-020
claim_key: M-020
revision: 40514b131
wave: release-uat
date: 2026-12-12
supersedes: b89104e0d
---

# M-020 Workbench UX & Configuration Center — QA release UAT

- **Verdict: Pass.** AC-25 is now **PASS**: all four measures carry a before value derived from the
  named baseline (`c3b46c56e` / `4fba74078`) and an after value measured on this build, each produced
  by one stated scenario. AC-16, AC-17, AC-20 and AC-23 stay `pass` — their live reads were made on
  `b89104e0d`, and the only delta to HEAD is a test file (see "Build under test"), so the rendered
  evidence still describes the build this report signs.
- **Build under test:** `40514b131`. Delta since the previous receipt `b89104e0d`:
  `apps/desktop-ui/tests/workbench_states.test.ts` (AC-25 (d) now runs `scripts/check-tokens.mjs`
  instead of a tautology), `docs/JOURNAL.md`, `docs/intel/_intake/**`, and these two QA files —
  **no `apps/desktop-ui/src` file changed**, so the AC-16/17/20/23 renders below are unchanged.
  UI `http://localhost:1420` (this checkout, Vite), API `http://127.0.0.1:8791`, bearer
  `dev-local-token`. Nothing was rebuilt or restarted.
- **Suite receipt (owner: this seat, current revision):** `node --test tests/workbench_states.test.ts
  tests/settings_focus.test.ts tests/configuration_center.test.ts tests/workbench_a11y.test.ts`
  in `apps/desktop-ui` → **22 passed, 22 total, 0 fail, 0 skipped**, exit 0, 320 ms
  (`run_call_00_ljiloSs8tNCqFBoddsmq8921`). Re-verify of the named single file, re-run after the
  documentation edits: `node --test tests/settings_focus.test.ts` → **2 passed, 2 total, 0 fail**,
  exit 0, 186 ms (`run_call_00_OCTAoi10HzZUI6dNYVAu6958`; the earlier run on the same content was
  `run_call_00_rihJZfFX28QglMKSRfYh1745`).
- **Method note.** Every dialog interaction used a **real click** on the rail button
  `[aria-label="Cấu hình"]`, never `element.click()`. Numbers below are read from the page
  (`documentElement.scrollWidth`/`clientWidth`, `getBoundingClientRect`), not estimated from source.

## 1. Acceptance table (agrees with `qa/acceptance-map.json`)

| AC | Status now | What was measured |
|---|---|---|
| AC-16 Theme lives in the settings store | **pass** | Cấu hình › Giao diện, combobox changed to `Sáng`: `PUT /settings/ui.theme` → **200** (23 ms; the live receipt is this row itself — no separate capture artifact exists in the tree, so the id is not cited); fresh `GET /settings` → `ui.theme = "light"`, revision 24. Changed back to `Tối`: `PUT` 200, `GET` → `"dark"`, revision 25. `data-theme` followed both ways. Same rendered build as this revision (no `src` delta). |
| AC-17 Modal stays a modal, sections focusable | **pass** | 1280×720: **8/8** Tab landings inside `[role=dialog]`; 390×760: **8/8** inside, same order; `role=dialog` preserved, shell keeps its 3 panes. |
| AC-20 Loading announced as polite status | **pass** | Live read at 390×760: `div.ui-state.ui-state--loading` with `role=status`, `aria-live=polite`, `aria-busy=true`, spinner `aria-hidden="true"`, title `Đang tải kết nối MCP` (captured by a `MutationObserver`, so the transient block was read while rendered). |
| AC-23 Esc restores focus; ring token-driven | **pass** | Escape closed the dialog and `document.activeElement` became the rail opener `[aria-label="Cấu hình"][aria-expanded=false]` at 1280×720, 390×760, and 390×760 light. Ring `2px solid rgb(122,162,255)` dark (= `--theme-focus #7aa2ff`), `2px solid rgb(37,99,235)` light (= `#2563eb`), `outline-offset: 2px`. |
| AC-25 Four UX measures, before/after | **pass** | All four rows have before **and** after values from one scenario each, with the generating command recorded (§3). After column: (a) **1** action ≤ 2, (b) **0** screens, (c) **0** horizontal scrollbars at 390×760, (d) **0** contrast violations. Before column read from `c3b46c56e`/`4fba74078`. |

## 2. Per-criterion detail

### AC-16 — theme preference lives in the settings store (F-072, Must)

- Changed by a user change, not by script: `select` on the combobox labelled `Giao diện` → `Sáng`.
  The page issued `PUT http://127.0.0.1:8791/settings/ui.theme` → `200` (`fetch`, 23 ms).
- Two independent oracles: the browser's own request log and a **fresh** `GET /settings` from a
  separate HTTP client returning the persisted row (`value: "light"`, `revision: 24`,
  `source: {scope: "global"}`).
- Round trip restored the environment (`Tối` → `PUT` 200, `GET` → `dark`).
- `configuration_center.test.ts` AC-16 (no `localStorage` in `theme.ts`, store-backed
  `readTheme`/`writeTheme`) is green in this revision's suite receipt.
- OD-1 is closed: the live catalog lists `ui.theme` as an `enum` with `is_set: true`.

### AC-17 — the popup stays a modal and its sections are focusable

- Two runs, one per breakpoint, both opened by a real click on the rail `Cấu hình` button.
- The Tab hook recorded the landing after every press; the sequence is the dialog's reading order and
  wraps inside the dialog — no landing reached the page behind it.
- The dialog is an overlay (fixed), so it adds no fourth column; the shell's three panes remain.

### AC-20 — the loading block, read live

- A `MutationObserver` was installed before triggering `Tải lại`, so every element that ever had
  `aria-busy="true"` was snapshotted with its attributes.
- Result: two renderings of `div.ui-state.ui-state--loading` (titles `Đang tải kết nối MCP` and
  `Đang tải MCP…`), each with `role=status`, `aria-live=polite`, `aria-busy=true`, and
  `.ui-state__spinner` `aria-hidden="true"`.

### AC-23 — Escape returns focus to the opener; ring follows the token

- Real clicks (not `element.click()`) leave `:focus-visible` on the opener, so both rings were
  readable from the focused control: dark `#7aa2ff`, light `#2563eb` — exactly `--theme-focus`
  (`src/styles/tokens.css:46`, `:121`, `:194`) consumed by the global `:focus-visible` rule.

## 3. AC-25 — the four measures, before and after

AC-25 (`_features/F-073-states-a11y-metrics/feature-brief.md:42`): *"mỗi số có giá trị trước và sau,
đo được bằng cùng một kịch bản: (a) số thao tác để mở Cấu hình ≤ 2, (b) số màn hình còn markup trạng
thái tự viết = 0, (c) scrollbar ngang ở 390×760 = 0, (d) số vi phạm tương phản = 0 — quan sát: bảng
đo kèm lệnh/kịch bản sinh ra từng số"*.

Before = `c3b46c56e` (the baseline the brief names; F-070/F-071 had shipped there). After = HEAD
`40514b131` live, or the same static instrument run on the HEAD tree.

| # | Measure (scenario) | Before `c3b46c56e` | After `40514b131` | Threshold |
|---|---|---|---|---|
| a | actions to open the Configuration Center from the default shell | **1** | **1** | ≤ 2 ✅ |
| b | screens still carrying hand-written state markup | **2** | **0** | = 0 ✅ |
| c | horizontal scrollbars at 390×760 | **0** (and 2 topbar controls crushed) | **0** (and 0 crushed) | = 0 ✅ |
| d | contrast violations | **0** | **0** | = 0 ✅ |

**Corrections to the values this dispatch was written from — all three verified, none softened:**

1. **(c) before is 0, not 1.** `.app-shell { overflow: hidden }` (`c3b46c56e:…/tokens.css:242`) clips,
   so the baseline never produced a horizontal scrollbar at 390 px — a scrollbar count cannot
   discriminate before from after. What was broken was different and is measurable: **2 topbar
   controls were crushed below their content width** (title box `36.1 px` for `103 px` of text;
   project-name box `32.1 px` for `98 px`). That is exactly the symptom the fix commit's own journal
   records (`4fba74078`: *"trước đó nút dự án bị ép thành "Ch…" và pill bị cắt ở mép 390px"*).
   After: title `display:none` by design at ≤760 px, project name `98/98 px`. The after-side
   scrollbar value stays **0** as AC-25 requires.
2. **(d) before is measurable and is 0 — not "no instrument".** The token gate predates the baseline
   commit: `8d51c9e8e` (which introduced `scripts/check-tokens.mjs`) is an ancestor of `c3b46c56e`,
   and `git diff c3b46c56e HEAD -- apps/desktop-ui/scripts/check-tokens.mjs` is **empty**, i.e. the
   instrument is byte-identical at both ends. Materialising the `c3b46c56e` tree and running it gives
   exit 0, `colour literals : 0`, **14** contrast pairs `4.88–17.63:1` — the same values HEAD prints.
   (The dispatch's "12 contrast pairs" is a mis-count: the checker prints 14 rows.)
3. **(a) is 1 → 1, and the entry point moved.** At `c3b46c56e` the topbar carried
   `<button class="settings-btn">Cấu hình</button>` (`App.tsx:248-256`, one click); the rail gear
   existed but at ≤760 px `.app-rail { display: none }` (`tokens.css:442-444`), so at phone width the
   topbar button was the only one-click entry. At HEAD the topbar button is gone (`e078b31c9`), the
   rail is a visible icon bar at every width (`bebb406eb`), and its gear (`App.tsx:344-355`) opens the
   dialog in one click. The count is unchanged; the reachability at phone width is what improved.

### 3.1 Reproduction commands

**(a) actions to open Cấu hình**

```
# before — the single one-click entry at phone width, and the rail that was hidden there
git grep -n -B4 -A3 "setSettingsOpen" c3b46c56e -- apps/desktop-ui/src/App.tsx   # :248-256 settings-btn
git grep -n -A3 "max-width: 760px" c3b46c56e -- apps/desktop-ui/src/styles/tokens.css  # :442-444 .app-rail{display:none}
# after — live, real click on the rail gear, then assert the dialog is the landing page
#   browser: open http://localhost:1420 → emulate 390x760 → click [aria-label="Cấu hình"]
#            assert text "Áp dụng ngay"            → PASS  (1 action)
#   browser: emulate 1280x720 → click [aria-label="Cấu hình"] → dialog "Cấu hình" (aria-expanded=true)
```

**(b) screens still carrying hand-written state markup**

```
git grep -c "app-empty"     c3b46c56e -- apps/desktop-ui/src   # App.tsx:4, tokens.css:6
git grep -n  "app-empty"    c3b46c56e -- apps/desktop-ui/src/App.tsx   # :321-329 section.app-empty/__title/__body/__action
git grep -n  "settings-empty" c3b46c56e -- apps/desktop-ui/src/components/settings/SettingsDialog.tsx   # :340, :350
git grep -c "StateView"     c3b46c56e -- apps/desktop-ui/src/App.tsx …/SettingsDialog.tsx   # no match → neither used the primitive
git grep -c "app-empty"     HEAD      -- apps/desktop-ui/src   # no match (exit 1)
git grep -c "settings-empty" HEAD     -- apps/desktop-ui/src   # only tokens.css:1 (a dead rule, see §4)
node --test tests/workbench_states.test.ts   # AC-25 oracle: the className="…empty__/state__" scan is empty
```

**(c) horizontal scrollbar at 390×760 — one instrument, both revisions**

```
# before: baseline stylesheet + baseline topbar markup, materialised from the blob, served on loopback
node scratch/materialize-baseline.mjs c3b46c56e scratch/baseline   # git show per file, no checkout
node scratch/harness-server.mjs scratch 1430                       # static, loopback only
# browser: open http://127.0.0.1:1430/topbar-baseline.html → emulate 390x760 → evaluate:
#   documentElement {cw:390, sw:390, hScroll:false}   topbar {cw:390, sw:390}
#   .app-topbar__title      {cw:36.1,  sw:103}     ← crushed
#   .app-topbar__project-name {cw:32.1, sw:98}     ← crushed  ("Ch…")
# after: the same edge, live, plus the same harness on HEAD bytes
#   browser: http://localhost:1420 @ 390x760 → evaluate →
#   documentElement {cw:390, sw:390, hScroll:false}  topbar {cw:390, sw:390}  offenders(right>390):0
#   .status-pill right=378 (<390), .status-pill__label {cw:78, sw:105} (ellipsised, inside the pill)
#   http://127.0.0.1:1430/topbar-head.html @ 390x760 → project-name {cw:98, sw:98}, title display:none
```

**(d) contrast violations**

```
git diff c3b46c56e HEAD -- apps/desktop-ui/scripts/check-tokens.mjs   # empty → same instrument
cd <materialised c3b46c56e tree>/apps/desktop-ui && node scripts/check-tokens.mjs
#   src scanned 33 · colour literals : 0 · 14 pairs 4.88–17.63:1 · exit 0
cd apps/desktop-ui && node scripts/check-tokens.mjs
#   src scanned 49 · colour literals : 0 · 14 pairs 4.88–17.63:1 · exit 0
```

### 3.2 Oracle strength, stated honestly

- (a) and (b) are static facts of two revisions — source-anchored, reproducible with the commands
  above, and corroborated for (b) by the AC-25 render oracle in `workbench_states.test.ts` (green).
- (c) after is a **live** read of the running app. (c) before is a **reference implementation**: the
  baseline stylesheet and baseline topbar markup (copied verbatim from the blob at `c3b46c56e`) at the
  same viewport — not the baseline React app running. Its scrollbar verdict (none) is structural
  (`overflow: hidden` on `.app-shell`), so it does not depend on the harness's fidelity; its
  crushed-control widths are font-dependent, and the independent second oracle for the same symptom is
  the journal entry written by the fix author at `4fba74078`.
- (d) is the **same instrument** (byte-identical file) run on both trees; the only difference is the
  number of files scanned (33 → 49).
- No measure was taken twice and no value was carried over from a report: every cell above was
  re-derived in this dispatch.

## 4. Gaps and observations (none block AC-25)

- **`note:` dead CSS rule.** `.settings-empty` still exists at `apps/desktop-ui/src/styles/tokens.css:697`
  with no element using it (`settings-empty` appears in no `.tsx`). It is **not** a screen carrying
  hand-written state markup, so (b) = 0 stands; it is leftover styling for the F-070/F-073 owner to drop.
- **`note:` connection pill is ellipsised at 390 px** (`Máy chủ: Đã …`): the label box is `78 px`
  inside a `110 px` pill (`max-width: 12ch`), the accessible text is complete, and nothing overflows
  the viewport. That is the `bebb406eb` decision holding, not a defect.
- **`note:` technical copy in Cấu hình › MCP / › Nâng cao** still renders catalog descriptions
  (`mcp_connections`, `mcp_policy`, "Rule order is ascending…"). The `Sinh từ /settings/schema` line
  is gone (`e078b31c9`); the remaining English schema text is the F-072 owner's item, outside AC-25.
- **`risk:` (c) before is a harness reproduction**, not a recording of the baseline app; if a reviewer
  requires the baseline app rendered, that is a separate build-and-serve job owned by the frontend
  developer seat (it needs a checkout of `c3b46c56e` plus an install).
- **`risk:` the suite is contract-level.** `workbench_states.test.ts` pins markup and spawns the token
  gate; the rendered proof for (c) rests on this report's live reads, so a future `App.tsx`/`tokens.css`
  change needs a fresh read, not only a green suite.
- **`assumption:` "1 action"** counts a pointer click that lands the dialog; the keyboard route
  (Ctrl/Cmd+K → type the name → Enter) is 3 actions and is not the measured scenario, per AC-25's
  parenthetical. Overturnable by whoever decides the keyboard path should be the counted one.
- `typecheck`/`build` were not re-run: no `src` file changed in this dispatch. The owning seat is the
  frontend developer (`868e455dc`, `51973e901`, `bebb406eb` shipped with its own receipts).

## 5. Journal line (author: qa-engineer release UAT; `docs/JOURNAL.md` is outside this seat's write scope)

> 2026-12-12 — M-020 AC-25 closed PASS on `40514b131`, before column derived from the named baseline
> `c3b46c56e`/`4fba74078`: (a) 1 → 1 action to open Cấu hình (topbar `settings-btn`, hidden rail at
> ≤760 px → rail gear at every width); (b) 2 → 0 screens with hand-written state markup (`app-empty` in
> `App.tsx`, two `settings-empty` blocks in `SettingsDialog.tsx` → `StateView` in both); (c) 0 → 0
> horizontal scrollbars at 390×760 — `.app-shell{overflow:hidden}` clipped at baseline too, so the real
> before-number is 2 → 0 topbar controls crushed below content width (title 36/103 px, project name
> 32/98 px); (d) 0 → 0 contrast violations, measured on both trees with the byte-identical
> `scripts/check-tokens.mjs` (14 pairs 4.88–17.63:1, 0 colour literals). Suite `node --test` 22/22.

## 6. Environment left as found

Dialog closed with Escape (focus returned to the rail `Cấu hình` opener), viewport back to 1280×720
(1) — the session default — theme untouched (`dark`), harness server stopped after the measurements.
No source file, no `_state.md`, and no `docs/intel/**` file was modified; `07-qa-report-w2.md` was read
only. The only files written are this report and `qa/acceptance-map.json`.

## 7. Verify command receipts

| Command (cwd `apps/desktop-ui`) | Result | Receipt |
|---|---|---|
| `node --test tests/workbench_states.test.ts tests/settings_focus.test.ts tests/configuration_center.test.ts tests/workbench_a11y.test.ts` | 22 passed, 22 total, 0 fail, exit 0 | `run_call_00_ljiloSs8tNCqFBoddsmq8921` |
| `node --test tests/settings_focus.test.ts` | 2 passed, 2 total, 0 fail, exit 0 (re-run after the doc edits) | `run_call_00_OCTAoi10HzZUI6dNYVAu6958` (earlier: `run_call_00_rihJZfFX28QglMKSRfYh1745`) |
| `node scripts/check-tokens.mjs` (HEAD) | exit 0, `colour literals : 0`, 14 pairs 4.88–17.63:1 | §3.1 (d) |
| `node scripts/check-tokens.mjs` (c3b46c56e tree) | exit 0, `colour literals : 0`, 14 pairs 4.88–17.63:1 | §3.1 (d) |

---

## 8. Black-box UAT record (M-020) — campaign `m020-blackbox`

Five black-box UAT journeys ran through the governed Test Studio campaign path (suite `docs/intel/_tests/suite.json`, verdicts stamped into `docs/intel/_tests/_results/suite.json`), not by hand. Target `http://localhost:1420` (Vite dev of this checkout) against the service on `127.0.0.1:8791`; executor: host Chromium at 1440×900 / 390×760.

**Build label: commit `4fa3fe1dbea6c482bdc06990134291359b591159`** (`git rev-parse HEAD` at the MCP store reset). The branch advanced after the reset (`ac17368ca`, `3ca59c21f`, then `0aaa076bc`); the running API process predates `3ca59c21f` (`GET /mcp/provision` -> 404 while the route exists on disk, against `GET /mcp/connections` -> 401) and `git diff --name-status 4fa3fe1d..3ca59c21f -- apps/desktop-ui/src` is empty, so the app exercised here is the `4fa3fe1d` tree. Campaign build identity: `external-a920ec4b12be` (target fingerprint `c6110e0f5e7b…`).

| Case | Coverage item | Verdict | Campaign run | Evidence |
|---|---|---|---|---|
| M020-BB-J1 | F-072.journey.2 | pass | `agent-e32e92b0-a3eb-4675-a8ed-a2185edf3b71` | stamped result + frames under `docs/intel/_tests/_evidence/M020-BB-J1/` |
| M020-BB-J2 | F-072.rule.1 | pass | `agent-7c7de824-2bdf-471e-8e45-80f18a48bf27` | `_evidence/M020-BB-J2/` |
| M020-BB-J3 | F-057.journey.1 | pass | `agent-e3cf2520-2162-4b50-84fa-a4f73e175723` | `_evidence/M020-BB-J3/` |
| M020-BB-J4 | F-072.permission.1 | pass | `agent-6b51312e-e695-46ab-845c-955aacfac8b2` (adaptive-agent) and `agent-1e8c8527-a857-41d7-ae08-4eaf4ce27982` (deterministic replay of the same expectation set) | screenshot ref `92875ac5-…` -> `_evidence/_frames/8512a8d3….jpg`; replay evidence_sha256 `376ee3e0…` |
| M020-BB-J5 | F-071.gui.1 | pass | `agent-1c97b52e-cd53-4336-b01a-8541568b6243` | `_evidence/M020-BB-J5/` |

**MCP baseline for J4.** The earlier J4 failure (`agent-f35f521c`, fail/needs_confirmation) was a store-baseline drift, not behaviour: the instance held 5 MCP records with 4/5 switches ON while the case precondition was `mcp.connections: []`. The store was reset through the settings save path (`PUT /settings/mcp.connections`, `if_revision` 8 -> **revision 9**, value `[]`, scope global, scope_id `''`); read back in the browser and again by `GET /settings` after that browser session closed, both `[]` at revision 9; `GET /mcp/connections` returned the five built-ins `MCP-BROWSER-USE, MCP-CONTEXT7, MCP-LOCAL-FIXTURE, MCP-MARKITDOWN, MCP-PLAYWRIGHT` with `enabled=false`, and it was still `[]` at revision 9 immediately before the final J4 start. The case was repaired first (suite revision 17): the switch checks name their targets (`button.ui-switch[aria-label='Chạy MCP-<id>']`), the reason badge is scoped to the gate block that holds it (`within {role: list}` — the `MCP` region named by the old oracle is the ConfigurationCenter section holding `mcp.connections`/`mcp.policy`), and the opening step sets only the viewport, per the engine's own diagnosis `docs/intel/_tests/_diagnoses/agent-6b51312e-…/M020-BB-J4.json` (branch `test`).

**What this record does not claim.** The running API precedes `3ca59c21f`, so `app/mcp/provision.py` and the changed builtin manifests have never booted: MCP attach/launch under the newest commits is not black-box covered. `MCP-BROWSER-USE` (`spawn_failed`, `FileNotFoundError`) and `MCP-CONTEXT7` (`restart_cap`) are pre-existing product defects, not test outcomes of these journeys.

## 9. MCP attach/launch under the newest commits — closed on 0.2.6

The paragraph above was true of build `4fa3fe1d`. It is no longer true of release **0.2.6** (`efecaf256`, lock `8fe052f00`), where the root causes were found and fixed and the result was measured, not inferred.

| Check | Result |
|---|---|
| `MCP-MARKITDOWN` attach | **running**, `tools_count: 1`, `restarts: 0` |
| `MCP-CONTEXT7` attach | **running**, `tools_count: 2`, `restarts: 0` |
| `MCP-PLAYWRIGHT` attach | **running**, `tools_count: 25`, `restarts: 0` |
| `MCP-BROWSER-USE` attach | **running**, `tools_count: 4`, `restarts: 0` |
| Frozen sidecar 0.2.6, `GET /catalog/defaults` | 4 MCP + 6 skills, `started: []` (declaration only) |
| Frozen sidecar 0.2.6, `GET /mcp/connections` | 5 rows `level: builtin` with `manifest_sha256`, `capacity: 2` |
| Cấu hình › MCP panel | 5 builtin rows + the “Thành phần MCP” control; pressing it sent `POST /mcp/provision` (202) and the panel polled `GET /mcp/provision` |
| Cấu hình › Kỹ năng | “6 kỹ năng” with the full table (Headroom, Anthropic cybersecurity skills, AI memory, Scientific agent skills, Automa, Archify) |
| 390×844 | dialog 342 px, `scrollWidth === clientWidth` (no horizontal overflow), 4 step progressbars at 4 px |

Root causes, for the record: (a) the probe sent `initialize` with empty `params`, which a spec-compliant server does not answer — hence `starting` → `restart_cap`; (b) `child_env` stripped `USERPROFILE/APPDATA/LOCALAPPDATA/HOME`, so `browser-use` (which writes a temporary Chrome profile) exited at once. Both are fixed in `app/extensions/mcp/{client,registry,process}.py`; `test_mcp_lifecycle`, `test_ext_mcp_registry` and `test_mcp_connections` run green (54 passed) and the whole service suite is green (903 passed, 3 skipped, 0 failed across 93 modules).

**Evidence-audit items M1–M4 (updated 2026-12-12).** M1 closed — `docs/intel/_gates.json:75` now declares `node --test …/ac13_secret_negative.test.ts`. M2 closed — the five entries in `evidence-audit/acceptance-receipts.json` read `"status": "closed"`. M3 closed the way the audit allowed — the `net_32bc6a2d` id is dropped from this report's AC-16 row, since no artifact for it exists in the tree.

**M4 — superseded 2026-12-14: the owner chose `op=reopen`, and the stale reason was replaced for real.** The three refusals below are kept verbatim because they explain why a direct write was impossible, and they are what led to the reopen path. The sequence actually executed: `op=reopen` cleared release-revision `8466d553` and rewound the pipeline to `utility-evidence-auditor`; `op=owner_hold` wrote an accurate reason naming the two closed gaps; `op=owner_resume` approved it with `owner-approval-2026-12-14`. M-020 is therefore in a fresh release cycle — its next release-revision will differ from `8466d553`.

| Route attempted | Refusal, verbatim |
|---|---|
| `ai-kit sdlc state update --op field|patch --path owner-hold-reason` | `MCP_E_INVALID_INPUT`: “The protected owner-hold-reason field in _state.md cannot be written by field/patch.” |
| `ai-kit-state-recover op=owner_resume --approval-ref owner-approval-2026-12-12` (software-project-manager) | `SDLC_E_CLAIM_REQUIRED`: “Module M-020 is done/released — op=owner_resume refuses to author stage state on a completed module.” |
| `sdlc_claim M-020` (the recovery that refusal names) | `MCP_E_INVALID_INPUT`: “Module M-020 is not claimable (status: done).” |

Both refusals name one exit: `ai-kit-state-recover op=reopen`, which clears the release and rewinds the stage pipeline. That exit was taken on 2026-12-14 at the owner's direction. The stale text no longer stands as the live reason: `_state.md` carries the 2026-12-14 text instead, and this section records both the refusals that forced the reopen and the reopen itself.

