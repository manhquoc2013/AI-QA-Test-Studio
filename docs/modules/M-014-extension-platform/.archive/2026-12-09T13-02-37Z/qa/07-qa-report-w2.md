---
module: M-014
stage: engineering-qa-engineer-wave-2
status: complete
verdict: pass
revision: c97b99f72c3bc574380056d660e671187329d3a7
date: 2026-12-09
owner: qa-engineer
---

# QA wave 2 — Extension Platform (M-014)

Full acceptance oracle executed against the committed validation candidate
`c97b99f72c3bc574380056d660e671187329d3a7` ("chore(candidate): M-014 validation candidate").

## 1. Revision and tree under test

| Item | Value |
|---|---|
| Commit | `c97b99f72c3bc574380056d660e671187329d3a7` |
| Working tree, `services/agent-orchestrator` | clean (`git status --porcelain` empty for that path) |
| Working directory for every run | `D:/Works/Tools/AI-QA-Test-Studio/services/agent-orchestrator` |
| Runner | `pytest` 9.2.0, Python 3.12.3 (win32), configfile `pyproject.toml` |
| Product code edited by this stage | none |
| Oracle files edited by this stage | `tests/test/test_account_lease.py` only — the QA-owned version-pin generalisation authorised in the dispatch note (§5) |
| `_state.md` / `_gates.json` | not touched |

**Brief premise corrected.** The work statement said the rules engine, skill registry,
MCP registry, hooks and builtin samples were "NOT implemented yet". That is not true of the
committed candidate: `git ls-tree -r HEAD -- services/agent-orchestrator/app/extensions`
lists `rules/{engine,pattern}.py`, `skills/registry.py`, `mcp/{registry,client,process}.py`,
`hooks.py`, `builtin/{rules,skills,mcp}/*.json`, plus the `rule_engine.py` / `skill_registry.py` /
`mcp_registry.py` compatibility shims. The oracle was therefore run against the complete
implementation, not a partial one, and it is green.

## 2. Executed commands and verbatim output

### 2.1 The ten extension oracle files (the exact-file test command)

Command:

```
pytest -q tests/test/test_ext_manifest.py tests/test/test_ext_loader.py \
  tests/test/test_ext_permissions.py tests/test/test_ext_audit.py \
  tests/test/test_ext_migration_v4.py tests/test/test_ext_rule_engine.py \
  tests/test/test_ext_skill_registry.py tests/test/test_ext_mcp_registry.py \
  tests/test/test_ext_hooks.py tests/test/test_ext_builtin_samples.py
```

Receipt `run_call_00_IhJlm4F2QttEEa768IXS4897`, exit code 0:

```
...........s......s......................................                [100%]
============================== warnings summary ===============================
tests/test/test_ext_loader.py::test_override_three_levels_single_row
tests/test/test_ext_loader.py::test_two_loads_byte_identical_no_duplicate_audit
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\tests\test\test_ext_loader.py:104: ExtensionsWarning: plugin 'R-01' shadows the builtin manifest
    return loader.load_extensions(root, **kwargs)

tests/test/test_ext_builtin_samples.py::test_builtin_override_records_hash_and_one_row
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\app\extensions\hooks.py:135: ExtensionsWarning: plugin 'R-API-STATUS' shadows the builtin manifest
    outcome = load_extensions(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
55 passed, 2 skipped, 3 warnings in 7.27s
```

Repeat run with `-v` (receipt `run_call_00_w9wejlgkee8O4wDRcsmo3113`, exit code 0) — the two
skips named, and collection count confirming nothing was silently deselected:

```
platform win32 -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\quoctm\AppData\Local\Programs\Python\Python312\python.exe
cachedir: .pytest_cache
rootdir: D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator
configfile: pyproject.toml
plugins: anyio-4.15.1, platformdirs-4.12.4
collecting ... collected 57 items

tests/test/test_ext_loader.py::test_symlink_manifest_rejected SKIPPED    [ 21%]
tests/test/test_ext_permissions.py::test_symlink_swap_after_check_denied_zero_bytes SKIPPED [ 33%]
...
================== 55 passed, 2 skipped, 3 warnings in 7.47s ==================
```

