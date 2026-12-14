# Kỹ năng tab — remount `ConfigurationCenter section="skills"` (CONTRACT_SKILLS_SECTION_UNMOUNTED)

**Wave:** 1 · **Module:** M-020 workbench-ux · **Candidate HEAD:** `d21ecafd39673114a1423e759d6cd843c088ae6c`
**Finding closed:** reviewer/08-review-report.md:22 (blocking) — the skills tab mounted `<SkillsPanel />` only, so the `skills.` prefix's own section was mounted nowhere.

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

Shape is copied from the tools tab at `SettingsDialog.tsx:556-561` (`<McpConnections />` then `<ConfigurationCenter section="mcp" />` inside one `settings-stack`). `<SkillsPanel />` still renders first, so the M-019 install surface keeps its position and its `aria-label="Kỹ năng"` section; the schema-driven section now follows it in the same stack. `git diff --stat` for source: `SettingsDialog.tsx | 10 +-` — no other source file, no test file, no docs artefact touched.

**Assumption (as briefed):** keeping the shipped `skills.*` keys operable in the Configuration Center is M-020's contract (AC-11, five sections generated from `/settings/schema`); the `SkillsPanel` replaces the M-019 OD-1 *editor*, not the schema-driven section. The design plan agrees at `design/00-design-plan.md:49` — "K5 Kỹ năng (`skills.*`): `skills.limits/pins/selection`; install UI stays M-019 · nav · schema fields · M-019 note · save bar" — i.e. both mounts were always the design. Overturnable by business-analyst if AC-11/AC-12 are amended instead.

## Command receipts (all cwd `apps/desktop-ui`)

| # | Command | Result | Receipt |
|---|---|---|---|
| 1 | `npm run typecheck` (`tsc --noEmit`) | **exit 0**, no violations | lint tool, 0 violations |
| 2 | `node --test tests/configuration_center.test.ts tests/workbench_states.test.ts tests/workbench_a11y.test.ts tests/design_tokens_contract.test.ts` | **exit 0** — tests 25, pass 25, fail 0, skipped 0 | `run_call_01_Xs7DhBQiqJMP0TgGK9GT5655` |
| 3 | `node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts` | **exit 0** — tests 17, pass 17, fail 0, skipped 0 | `run_call_00_ZXM38OqYc4GfuuSk8YCo2409` |
| 4 | `npm run check:tokens` | **exit 0** — 0 colour literals outside `tokens.css`, 12 pairs ≥4.5:1 in both themes | build tool |
| 5 | `node --test tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` (M-020 gate, `docs/intel/_gates.json:75`) | **exit 0** — tests 1, pass 1, fail 0 | `run_call_00_1eXABNWwVhQ4PmplBUDF4138` |
| 6 | *(baseline, before the edit)* `node --test tests/skills_panel.test.ts` | **exit 0** — tests 3, pass 3, fail 0 | `run_call_00_xUEWg3DCxBojrI39cs6H9432` |
| 7 | *(after the edit)* `node --test tests/skills_panel.test.ts` | **exit 1** — tests 3, pass 2, **fail 1** | `run_call_02_F5feCDTSnwioA7oT3gii9017` |

Same suites re-run **one command per line from the workspace root** (per-file counts, not the grouped total): `node --test apps/desktop-ui/tests/configuration_center.test.ts` → exit 0, **8/8** (`run_call_00_pqVyPohizFALLq4xOWTB8474`); `node --test apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts` → exit 0, **12/12** (`run_call_01_ppXtKAeoxI7OpJgM8ml87730`); `node --test apps/desktop-ui/tests/app_shell.test.ts` → exit 0, **9/9** (`run_call_02_foI7HkVbRXBBaxPUx1Hz8491`); `npm run typecheck --prefix apps/desktop-ui` → exit 0; `npm run check:tokens --prefix apps/desktop-ui` → exit 0. Package build `npm run build --prefix apps/desktop-ui` (`tsc --noEmit && check-tokens && vite build`) → **exit 0, 70 modules transformed**, so the new JSX compiles in the production bundler, not only under `tsc`.

`app_shell.test.ts` and `f070_f071_contract.test.ts` are the `docs/intel/_gates.json:73` gate pair and stay green unedited.

## The one red suite — reported, not edited (brief item 3)

