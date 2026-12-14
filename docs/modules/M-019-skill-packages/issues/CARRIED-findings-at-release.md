# Carried findings at M-019 release (a5a4c2763)

Recorded 2026-12-11 by the M-019 lane at release. The generated `release/10-release-note.md`
prints "Known defects: None" and "Recommendations: None recorded"; the three validator
reports (`security/06-security-review.md`, `reviewer/08-review-report.md`,
`evidence-audit/09-evidence-audit-report.md`) do carry residual items. None of them blocks
the release (all three stages recorded Pass on source `62f9ef0c7` / release `a5a4c2763`);
they are listed here so the next lane and the operator can see them without re-reading four
reports.

## Status 2026-12-14 — closed

`N-1`, `N-2`, `N-3`, `N-6`, `R-A`, `R-B` and `R-E` are closed. Each is pinned by an oracle
that fails if its fix is reverted:

| Finding | Oracle | Where |
|---|---|---|
| N-1 | `test_ac1_import_refuses_a_source_swapped_after_consent`, plus the panel binding the install to the consent digest in `apps/desktop-ui/src/components/skills/skillsClient.ts` | `test_f068:1793` |
| N-2 | `test_ac17_router_refusal_writes_one_deny_row` | `test_f068:1870` |
| N-3 | `test_ac3_dir_source_refuses_a_junction_inside_the_tree` | `test_f067:856` |
| N-6 | `test_ac9_workspace_pin_governs_a_workspace_apply_without_project_root` | `test_f068:1919` |
| R-A | `test_ac9_two_layer_pin_the_load_and_the_gate_see_one_merged_map` | `test_f068:1986` |
| R-B | `test_ac17_selection_charges_the_prompt_it_actually_sends` | `test_f068:2110` |
| R-E | `test_ac10_partial_removal_failure_writes_one_audit_row` | `test_f068:2211` |

## Fixed during the lane (evidence kept, no debt)

- SEC-1 cap enforced after staging + unbounded directory read — fixed (streamed cap+1, chunked dir reads), oracle `test_ac3_zip_lies_about_file_size_and_is_refused_at_cap`.
- SEC-2 no link refusal on create/replace/delete — fixed (`refuse_linked_components`, junction-aware), oracles `test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside`, `test_ac10_install_through_the_router_refuses_a_linked_component`.
- SEC-3 `apply_token` never verified — fixed (recomputed from staged digest + target + versions; `skill_id` equality), oracle `test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused`.
- F-1 `skill_id` path traversal — fixed (`_ID_RE` + `..` refusal on every id route).
- AC-9 pin not enforced on upgrade — fixed (`_governing_pins` + `pinned` gate before digest/token/swap), oracle `test_ac9_pin_blocks_upgrade_and_unpin_restores_latest`.
- AC-9 pin not applied at load — fixed (`apply_pins` projects the resolved LoadReport, global cache not rewritten), oracle `test_ac9_pin_governs_the_load_path_and_the_step_prompt` (`test_f068:1678`).
- AC-10 uninstall wrote one audit row per removed directory — fixed (one row per operation, `removed_paths` in `detail`), design D-7 amended, oracle `test_ac10_uninstall_writes_exactly_one_audit_row`.

## Open, non-blocking, with owners

| # | Item | Severity | Owner | Closure oracle / next action |
|---|---|---|---|---|
| N-1 | Install is not bound to a digest presented at consent (`expected_sha256` not sent by the panel) | Low | backend-developer | `test_ac1_import_refuses_a_source_swapped_after_consent` |
| N-2 | Router-level refusals (`_skill_id`, `_scope`, `_project_root`) write no audit row | Low | backend-developer | `test_ac17_router_refusal_writes_one_deny_row` |
| N-3 | A directory source is checked with `Path.is_symlink()` (misses a Windows junction) while `os.walk` descends | Low | backend-developer | `test_ac3_dir_source_refuses_a_junction_inside_the_tree` |
| N-6 | With no registered project named, `_governing_pins` reads only the global layer, so a workspace pin does not govern a `scope=workspace` apply that omits `project_root` | Low | backend-developer | `test_ac9_workspace_pin_governs_a_workspace_apply_without_project_root` |
| R-A | `AgentRuntime.governing_pins` reads one layer's map whole while `skills_router._governing_pins` merges global⊕workspace⊕project — a workspace pin written after a project pin exists is invisible at load but enforced by the upgrade gate | Medium × rare | backend-developer | align both resolvers, oracle pinning at two layers |
| R-B | Selection charge is computed before `selection.prompt` is appended, so the trace can undercount and the gate can refuse what `select()` admitted | Medium × possible | backend-developer | charge after augmentation, oracle on `tokens_charged` |
| R-C | AC-9 pin-vs-pin precedence through `governing_pins()` is unoracled (the oracle passes `skill_pins=` directly) | Low | solution-designer → qa-engineer | state the precedence rule in D-4, then an oracle |
| R-D | The cadence oracle counts against a permissive fake sink; the six-value writer's `loaded` coercion is unexercised for `/skills` verbs | Low | qa-engineer | oracle against the real `PluginAuditWriter` |
| R-E | A partial `rmtree` failure leaves zero audit rows for a removal that already happened | Low | backend-developer | sweep + row on the failure path |
| R-F | Caps ship as one `skills.limits` object at 8 MiB vs design D-2/AC-3 `skills.install_max_bytes=10485760` and two keys; routes are `/skills/selection` vs D-7 `/skills/trace`; dry-run `status="ready"` and the flat `skills.pins` shape are oracle-pinned but unnamed in the frozen design | Doc/contract | solution-designer + business-analyst | amend D-2/D-7/D-4 (OD-2 already marks the cap figure overturnable) |
| R-G | R-1: `plugin_audit.event` CHECK admits six values, so install/upgrade/uninstall/pin all land as `event='loaded'` with the operation in `decision` | Contract | business-analyst | amend BR-3 or accept the six-value set explicitly |
| R-H | The skills panel is not mounted in the settings shell | By design | M-020 F-072 (OD-1) | M-020 mounts `<SkillsPanel/>` |
| R-I | MF-4's UI half is a source-text contract, not a rendering assertion; no rendered-UI receipt exists | Coverage | qa-engineer / M-020 | rendered capture once the panel is mounted |
| R-J | win32 has no symlink privilege (junction branch only), a connection-injected app does not boot the extension loader, the production `rolled_back` path is only reachable via a forced report, and there is no full HTTP `dry_run:true` case | Coverage | qa-engineer | run on a POSIX CI plus a boot-level app fixture |