55 passed + 2 skipped = 57 collected. The run is repeatable: two independent runs on the same
bytes, identical counts, no failure — not a flake.

### 2.2 Collateral files: `test_account_lease.py` + the two F-035 site-model files

Command:

```
pytest -q tests/test/test_account_lease.py \
  tests/test/test_explorer_site_model_store.py tests/explorer/test_site_model_store.py
```

Receipt `run_call_01_5ihnMATVEZdDCDa4BsFC1307`, exit code 0:

```
................                                                         [100%]
16 passed in 1.32s
```

Repeat with `-v` (receipt `run_call_00_ud7Q9yL8ogSLUcRmMVC71302`), exit code 0:

```
collecting ... collected 16 items
============================= 16 passed in 1.41s ==============================
```

16 passed / 16 collected across the three files. The runner receipt retains the aggregate only,
not the per-file split; no failure was reported for any of the three.

## 3. Per-AC result (all 20 acceptance criteria)

Mapping is `qa/acceptance-map.json` (42 AC entries → tests in the ten extension files). Every
mapped test executed in §2.1; every one passed except the single skip noted against AC-F051-1.

| AC | Covering test(s) — file::test | Result |
|---|---|---|
| AC-F048-1 | `test_ext_loader.py::test_override_three_levels_single_row` | **GREEN** |
| AC-F048-2 | `test_ext_builtin_samples.py::test_clean_install_loads_three_builtin_samples` | **GREEN** |
| AC-F048-3 | `test_ext_rule_engine.py::test_block_finding_names_rule_path_and_line`; `test_ext_hooks.py::test_block_finding_stops_pipeline_writes_blocked_json_one_audit_row`; `test_ext_rule_engine.py::test_warn_severity_does_not_block` | **GREEN** |
| AC-F048-4 | `test_ext_manifest.py::test_negative_token_budget_and_bad_requires_rejected`; `test_ext_loader.py::test_invalid_plugin_rejected_valid_ones_loaded_no_raise`; `test_ext_manifest.py::test_valid_rule_skill_and_mcp_round_trip`; `test_ext_manifest.py::test_extra_field_forbidden`; `test_ext_manifest.py::test_unknown_kind_rejected` | **GREEN** |
| AC-F048-5 | `test_ext_loader.py::test_two_loads_byte_identical_no_duplicate_audit` | **GREEN** |
| AC-F049-1 | `test_ext_skill_registry.py::test_budget_exceeded_blocks_before_llm_call`; `test_ext_hooks.py::test_before_step_requires_mcp_refuses_before_any_call` | **GREEN** |
| AC-F049-2 | `test_ext_skill_registry.py::test_requires_mcp_unavailable_refuses_before_llm_call`; `test_ext_skill_registry.py::test_requires_mcp_is_checked_before_budget` | **GREEN** |
| AC-F049-3 | `test_ext_loader.py::test_skill_override_shadowed_once` | **GREEN** |
| AC-F049-4 | `test_ext_manifest.py::test_negative_token_budget_and_bad_requires_rejected` | **GREEN** |
| AC-F049-5 | `test_ext_hooks.py::test_budget_boundary_equal_allowed_one_over_blocked`; `test_ext_skill_registry.py::test_replay_does_not_charge_tokens` | **GREEN** |
| AC-F050-1 | `test_ext_mcp_registry.py::test_two_servers_healthy_with_overlapping_span` | **GREEN** |
| AC-F050-2 | `test_ext_mcp_registry.py::test_probe_failure_marks_restarting_keeps_peer_healthy` | **GREEN** |
| AC-F050-3 | `test_ext_mcp_registry.py::test_restart_cap_fails_closed_and_drops_tools` | **GREEN** |
| AC-F050-4 | `test_ext_mcp_registry.py::test_stop_leaves_no_live_child` | **GREEN** |
| AC-F050-5 | `test_ext_mcp_registry.py::test_duplicate_server_id_single_spawn_and_namespaced_tools`; `test_ext_loader.py::test_duplicate_server_id_resolved_once` | **GREEN** |
| AC-F051-1 | `test_ext_permissions.py::test_write_outside_scope_denied_file_hash_unchanged`; `test_ext_permissions.py::test_scope_lookalike_prefix_and_traversal_denied`; `test_ext_permissions.py::test_symlink_swap_after_check_denied_zero_bytes` (**SKIPPED**) | **GREEN** on 2 of 3 executed; 1 covering test **unverified** (host-bound symlink skip, §6) |
| AC-F051-2 | `test_ext_permissions.py::test_network_denied_before_socket_open`; `test_ext_permissions.py::test_network_canonicalisation_denied`; `test_ext_permissions.py::test_redirect_hop_recheck_denies_second_hop` | **GREEN** |
| AC-F051-3 | `test_ext_migration_v4.py::test_audit_table_rejects_update_and_delete`; `test_ext_migration_v4.py::test_insert_via_writer_succeeds_on_v4`; `test_ext_audit.py::test_row_shape_and_append_failure_aborts_action` | **GREEN** |
| AC-F051-4 | `test_ext_audit.py::test_row_shape_and_append_failure_aborts_action`; `::test_append_once_dedupes_loaded_override_and_rejected_only`; `::test_hundred_denies_write_hundred_rows`; `::test_writer_thread_reentry_raises_not_deadlock`; `::test_verify_triggers_detects_missing_append_only_trigger`; `test_ext_migration_v4.py::test_project_delete_keeps_audit_rows_and_no_drop_trigger` | **GREEN** |
| AC-F051-5 | `test_ext_migration_v4.py::test_ladder_step_transactional_idempotent_newer_refused`; `test_ext_migration_v4.py::test_v4_step_has_no_if_not_exists_and_rolls_back` | **GREEN** |

