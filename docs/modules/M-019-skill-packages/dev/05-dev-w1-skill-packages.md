# M-019 wave 1 — skill packages (F-067/F-068/F-069)

## Work orders delivered
- WO-M019-01 F-067 — implemented: streamed cap (abort at cap+1, counting bytes as written), `ZipInfo.file_size` untrusted, free-space floor, name normalisation, symlink refusal, canonical digest, `.old-*` swap + rollback, one audit row per case.
- WO-M019-02 F-068 — implemented: `list_skills` (effective level, shadowed copies, pin filter), `preview_upgrade` writes nothing, digest-bound `apply_upgrade`, `pin/unpin_skill`, `uninstall_skill` (builtin read-only, link + outside-path refusal).
- WO-M019-03 F-069 — implemented: `RunContext`/`SelectionOutcome`/`StepSelectionTrace`, `SkillRegistry.select` on `when → requires.mcp → token_budget`, `run_step(skills=, context=)` + `selection_traces`; `prepare` untouched.
- WO-M019-04 API — implemented: 8 operations on 7 `/skills` paths behind `_require_settings_token`; `SKILL_SETTING_KEYS` (limits/pins/selection), `DEFAULT_SETTING_KEYS` stays `()`; builtin/unknown scope and unregistered root → 403.
- WO-M019-05 UI — implemented (render half): `skillsSettings.ts` model, `SkillsSection`/`SkillsPanel`, `skillsClient` (8 routes), `reasonLabels`; `SettingsDialog.tsx` untouched per OD-1 (its `id: "skills"` entry already satisfies the oracle).

## Files changed
New `app/skills/{__init__,loader,install,manage,selection}.py`, `app/api/skills_router.py`, `apps/desktop-ui/src/components/skills/{skillsSettings.ts,reasonLabels.ts,skillsClient.ts,SkillsSection.tsx,SkillsPanel.tsx}`; edited `app/extensions/loader.py` (package dirs, `LoadReport.shadowed`, `last_load`, `level_dirs`), `app/extensions/manifest.py` (`WhenCondition`), `app/extensions/skills/registry.py`, `app/agents/runtime.py`, `app/api/server.py`, `app/settings/registry.py`.

## Tests owed (oracle files stay with qa-engineer)
- AC-1..5 `pytest tests/test/acceptance/test_f067_skill_package_install.py -q` (cwd `services/agent-orchestrator`) → 11 passed (run_call_00_ET_Bxjs2UCx5pp4UUe9fZYV6531); AC-6..11 `…test_f068_skill_scope_version.py -q` → 8 passed (run_call_00_ET_RF3fozyZbzi5Ft9nEW0A1431); AC-12..17 `…test_f069_skill_selection_runtime.py -q` → 9 passed (run_call_00_ET_EsTmEXvinCdIuVuDNDvv7932).
- UI half `node --test apps/desktop-ui/tests/skills_settings.test.ts` → 6 passed (run_call_00_Akq864yBqMgvOY5SmKVq4803). Regression slice (loader/registry/manifest/hooks/runtime/settings) → 84 passed, 1 skipped (run_call_00_ET_div0KVQWb8ZjgFs40ZKu8254).
- Owed, no oracle exists: lying-zip `file_size` (D-1), `apply_token` swap refusal, uninstall link refusal — the design map names tests absent from the shipped files (risk 1).

## Gates run
`python -m ruff check app/skills app/extensions app/agents/runtime.py app/api/*.py app/settings/registry.py` → All checks passed (exit 0). `node node_modules/typescript/bin/tsc --noEmit` in `apps/desktop-ui` → exit 0 (after adding `Field htmlFor`). WO-04 scratch probe (session dir): 8 operations, anonymous 401, list 200, builtin 403, `scope=global` 403, unregistered `project_root` 403, `DEFAULT_SETTING_KEYS == ()`.

## Data and contract changes
No schema migration. Additive only: loader package-dir scan + `LoadReport.shadowed` (digest payload unchanged, two-load determinism still green), three typed keys, `/skills` routes, `run_step` keyword args defaulting to old behaviour. Rollback = revert the additive files; nothing persisted was reinterpreted. A project install writes **both** declared project dirs (D-3) so F-067 AC-1 and F-068 AC-7 read one copy.

## Method
Design plan D-1..D-9, thresholds verbatim (caps inclusive, `>` gates). Rejected: OS-temp staging (non-atomic rename), trusting archive size, one project-level dir. Audit events: `audit_row` sends the operation name and falls back to `loaded` + `decision` on the six-value CHECK (D-7 R-1).

## Open risks
1. `qa-engineer`: design's acceptance map cites `test_ac3_zip_lies_about_file_size…`, `test_ac6_unregistered_project_root_is_refused`, `test_ac7_apply_token_bound…`, `test_ac10_uninstall_refuses_linked…` — none exist in the shipped oracle files, so SEC-1/2/3 have no executable oracle.
2. `solution-designer`: BR-3 operation events vs `plugin_audit.event` CHECK — shipped as a documented fallback; the schema decision is still owed.
3. F-072 (`M-020`): mount `<SkillsPanel/>`; `SettingsDialog` still shows its placeholder. Builtin rows are hidden from the inventory (`include_builtin=True` reveals them) because AC-11 wants exactly the writable skills.