`apps/desktop-ui/tests/skills_panel.test.ts:16-25` fails at **:19**:

```
✖ the Ky nang tab renders the skills list, not the schema editor
  AssertionError: the tab mounts it
  expected: /tab === "skills" && <SkillsPanel \/>/
```

It asserts the *old single-mount rendering* in two ways:

- `:19` `assert.match(dialog, /tab === "skills" && <SkillsPanel \/>/)` — requires `<SkillsPanel />` to be the sole JSX expression after `tab === "skills" &&`; any container wrapper fails it, so it cannot coexist with the required two-component composition.
- `:20-24` `assert.doesNotMatch(dialog, /tab === "skills" && <ConfigurationCenter/)` with the message *"the raw schema renderer is gone from this tab"* — its stated intent is exactly the state the blocking finding calls a defect. It passes today only by a layout coincidence (my `<div className="settings-stack">` sits between `&&` and the component), and would flip red on a one-line reformat.

Provenance makes the ownership clear: the file is new in `a2cc94b38` ("fix(mcp,skills): name why an MCP server cannot start, and list the skills"), inside the `8466d553..HEAD` drift range the reviewer inspected — it was authored against the drifted single-mount tree and enshrined it as intent. The pre-drift tree mounted `section="skills"` here (reviewer row: *"pre-drift tree mounted `section="skills"` here"*).

Not edited: test oracles belong to QA, and the brief forbids test edits.

**Needed amendment (owner: qa-engineer):**

- `:19` → `assert.match(dialog, /<SkillsPanel \/>/)` (panel still mounted) **plus** `assert.match(dialog, /<ConfigurationCenter section="skills" \/>/)` (its schema section mounted in the same tab) — that pair is the AC-11 contract; a `tab === "skills" && <…` literal is what pinned the defect.
- `:20-24` → delete the `doesNotMatch`, or invert it into the positive match above; its message "the raw schema renderer is gone from this tab" contradicts `design/00-design-plan.md:49`.
- No other assertion in the file (catalog read, four states, pin/unpin, `install` copy) depends on the mount shape — they pass unchanged.

Impact is contained: `skills_panel.test.ts` is **not** in `docs/intel/_gates.json` white_box for M-020 (:72-76) nor in the M-020 declared suites, so no module gate is red. It *is* named in `docs/intel/_intake/TRI-1797060091652-7f71.json:136` (`node --test tests/skills_panel.test.ts tests/configuration_center.test.ts tests/app_shell.test.ts`) — that intake command fails on this one assertion until QA amends the oracle, so the parent lane should not read it as a product regression.

## Why AC-12's oracle missed the drift (feedback for QA, not a change request)

`configuration_center.test.ts:58-68` proves all five prefixes are *mapped* in `sections.ts` (text order `ui.`, `provider.`, `reasoning.`, `mcp.`, `skills.`, then `Nâng cao`) and `:117-120` proves ≥5 section entries — none of it proves a claimed prefix has a *mount*. A claimed-prefix-without-mount scan would have caught this class: for each entry in `SECTIONS`, assert `<ConfigurationCenter section="<id>" />` appears as often as the id is claimed (or that the fallback is the only unmounted one).

## Journal line (journal write not in this seat's grant)

```
2026-12-14 — M-020: remount `ConfigurationCenter section="skills"` beside `<SkillsPanel />` in the Kỹ năng tab (SettingsDialog.tsx:563-571); the three shipped `skills.*` keys were rendered in no section. `skills_panel.test.ts:19-24` still pins the drifted single mount — QA owes the oracle amendment.
```

## Open risks

| id | risk | owner |
|---|---|---|
| R-1 | `tests/skills_panel.test.ts:19-24` red until amended as above; blocks the intake command `TRI-1797060091652-7f71.json:136`, not the M-020 gate | qa-engineer |
| R-2 | Both mounts now read `GET /settings/schema` + `GET /settings` (SkillsPanel reads the catalog); on a slow orchestrator the tab shows two independent loading regions rather than one | qa-engineer (measure in the black-box UAT) |
| R-3 | Rendered proof not captured from this seat — the receipts above are source-contract oracles plus typecheck; the two-component stack (M-019 note, then the schema section with its save bar) is unverified visually until the black-box UAT run | qa-engineer |