Score: **20 / 20 green**, of which AC-F051-1 is green on its executed covering tests with one
covering case host-skipped (unverified, not proven).

## 4. Remaining failures, grouped by missing work order

**None.** Zero failures across 57 collected extension items and 16 collateral items.

| Work order | Delivered on the candidate? | Covering evidence |
|---|---|---|
| WO-ext-rules (rules engine) | yes — `app/extensions/rules/{engine,pattern}.py` | `test_ext_rule_engine.py`, AC-F048-3 |
| WO-ext-skills (skill registry) | yes — `app/extensions/skills/registry.py` | `test_ext_skill_registry.py`, AC-F049-* |
| WO-ext-mcp (MCP registry/lifecycle) | yes — `app/extensions/mcp/{registry,client,process}.py` | `test_ext_mcp_registry.py`, AC-F050-1..5 |
| WO-ext-hooks | yes — `app/extensions/hooks.py` | `test_ext_hooks.py`, AC-F048-3 / F049-1 / F049-5 |
| WO-ext-builtin-samples | yes — `app/extensions/builtin/{rules,skills,mcp}/*.json` | `test_ext_builtin_samples.py`, AC-F048-2 |
| WO-ext-migration (migration 4) | yes — `plugin_audit`, `SCHEMA_VERSION 4` | `test_ext_migration_v4.py`, AC-F051-3/5 |
| WO-ext-manifest / loader / permissions / audit | yes | `test_ext_{manifest,loader,permissions,audit}.py` |

Earlier in the lane a developer recorded `test_ext_mcp_registry.py` as red (2 passed, 6 failed,
`assert len(specs) == 0`). That red was observed on pre-commit worktree bytes, not on
`c97b99f72c3b`; on the committed candidate the same file passes in two independent runs
(`run_call_00_IhJlm4F2QttEEa768IXS4897`, `run_call_00_w9wejlgkee8O4wDRcsmo3113`). The defect
that produced it is not present in the validated revision.

