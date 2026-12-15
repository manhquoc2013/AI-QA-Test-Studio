# Kỹ năng tab — remount `ConfigurationCenter section="skills"` (CONTRACT_SKILLS_SECTION_UNMOUNTED)

**Wave:** 1 · **Module:** M-020 workbench-ux · **Reviewed candidate:** `d21ecafd39673114a1423e759d6cd843c088ae6c` · **Verified on:** `d29b46b92a63553972ba7459d48050ff42163ab3`
**Finding closed:** reviewer/08-review-report.md (blocking) — the skills tab mounted `<SkillsPanel />` only, so the `skills.` prefix's own section was mounted nowhere and the three shipped keys (`skills.limits`, `skills.pins`, `skills.selection`; `services/agent-orchestrator/app/api/server.py:114`, `settings/registry.py:348,354,360`) rendered in no popup section.

## Delta (the whole change)

One file, one composition expression — `apps/desktop-ui/src/components/settings/SettingsDialog.tsx:563-571`:

```tsx
// before :563
{tab === "skills" && <SkillsPanel />}

// after :563-571
{tab === "skills" && (
  <div className="settings-stack">
    {/* The M-019 install surface, then the section its `skills.`
        prefix owns (sections.ts:52): dropping the second mount
        renders skills.limits/pins/selection in no section at all. */}
    <SkillsPanel />
    <ConfigurationCenter section="skills" />
  </div>
)}
```

Shape is copied from the tools tab at `SettingsDialog.tsx:556-561` (`<McpConnections />` then `<ConfigurationCenter section="mcp" />` inside one `settings-stack`). `<SkillsPanel />` renders first (M-019 install surface keeps its position), the schema-driven section follows in the same stack. Only other touch in the file is the import at `:47`. No other source file, no test file, no docs artefact edited by this seat.

**Landing state on this attempt:** the 10-line change is already committed as `a0cbd8d0b` ("fix(desktop-ui): remount skills configuration section in settings dialog") and is present unchanged at current HEAD `d29b46b92`. `git status --porcelain -- apps/desktop-ui` and `git diff --stat -- apps/desktop-ui` are both empty — no further working-tree edit was needed; the on-disk composition was re-verified by grep (`SettingsDialog.tsx:563,568,569`).

**Assumption (as briefed):** keeping the shipped `skills.*` keys operable in the Configuration Center is M-020's contract (AC-11, five sections generated from `/settings/schema`); the `SkillsPanel` replaces the M-019 OD-1 *editor*, not the schema-driven section. The design plan agrees at `design/00-design-plan.md:49` ("K5 Kỹ năng (`skills.*`): `skills.limits/pins/selection`; install UI stays M-019 · nav · schema fields · M-019 note · save bar"). Overturnable by business-analyst if AC-11/AC-12 are amended instead.

## Command receipts (fresh on `d29b46b92`)

Grouped runs, cwd `apps/desktop-ui`:

| # | Command | Result | Receipt |
|---|---|---|---|
| 1 | `node --test tests/configuration_center.test.ts tests/workbench_states.test.ts tests/workbench_a11y.test.ts tests/design_tokens_contract.test.ts` | **exit 0** — tests 25, pass 25, fail 0, skipped 0 | `run_call_02_7sIzEPua32mwHuvK9nbI0472` |
| 2 | `node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts tests/skills_panel.test.ts` | **exit 0** — tests 20, pass 20, fail 0, skipped 0 | `run_call_03_fK8QNPslHbCOM3BdmgKl7914` |
| 3 | `npm run typecheck` (`tsc --noEmit`) | **exit 0**, no violations | lint tool, 0 violations |
| 4 | `npm run check:tokens` | **exit 0** — 51 files scanned, 0 colour literals outside `tokens.css`, 12 contrast pairs ≥4.5:1 in both themes | build tool |

Per-suite counts, exact file paths from the workspace root:

| Suite | Result | Receipt |
|---|---|---|
| `apps/desktop-ui/tests/configuration_center.test.ts` | exit 0 — 8/8 pass, 0 fail | `run_call_00_UGNAvlTQciqOsMmhpxhE4868` |
| `apps/desktop-ui/tests/workbench_states.test.ts` + `workbench_a11y.test.ts` | exit 0 — 12/12 pass, 0 fail | `run_call_01_3oz3CsnEyNwUN852TvjF2195` |
| `apps/desktop-ui/tests/app_shell.test.ts` | exit 0 — 9/9 pass, 0 fail | `run_call_02_X8OTBBTXnhXPgPLMTJsZ0585` |
| `apps/desktop-ui/tests/design_tokens_contract.test.ts` | exit 0 — 5/5 pass, 0 fail | `run_call_00_naJLfXjKrEGP6jJV1ID38133` |
| `apps/desktop-ui/tests/f070_f071_contract.test.ts` | exit 0 — 8/8 pass, 0 fail | `run_call_01_QRv1ADCMzB2rkMp28T9Z0504` (earlier `run_call_03_KUkleFo4o9IqiHWwCGKA3384`) |
| `apps/desktop-ui/tests/skills_panel.test.ts` | exit 0 — 3/3 pass, 0 fail | `run_call_04_I4OjXTTdP1MmsRuAKWVI3240` |

