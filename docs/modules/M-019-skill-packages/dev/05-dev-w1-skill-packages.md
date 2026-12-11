# M-019 wave 1 — skill packages (F-067/F-068/F-069) — rework 2

## Work orders delivered
- WO-M019-01 F-067 — implemented; install now refuses every link component below the trusted floor, chunks dir reads, and returns a masked consent payload (`dry_run` returns `ready` and commits nothing).
- WO-M019-02 F-068 — implemented; `apply_upgrade` recomputes `apply_token` from the staged digest + target + versions and requires `staged.skill_id == skill_id`; skill ids are validated against `manifest._ID_RE` before any filesystem call.
- WO-M019-03 F-069 — implemented; `run_step` appends to `selection_traces` **and** the process trail `PROCESS_TRAIL`, which `create_app` publishes as `app.state.skill_trail`, so `GET /skills/selection` is live and never serialises a skill prompt (F-8).
- WO-M019-04 API — implemented; `root` is never taken from the body, every write verb receives `app.state.extensions.audit`, id routes reject non-ids, and the shipped boot (`run()`) now passes `SKILL_SETTING_KEYS` so the routes do not 503 (`DEFAULT_SETTING_KEYS` stays `()`).
- WO-M019-05 UI — implemented (render half); client sends snake_case `project_root`/`scope` (query on DELETE), pins carry the resolved project root, and Import is gated behind a Review step that renders the masked prompt excerpt, `requires_mcp` and `permissions`.

## Files changed (this rework)
`app/skills/loader.py` (chunk read, `refuse_linked_components`), `app/skills/install.py` (`target_pairs` with floors, link-refused commit, consent fields, `dry_run`, `_permissions`), `app/skills/manage.py` (`_require_skill_id`, token verification, pairs-based commit, audit on preview/pin/unpin), `app/skills/selection.py` (`PROCESS_TRAIL`), `app/agents/runtime.py`, `app/api/skills_router.py` (audit sink, id validation, no body root, trail serialisation), `app/api/server.py`, `apps/desktop-ui/src/components/skills/{skillsClient.ts,SkillsSection.tsx}`. Oracle files untouched (QA-owned).

## Tests owed (owners: qa-engineer)
- `pytest tests/test/acceptance/test_f067_skill_package_install.py …test_f068… …test_f069… -q` in `services/agent-orchestrator` → **33 passed** (F-067 12 incl. SEC-1 lying-size, F-068 12 incl. `test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside` and `test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused`, F-069 9) — run_call_00_6A2aAy83U6X2WeSLBA4H3349, re-confirmed inside run_call_00_ET_W7XsC3fs7MSI1oJN2swB9879.
- Regression slice (settings registry/api, ext loader/registry/manifest/hooks, runtime) → **89 passed, 1 skipped** (run_call_00_ET_W7XsC3fs7MSI1oJN2swB9879).
- UI half `node --test apps/desktop-ui/tests/skills_settings.test.ts` → **6 passed** (run_call_00_EH6SqUddVDiYfudCuVcO0833).
- Still owed by qa-engineer: an oracle asserting the consent block renders before Import and that install refuses a junction on its create path (`install._commit` has the check; no oracle covers it).

## Gates run
`python -m ruff check app tests` → All checks passed (exit 0). `python scripts/check_layers.py` → OK, 129 files (exit 0). `node node_modules/typescript/bin/tsc --noEmit` in `apps/desktop-ui` → exit 0, no diagnostics.

## Data and contract changes
No schema migration; nothing persisted was reinterpreted. Additive: `refuse_linked_components`, `target_pairs`, `install_package(dry_run=)`, `InstallReport.{prompt_excerpt,requires_mcp,permissions}`, `PROCESS_TRAIL`, `pin/unpin/preview(audit=)`; `DEFAULT_SETTING_KEYS` unchanged, catalogue widened only in the shipped boot. Rollback = revert these files.

## Method
Design D-1..D-9 with the review deltas: SEC-1 chunked dir read (mirrors zip), SEC-2 one F-049 `_is_link`/`_lstat` walk per write path with an explicit trusted floor, SEC-3 token recomputed server-side, SEC-4 dry-run consent, SEC-5 audit sink from app state, F-1 id regex. Rejected: `Path.is_symlink()` (blind to junctions), caller-supplied write root, trusting `source_sha256`/`from_version` from the request.

## Open risks
1. `qa-engineer`: no oracle yet for the consent payload or the install-side junction case; both behaviours exist and are reachable through the router.
2. `business-analyst` R-1: operation names still fall back to `loaded` + `decision` on the six-value `plugin_audit.event` CHECK (unchanged by design).
3. `solution-designer` W2-D2/D3 (lying-size reason code, `/skills/trace` vs `/skills/selection`, `skills.limits` vs `install_max_bytes`) remain design-wording items, not code.