## 5. Collateral: version pins after migration 4

`services/agent-orchestrator/tests/test/test_account_lease.py` pinned the schema ladder head at
literal `3`. With `SCHEMA_VERSION = 4` (`design/00-design-plan.md:6 schema-version-target: 4`)
those literals can no longer hold, so the file was red for a reason that has nothing to do with
its own acceptance criterion. Applied the QA-owned fix exactly as the dispatch note specified:

| Line (pre-edit) | Before | After |
|---|---|---|
| 373 | `assert migrate(v2) == 3, "…to 3"` | `assert migrate(v2) == migrations.SCHEMA_VERSION` |
| 382 | `assert len(begins) == 1, …` | `assert len(begins) == migrations.SCHEMA_VERSION - 2` |
| 394 | `assert migrate(v1) == 3` | `assert migrate(v1) == migrations.SCHEMA_VERSION` |
| 396 | `…startswith("BEGIN IMMEDIATE")]) == 2` | `== migrations.SCHEMA_VERSION - 1` |
| 404, 407 | `assert migrate(at3) == 3` (×2) | `assert migrate(at3) == migrations.SCHEMA_VERSION` |

Semantics preserved: still one explicit transaction per version bump, still idempotent on the
second `migrate`, still refusing a newer `user_version`. After the fix the file is green inside
the 16-passed run of §2.2 (receipts `run_call_01_5ihnMATVEZdDCDa4BsFC1307`,
`run_call_00_ud7Q9yL8ogSLUcRmMVC71302`).

The pre-fix red was **not re-executed** by this stage (the edit was applied before the first run
of that file); it is reported from the developer's hand-over plus the mechanical fact that
`migrate()` returns `SCHEMA_VERSION` while the assertions compared against `3`.

**F-035 site-model files** (`tests/test/test_explorer_site_model_store.py`,
`tests/explorer/test_site_model_store.py`): green in the same 16-passed run. No pin residue found
in them on this revision.

## 6. Known limitation — unverified, explicitly not proven

Two host-bound symlink cases skip on this Windows host (no reliable symlink privilege for the
fixture):

1. `tests/test/test_ext_loader.py::test_symlink_manifest_rejected`
2. `tests/test/test_ext_permissions.py::test_symlink_swap_after_check_denied_zero_bytes` (a covering test of AC-F051-1)

Neither is evidence of a defect and neither is evidence of correctness. They are **unverified**.
They must be executed on a POSIX host (or a Windows host with `SeCreateSymbolicLinkPrivilege`)
before the symlink hardening claim in AC-F051-1 is treated as proven end to end.

## 7. Gates, notes and assumptions

- `note:` Python `ruff` lint of the touched test was not run by this stage; the only file changed
  is `test_account_lease.py` (five assertion expressions). Project-shape lint/typecheck/build
  (`cargo clippy` / `cargo check` / `cargo build`) are Rust and unaffected — no `.rs` file changed.
- `note:` `scripts/check_layers.py` was not re-run here; the change set is a test file plus this
  report, which the invariant scan does not police.
- `assumption:` The committed candidate `c97b99f72c3b` is the artefact under validation, and the
  `verifier-isolation` copy of the repo (dirty only under `docs/intel/**` and
  `docs/modules/M-014-extension-platform/_state.md`) is not a separate build. The orchestrator can
  overturn this by naming a different revision.
- `risk:` AC-F051-1's symlink-swap case is unverified on this host (§6). Low residual risk: the
  look-alike-prefix and traversal cases that exercise the same check run and pass.

## 8. Verdict

All 20 acceptance criteria are green on executed evidence from the committed revision, with one
covering case host-skipped and recorded as unverified. No work order remains unimplemented, and
no failure is outstanding on the oracle or on the collateral files. **Pass.**