`app_shell.test.ts` and `f070_f071_contract.test.ts` are the `docs/intel/_gates.json:73` gate pair and stay green unedited. Totals reconcile: grouped #1 = 25 (configuration_center 8 + workbench_states/a11y 12 + design_tokens_contract 5); grouped #2 = 20 (app_shell 9 + f070_f071 8 + skills_panel 3).

Verbatim `Verify before returning` list, cwd workspace root (fresh, same tree `d29b46b92`):

| Command | Result | Receipt |
|---|---|---|
| `node --test apps/desktop-ui/tests/configuration_center.test.ts` | exit 0 — 8/8 pass, 0 fail | `run_call_01_TdfYB5vgoAMGGoORMGxE1251` |
| `npm run typecheck --prefix apps/desktop-ui` | exit 0, no violations | lint tool |
| `npm run check:tokens --prefix apps/desktop-ui` | exit 0 — 51 files, 0 colour literals outside `tokens.css`, 12 pairs ≥4.5:1 | build tool |
| `node --test apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts` | exit 0 — 12/12 pass, 0 fail | `run_call_02_m5Pni9lWCHnMynOUY4103846` |
| `node --test apps/desktop-ui/tests/app_shell.test.ts` | exit 0 — 9/9 pass, 0 fail | `run_call_03_G75ZRPdew4ctzqh3gyt22257` |

`design/00-design-plan.md:49` re-read to ground the assumption: S5 row reads "**Kỹ năng** (`skills.*`) — `skills.limits/pins/selection`; install UI stays M-019 — nav · schema fields · M-019 note · save bar".

## Prior red suite — now amended by QA and green

On attempt 1, `apps/desktop-ui/tests/skills_panel.test.ts:19-24` failed (2 pass / 1 fail) because it pinned the drifted single mount (`assert.match(dialog, /tab === "skills" && <SkillsPanel \/>/)` plus a `doesNotMatch` on `ConfigurationCenter`). Per brief item 3 it was reported, not edited. In the current tree that oracle has been amended by its owner (now `:17-36`) to slice the skills-tab block and assert **both** `<SkillsPanel />` and `<ConfigurationCenter section="skills" />`; it passes 3/3 unmodified by this seat (`run_call_04_I4OjXTTdP1MmsRuAKWVI3240`). The reviewer's own re-review at `dbb75a547` also records `verdict: Pass` and confirms both mounts at `SettingsDialog.tsx:563-571` (reviewer/08-review-report.md:14).

## Why AC-12's oracle missed the drift (feedback for QA, not a change request)

`configuration_center.test.ts:58-68` proves all five prefixes are *mapped* in `sections.ts` and `:117-120` proves ≥5 section entries — none of it proves a claimed prefix has a *mount*. A claimed-prefix-without-mount scan would catch this class: for each `SECTIONS` entry, assert `<ConfigurationCenter section="<id>" />` appears; only the fallback (`advanced`) is reachable without its section being listed in `SETTINGS_SECTIONS` (it is still mounted at `SettingsDialog.tsx:573`).

## Journal line (journal write not in this seat's grant)

```
2026-12-14 — M-020: remount `ConfigurationCenter section="skills"` beside `<SkillsPanel />` in the Kỹ năng tab (SettingsDialog.tsx:563-571); the three shipped `skills.*` keys were rendered in no section. Landed in a0cbd8d0b; skills_panel.test.ts amended by QA to assert both mounts (3/3 green on d29b46b92).
```

## Open risks

| id | risk | owner |
|---|---|---|
| R-1 | Both mounts in the skills tab read independently (`SkillsPanel` reads `/catalog/defaults`, `ConfigurationCenter` reads `/settings/schema` + `/settings`); on a slow orchestrator the tab shows two loading regions rather than one | qa-engineer (measure in the black-box UAT) |
| R-2 | Rendered/visual proof of the two-component stack (skills list, then schema section with save bar) is not captured from this seat — receipts are source-contract oracles, typecheck and token check; the black-box UAT covers it | qa-engineer |
| R-3 | `tests/skills_panel.test.ts` (the oracle that reds when either skills mount is removed) is not listed in `docs/intel/_gates.json` M-020 `white_box_scopes`; reviewer logs this as a suggestion (report row 20) | qa-engineer / gates owner |
