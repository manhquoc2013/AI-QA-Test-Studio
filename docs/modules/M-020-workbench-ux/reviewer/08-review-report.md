---
feature-id: M-020 (F-072, F-073)
stage: engineering-code-reviewer
agent: code-reviewer
module: M-020
claim_key: M-020
revision: a0cbd8d0b64d34a90f869ab1b0551a1c6e16766c
verdict: Pass
date: 2026-12-14
last-updated: 2026-12-14
---
Fresh review at the moved tree: candidate `a0cbd8d0b`, drift `8466d553..HEAD` = 13 files, 780+/7- under `apps/desktop-ui`.

**Earlier blocker cleared.** `SettingsDialog.tsx:563-571` mounts the catalog plus `ConfigurationCenter section="skills"` in one `settings-stack` — the tools-tab shape at `:556-561`; `sections.ts:52-55` maps `skills.` to section `skills`. All five schema sections mount exactly once (`:394` general, `:550` providers, `:554` reasoning, `:559` mcp, `:569` skills, `:573` advanced), so AC-12's fifth section is reachable again; no duplicate mount, dead branch or doubled save bar (`SkillsPanel` has none, each `ConfigurationCenter` has one). Esc/Tab containment and focus restore (`:113-210`) and the nav (`:342-354`) are byte-identical to 8466d553 — the only product hunks are the import `:47` and the skills block. AC-25(b)/AC-20 hold: the shell stays in `SettingsDialog.tsx` per design D-3, which `app_shell.test.ts:140-142` (frozen) requires. AC-13: neither new panel binds a stored value to a control (`McpConnections` renders id/state/last_error only; the TM-1 token stays in request headers `:203-206`), and `ac13_secret_negative.test.ts` reads `SchemaField.tsx`, untouched by the drift.

Gates cited — I ran: `npm run typecheck` → exit 0; `npm run check:tokens` → exit 0 (51 files, 0 colour literals, contrast floor holds in both themes). Developer receipts at the candidate: configuration_center 8/8, workbench_states+workbench_a11y 12/12, app_shell 9/9, `npm run build` exit 0. QA wave 2 (`8466d5532`, archived `qa/07-qa-report-w2.md:243-246`) green on all declared commands incl. the AC-13 negative file; QA re-run on `a0cbd8d0b` is due at the release gate and belongs there, not to this verdict. `gates.json:72-76` declares exactly the three M-020 commands.

Scope: full reads of `McpConnections.tsx`, `SkillsPanel.tsx`, `ConfigurationCenter.tsx:174-226`, `sections.ts`, `SettingsDialog.tsx:44-47,86-102,104-230,311-356,480-581`, `app_shell.test.ts:128-155`, `configuration_center.test.ts` AC-12, `workbench_a11y.test.ts`, `workbench_states.test.ts:25-130`, `ac13_secret_negative.test.ts`, `skills_panel.test.ts`; diff of all 13 drift paths and `_gates.json`.

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| suggestion | medium × high | `apps/desktop-ui/tests/skills_panel.test.ts:19` | Suite is red at HEAD: it matches the literal `/tab === "skills" && <SkillsPanel \/>/`, which the new multi-line block replaced, so `node --test tests/skills_panel.test.ts` fails 1 of 3. Undeclared in `gates.json`, so no gate breaks, but the repo is not all-green. | read of both files: `SettingsDialog.tsx:563-571` vs the regex | Widen the assertion to the composition (`<SkillsPanel />` and `section="skills"` both present), not the old one-line shape. | F-069 test author / QA |
| suggestion | medium × high | `apps/desktop-ui/tests/configuration_center.test.ts:58` | The AC-12 oracle asserts only `sections.ts` prefix order, so the d21ecafd regression (skills section unmounted) stayed green through a declared gate — the same unmount can recur unnoticed. | my earlier pass found the unmount while this gate was green | Add a mount assertion per section id (`section="skills"`, …) over `SettingsDialog.tsx`. | QA |
| suggestion | low × high | `apps/desktop-ui/src/components/settings/SettingsDialog.tsx:565-567` | The comment calls `<SkillsPanel />` "the M-019 install surface"; it is F-069's catalog (`settings/SkillsPanel.tsx:2`, `fetchCatalogDefaults`). The real M-019 install/upgrade/pin export `components/skills/SkillsPanel.tsx:2` is imported nowhere — pre-existing orphan, now hidden by the comment. | grep of `src/**` for `from "…SkillsPanel"`: one importer, `SettingsDialog.tsx:47` → `./SkillsPanel` | Reword the comment to name the catalog, and route the M-019 mount decision to its owner. | M-019 |
| nit | low × high | `apps/desktop-ui/src/components/settings/SkillsPanel.tsx:47-50` | The tab now carries two sibling regions named `Kỹ năng` with adjacent `h3` of the same text (`ConfigurationCenter.tsx:199-202`), so the landmark list cannot distinguish catalog from schema section. | read of both render trees | Give the catalog panel a distinct accessible name ("Danh mục kỹ năng đi kèm"). | frontend |
| suggestion | low × possible | `apps/desktop-ui/src/components/settings/McpConnections.tsx:335` | A failed `GET /mcp/provision` is swallowed and the panel renders the idle "Chưa cài" state until the user clicks; documented in the catch, and the button does surface the real reason. | read `:327-339` | Keep as F-048/M-018 debt; no M-020 criterion depends on it. | F-048 / M-018 |

**Verdict: Pass** on `a0cbd8d0b` — no blocker remains; every row above is a recommendation under the passing verdict.

Untested edges: no browser render receipt for the composed skills tab (source-level composition only; QA wave owns the rendered claim); the packaging drift (`nsis/provision-hooks.nsh`, `stage-sidecars.mjs`, `vendor-mcp.mjs`) is outside M-020's contract and unexercised here; `skills_panel.test.ts` and `mcp_provision.test.ts` are in no declared gate.