## Residuals after closure (2026-12-14)

- **S-1 (Low, accepted by design).** The install route still treats `expected_sha256` as
  optional (D-1 makes the checksum optional by contract), so only the panel is digest-bound;
  a direct `POST /skills/install` can still install an unverified staged copy. Making it
  mandatory needs a design amendment, not a code fix.
- **S-2 / S-3 / S-4 (Low, closed).** Project-scope pin without `project_root`
  (`test_ac9_project_pin_governs_preview_and_apply_without_a_project_root`, `test_f068:2403`);
  unaudited empty pin version (`test_ac9_empty_pin_version_is_one_typed_refusal_and_one_deny_row`,
  `test_f068:2476`); inventory reading one pin layer
  (`test_ac9_workspace_pin_is_pinned_in_the_inventory_the_gate_refuses`, `test_f068:2512`);
  and a failing audit sink no longer turns a decided refusal into a 500 while writes stay
  fail-closed (`test_f068:2588`).
- **Pin-layer revision (found by verification, closed).** `pin_skill` / `unpin_skill` took
  `if_revision` from the settings ladder, so a second pin at a narrower layer was refused
  `StaleRevision: current is 0`; both now write against the target layer's own row and a
  narrower layer is never seeded with a wider map
  (`test_ac9_two_pin_layers_each_hold_their_own_entry_then_unpin_both`, `test_f068:2284`).
  This narrows R-C: the two-layer pin is now oracled end to end.
- `R-H` stands closed by M-020 F-072 (the settings shell mounts the skills panel).

## Debt sweep 2026-12-14 (design + coverage)

- **S-1 — documented, still open by contract.** Recorded as amendment **A-1** in
  `design/00-design-plan.md`: D-1 keeps the checksum optional for non-panel callers; the panel always
  sends it. Making it mandatory is a design change for MCP tools/scripts, not a defect.
- **R-C — closed.** Amendment **A-4** states the precedence rule (global ⊕ workspace ⊕ project,
  narrower wins per id, one resolver) and `test_ac9_two_layer_pin_the_load_and_the_gate_see_one_merged_map`
  pins it.
- **R-D — closed.** `test_ac17_a_skills_verb_writes_through_the_real_plugin_audit_writer` drives the
  real `PluginAuditWriter` over a migrated database: install and pin land as two `loaded` rows with
  `decision=allow`, `kind=skill`, `plugin_id=SK-9`.
- **R-F — closed by amendment.** **A-2** (cap is one `skills.limits` object at 8 MiB / 2000 entries),
  **A-3** (route is `GET /skills/selection`), **A-4** (flat `skills.pins` map).
- **R-G — closed by amendment A-5.** The six-value CHECK stands; the operation rides `detail`.
- **R-I — still open.** No rendered-UI receipt: the panel's UI half is asserted as a source-text
  contract; a rendered capture needs a running desktop shell and an operator session.
- **R-J — partially closed.** The POSIX half is now proven for the extension-tree controls (see
  `docs/modules/M-014-extension-platform/issues/RISK-open-residuals.md`, S-2/T-01/T-03 closed on a
  Linux runner 2026-12-14). A connection-injected app not booting the extension loader and a
  boot-level HTTP `dry_run` fixture remain without a host that can run them.

## Verification (2026-12-14)

| Command | Where | Result |
|---|---|---|
| `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | 56 passed (12 new oracles) |
| `python -m ruff check app tests` | `services/agent-orchestrator` | All checks passed |
| `python scripts/check_layers.py` | repo root | OK — 132 files, imports clean |

## Operator action (resolved 2026-12-14)

`docs/intel/_gates.json` now declares `white_box_scopes["M-019"]`, so the module's acceptance
files are what the white-box gate runs. The entry and its history:
`docs/modules/M-019-skill-packages/issues/OPERATOR-hold-gates-white-box-scope.md`.
