---
verdict: Pass
stage: engineering-qa-engineer-wave-2
module: M-020
claim_key: M-020
revision: 78241e62f6eafa858c0fdcf4528b7b131898fccb
wave: 2
date: 2026-12-14
supersedes: docs/modules/M-020-workbench-ux/.archive/2026-12-14T01-22-48Z/qa/07-qa-report-w2.md
---

# M-020 Workbench UX & Configuration Center — QA wave 2 (re-emitted)

## 1. Scope of this re-emission

The wave-2 report was archived on the 2026-12-14 rollback and removed from the live tree
(`78241e62f`). This file is **re-emitted for the current candidate**, not copied: every count
below was produced in this dispatch against `78241e62f6eafa858c0fdcf4528b7b131898fccb`; no run
receipt is reused from the 8466d553 report. Working directory for every suite:
`apps/desktop-ui`. Tracked change made by this seat: `apps/desktop-ui/tests/skills_panel.test.ts`
only (`git status --porcelain -- apps/desktop-ui` → `M apps/desktop-ui/tests/skills_panel.test.ts`).
No product source, no frozen test, no `_state.md`, no evidence-audit file was written.

Drift the re-run had to absorb:

| Range | Files | What |
|---|---|---|
| `8466d553..78241e62f` | 13 under `apps/desktop-ui` | settings split into `src/components/settings/*` (`SettingsDialog.tsx`, new `SkillsPanel.tsx` +205, `McpConnections.tsx` +208, new `api/catalog.ts`), installer scripts (`stage-sidecars.mjs`, `vendor-mcp.mjs`, `provision-hooks.nsh`, `tauri.conf.json`), `package.json`, and two new tests (`skills_panel.test.ts`, `mcp_provision.test.ts`) |
| `d21ecafd..78241e62f` (the 2026-12-14 evidence audit's revision) | 2 | `SettingsDialog.tsx` +10/−1 = the skills remount (`a0cbd8d0b`); `McpConnections.tsx` +3. Every other deciding file the deferral receipts name (`Dialog.tsx`, `tokens.css`, `theme.ts`, `StateView.tsx`, `App.tsx`) is byte-identical to the audited revision |

## 2. Module gate receipt

`ai-kit sdlc gate --scope white_box --module M-020` — **exit code 0**
(`gated: true, measured: true, white_box: true, black_box: false, subjects: 5, gateFindings: []`),
run `2026-12-14T01:41:45.860Z`, after the oracle amendment, on the clean `apps/**` tree above.
Commands are `docs/intel/_gates.json:72-76`:

| # | Command | pass | fail | skip | ms |
|---|---|---|---|---|---|
| 1 | `node --test apps/desktop-ui/tests/app_shell.test.ts apps/desktop-ui/tests/f070_f071_contract.test.ts` | 17 | 0 | 0 | 231 |
| 2 | `node --test apps/desktop-ui/tests/design_tokens_contract.test.ts apps/desktop-ui/tests/configuration_center.test.ts apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts` | 25 | 0 | 0 | 437 |
| 3 | `node --test apps/desktop-ui/tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` | 1 | 0 | 0 | 215 |

**43 executed, 43 pass, 0 fail, 0 skip, 0 todo.** `diagnostics.white_box = {ran: true, pass: true,
commands: 3, failed: [], stale_expected_red: []}`. The authoritative receipt is this gate envelope
(`at: 2026-12-14T01:41:45.860Z`). Note for the recording seat: the on-disk
`docs/modules/M-020-workbench-ux/_evidence.json` is unmodified (`git status` clean) and still holds
an earlier identical run at `2026-12-14T01:20:51.309Z` (same three commands, 17/25/1); this
dispatch's run was not persisted there. The gate declares no black-box half (`black_box: false`) —
the rendered half is the release UAT lane, §7.

## 3. Per-file battery

Same command shape the previous wave-2 used (one file per run, so the counts are per file):

| File | pass/total | Receipt |
|---|---|---|
| `tests/configuration_center.test.ts` | 8/8 | `run_call_01_KdgywWv02HSxknadWheH9357` |
| `tests/workbench_states.test.ts` | 6/6 | `run_call_02_OuZvGZCIEtfXzQkTJQvh4085` |
| `tests/workbench_a11y.test.ts` | 6/6 | `run_call_03_hqokkSsiGmb81mVlZ9Az1148` |
| `tests/design_tokens_contract.test.ts` | 5/5 | `run_call_04_lrMzwK3KrxEL7kM5pFL61001` |
| `tests/app_shell.test.ts` | 9/9 | `run_call_01_O56wJJLJiUMfLD6B8wlW5699` |
| `tests/f070_f071_contract.test.ts` | 8/8 | `run_call_05_lQ9hcRKQRTpg22gCicdZ8359` |
| `tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` | 1/1 | `run_call_06_5Mj2s36gcQjwNocCl66V7954` |
| `tests/skills_panel.test.ts` (amended, §4) | 3/3 | `run_call_01_B88Z6E8TEXOCg0OK5fLk6393` |
| `tests/settings_focus.test.ts` (delta, not in the declared scope; names AC-17/AC-23) | 2/2 | `run_call_00_JeQICGtlkKSwcZy1000F0967` |

Static gates, declared in `apps/desktop-ui/package.json:8-11`:

- `npm run typecheck` (`tsc --noEmit`) → **exit 0, no output**.
- `node scripts/check-tokens.mjs` (`check:tokens`) → **exit 0**: 51 files scanned, namespace
  `--theme-*` only, 20 colour roles × 3 theme blocks, 17 non-colour roles, 0 colour literals
  outside `tokens.css`, contrast floor 4.5:1 held in both themes (measured range 4.88–17.63:1).

## 4. The amended oracle — `skills_panel.test.ts`

**Why it was red, and why that was the oracle's fault.** The shipped assertion
(`tests/skills_panel.test.ts:19` before this dispatch) was
`assert.match(dialog, /tab === "skills" && <SkillsPanel \/>/)`. It pinned the *drifted single-mount
shape*, so the reformat that fixed the defect (`SettingsDialog.tsx:563` now `&& (` with
`<SkillsPanel />` on `:568`) turned it red while the behaviour improved — and, worse, it also
asserted `doesNotMatch(/tab === "skills" && <ConfigurationCenter/)`: an oracle that would red on
the correct two-mount tree. Neither assertion observed whether `skills.limits/pins/selection`
reaches a section (the actual regression).

**Before / after on this revision:**

| State | Command (cwd `apps/desktop-ui`) | tests | pass | fail | Exit | Receipt |
|---|---|---|---|---|---|---|
| Before (as shipped at `78241e62f`) | `node --test tests/skills_panel.test.ts` | 3 | 2 | 1 | 1 | `run_call_00_UCVn3pcH2RGV4f4ixeKt8178` |
| After (amended, final file) | `node --test tests/skills_panel.test.ts` | 3 | 3 | 0 | 0 | `run_call_01_B88Z6E8TEXOCg0OK5fLk6393` |

**Before failure, verbatim:** `tests/skills_panel.test.ts:19` — `expected: /tab === "skills" && <SkillsPanel \/>/`, `operator: 'match'`.

**What the assertion now requires** (`tests/skills_panel.test.ts:17-36`): the file is sliced from
`{tab === "skills" &&` to `{tab === "advanced"`, and inside that block **both**
`<SkillsPanel />` **and** `<ConfigurationCenter section="skills" />` must match. The
`schema-renderer-is-absent` assertion is dropped. Nothing else in the file changed except the
header comment (lines 3-5), which no longer claims the raw editor is absent.

**Discrimination evidence (not an assertion reviewed by eye):** a scratch harness replayed the
same slice+match logic on mutated copies of `SettingsDialog.tsx` —
`run_call_00_vX6mZp0Wqam2uCCfju659689`, **4/4 pass**: current source satisfies both; deleting
`<ConfigurationCenter section="skills" />` reds only the section assertion; deleting
`<SkillsPanel />` reds only the panel assertion; a section moved outside the tab block reds the
scoped assertion. So each mount is individually required and required *in that tab*.

No other oracle was weakened: every other battery file was re-run unamended in this dispatch
(§3), and `git status` shows no other tracked test change.

## 5. Case → AC table (current evidence, this revision)

E = executable oracle executed in this dispatch (green here). C = rendered receipt carried from
the 2026-12-12 UAT run and re-audited `closed` on 2026-12-14 at `d21ecafd`
(`evidence-audit/acceptance-receipts.json`; drift re-checked against `d21ecafd..78241e62f` in §1).
No row is green on a claim this seat did not either execute or attribute.

| AC | Criterion (F-070…F-073) | Oracle (file:line) | Basis |
|---|---|---|---|
| AC-1 | token gate: no colour literals, text ≥ 4.5:1 in both themes | `design_tokens_contract.test.ts:48`, `check-tokens.mjs` | E |
| AC-2 | twelve primitives exported and each consumed | `design_tokens_contract.test.ts:63` | E |
| AC-3 | theme choice sets/clears `data-theme` and survives reload | `f070_f071_contract.test.ts:80`, `:105` | E (source); rendered reload = C |
| AC-4 | no legacy token name survives | `design_tokens_contract.test.ts:97` | E |
| AC-5 | rail + topbar + three panes locked to 100vh, rail first in DOM | `app_shell.test.ts:23`, `f070_f071_contract.test.ts:133`, `design_tokens_contract.test.ts:116` | E |
| AC-6 | window 1440×900, floor 1100×720 | `f070_f071_contract.test.ts:25` (reads `tauri.conf.json`) | E |
| AC-7 | Ctrl/Cmd+K toggles the palette | `f070_f071_contract.test.ts:46` | E |
| AC-8 | project switcher shows the orchestrator's real list | `f070_f071_contract.test.ts:62` | E |
| AC-9 | columns scroll independently; breakpoints stay in the token file | `app_shell.test.ts:116`, `f070_f071_contract.test.ts:133` | E |
| AC-10 | settings popup + provider catalog | `app_shell.test.ts:133` | E |
| AC-11 | fields generated from `GET /settings/schema`, no hard-coded list | `configuration_center.test.ts:39` | E — but see F1: the oracle is schema/source-level and cannot see a *section mount* dropped from the dialog |
| AC-12 | five sections in order `ui, provider, reasoning, mcp, skills`; unmapped → Nâng cao | `configuration_center.test.ts:58`; the skills mount now also pinned by `skills_panel.test.ts:17` | E — the mount-level gap that caused this cycle is now pinned *for skills only* (F1) |
| AC-13 | secrets written as `$secret` refs, scheme allow-list, masked | `configuration_center.test.ts:70`; negative: `ac13_secret_negative.test.ts:14` | E (both halves) |
| AC-14 | save carries `if_revision`, 409 with reload, 422 per field | `configuration_center.test.ts:80` | E |
| AC-15 | Save gated by the dry-run endpoint | `configuration_center.test.ts:93` | E |
| AC-16 | theme preference lives in the settings store; no `localStorage` in `theme.ts` | `configuration_center.test.ts:101` | E (source) + **C**: live `PUT /settings/ui.theme` 200 in 23 ms, fresh GET `ui.theme="light"` rev 24, back to `"dark"` rev 25, `data-theme` followed both ways |
| AC-17 | stays a modal; sections are focusable controls | `configuration_center.test.ts:110`, `workbench_a11y.test.ts:71`, `settings_focus.test.ts:14` | E (source) + **C with named drift**: 8/8 Tab landings inside `[role=dialog]` at 1280×720 and 390×760. The skills pane now holds a table, so the 8-item enumeration is stale — **re-walk owed** (F3) |
| AC-18 | audit tab newest-first, paginates on `next_before` | `configuration_center.test.ts:125` | E |
| AC-19 | loading/empty/error via `StateView`, no hand-written markup | `workbench_states.test.ts:32` | E |
| AC-20 | loading is a polite status with `aria-busy` and a hidden spinner | `workbench_states.test.ts:42`, `workbench_a11y.test.ts:22` | E (source) + **C**: live block read at 390×760 carrying all five attributes |
| AC-21 | error is an alert with a reason and a recovery action | `workbench_states.test.ts:51` | E |
| AC-22 | empty is a status with guidance/action; live region | `workbench_states.test.ts:70`, `workbench_a11y.test.ts:71`, `:78` | E |
| AC-23 | Esc closes and restores focus; ring token-driven in both themes | `workbench_states.test.ts:91`, `workbench_a11y.test.ts:44`, `:54`, `:63` | E (source) + **C**: Esc returned focus to the rail Cấu hình opener at three viewports; ring 2px `#7aa2ff` / `#2563eb`; the mechanism is byte-unchanged at HEAD |
| AC-24 | focus indicator ≥ 3:1, status icons ≥ 4.5:1 | `design_tokens_contract.test.ts:124` | E |
| AC-25 | four UX measures hold on the measured scenarios | `workbench_states.test.ts:102` (+ spawns `check-tokens.mjs`) | E (source + instrument) + **C**: (a) 1→1, (b) 2→0, (c) 2 crushed controls→0, (d) 0→0. Caveat carried: the (c) live number was not re-taken at 390×760 on the new skills table (F3) |

## 6. The five deferrals, judged

All five are in `qa/acceptance-map.json` as `status: pass` and in
`evidence-audit/acceptance-receipts.json` as `status: closed` (closed 2026-12-12, audited
2026-12-14 at `d21ecafd`, grades `corroborated` / `corroborated (drift noted)`). I did **not** take
that on faith: I re-derived the drift basis at HEAD (`d21ecafd..78241e62f` = the skills remount in
`SettingsDialog.tsx` + 3 lines in `McpConnections.tsx`, §1), and every mechanism each receipt rests
on is unchanged at `78241e62f` — `Dialog.tsx`, `tokens.css`, `theme.ts`, `StateView.tsx`,
`App.tsx` byte-identical; `SettingsDialog.tsx:556-561` still mounts `McpConnections` then
`ConfigurationCenter section="mcp"` in the same `tab === "tools"` block that AC-20's receipt cites.

| AC | Receipt status | What it rests on | This seat's judgement |
|---|---|---|---|
| AC-16 | closed, corroborated (drift noted) | live PUT/GET on `b89104e0d` + source oracle | **pass** — source half re-executed here; rendered half carried, mechanism unchanged |
| AC-17 | closed, corroborated (drift noted) | live 8/8 Tab walk on `b89104e0d` | **pass, with drift** — re-walk owed because the skills pane grew focusables; the criterion (modal + focusable sections) is met, the enumeration is stale (F3) |
| AC-20 | closed, corroborated (drift noted) | live `MutationObserver` capture at 390×760 | **pass** — both cited blocks still mounted at HEAD |
| AC-23 | closed, corroborated | live Esc + computed ring, three viewports | **pass** — mechanism byte-unchanged; green at source level here |
| AC-25 | closed, corroborated | before/after with named baseline blobs + `check-tokens.mjs` instrument | **pass** — (d) instrument re-run green here; (c)'s live re-take on the new skills table still owed (F3) |

None of the five was re-closed by this report; their status is the 2026-12-14 audit's, quoted with
the drift I re-verified.

## 7. Not executed in this environment

Named as not executed, not as passed:

- **Every browser-driven half.** No browser was driven in this dispatch: AC-16's live theme
  round-trip, AC-17's Tab walk, AC-20's live loading block, AC-23's live Esc/focus-ring, AC-25's
  live measures, AC-3's reload survival, and the rendered halves of AC-5/AC-9. Their evidence is
  the 2026-12-12 UAT run (`qa/07-qa-report-release-uat.md`) carried through the 2026-12-14 audit —
  a receipt this seat cites, not a run it made.
- **`black_box` gate.** The module gate reports `black_box: false`; the UAT lane owns it.
- **The Tauri bundle / installer path.** `mcp_provision.test.ts` and the provisioner digest pin
  (`502192f01`) are outside M-020's surface and outside this battery; not executed here.
- `tests/mcp_provision.test.ts`, `tests/workbench_data_paths.test.ts`, the M-019 and M-018 suites:
  outside the assigned battery, not run.

## 8. Findings and recommendations

- **F1 (recommendation, not a blocker) — `configuration_center.test.ts:58` (AC-12) cannot observe a
  dropped section mount.** It asserts the prefix order inside the section table; AC-17's test counts
  `id:/prefix:` entries. That is exactly why the skills section could fall out of the dialog while
  both files stayed green. The specific seam is now pinned by `skills_panel.test.ts:17`, but a
  general check ("every section id declared in `sections.ts` appears as a mounted
  `<ConfigurationCenter section="…" />` in `SettingsDialog.tsx`") does not exist. Owner: M-020 QA
  authoring wave. Cheap, and it is the defect class that just cost this module a cycle.
- **F2 (recommendation) — the skills/pane oracles are outside every declared gate.** `_gates.json`
  lists `skills_settings.test.ts` for M-019 (`:70`) and does not list `skills_panel.test.ts` or
  `mcp_provision.test.ts` at all. A future drift of the skills tab would therefore red no module
  gate; only a hand run. Owner: whoever owns `_gates.json` for M-019/M-020 (declare
  `node --test apps/desktop-ui/tests/skills_panel.test.ts`, and `mcp_provision.test.ts` under the
  module that owns the MCP provisioning surface).
- **F3 (owed UAT) — AC-17's Tab-walk enumeration and AC-25's (c) live number are stale** against the
  new skills table (and `McpConnections`' provisioning block). Re-take during the release UAT
  run; the criteria themselves stand.
- **F4 (note for the committing seat)** — the shared tree carries modifications this seat did not
  make: `docs/intel/_meta.json`, many `docs/modules/**/_evidence.json` files (other modules) and
  `M-020/_state.md`. `M-020/_evidence.json` itself is untouched and still holds the
  `2026-12-14T01:20:51.309Z` run (§2). Do not attribute any of them to the QA lane.
- **F5 (cleanup, carried)** — dead `.settings-empty` rule at `tokens.css:697` with no element using
  it (already named in the AC-25 note); cosmetic, not a screen.

## 9. Journal

`docs/JOURNAL.md` is outside this seat's write scope; the exact line for its author:

```
2026-12-14 — M-020/M-019 seam: the Kỹ năng tab of Settings mounts <SkillsPanel /> and <ConfigurationCenter section="skills" /> (apps/desktop-ui/src/components/settings/SettingsDialog.tsx:563-571, a0cbd8d0b). The wave-2 oracle apps/desktop-ui/tests/skills_panel.test.ts:19 had pinned the drifted single-mount shape and asserted the schema renderer absent; amended to require both mounts inside the tab block (2/3 red → 3/3 green). White-box gate green at 78241e62f: 17/25/1, exit 0.
```

## 10. Verdict

Pass at `78241e62f`: white-box gate exit 0 with `white_box: true` (43/43 executed, 0 fail), the
amended oracle green and shown to discriminate each mount, every AC's source-level oracle executed
here, and the five deferrals held to their re-audited receipts with the drift re-checked at HEAD.
Open items are the re-walk owed to AC-17/AC-25 and the two oracle-coverage recommendations (F1,
F2) — none of them shows a criterion failing on this revision.
