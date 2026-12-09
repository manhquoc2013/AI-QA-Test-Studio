---
module: M-014
stage: engineering-qa-engineer-wave-2
status: complete
verdict: pass
revision: a61571efef7e4931daa8a3cf642356dbd70d224b
date: 2026-12-09
owner: qa-engineer
---

# QA wave 2 — Extension Platform (M-014)

Full acceptance oracle executed against validation candidate
`a61571efef7e4931daa8a3cf642356dbd70d224b` ("chore(candidate): M-014 validation candidate",
the MCP restart/failed-audit fix), plus the two newly authored AC-F050-3 audit cases owed by
the dispatch note.

## 1. Revision, scope and byte state

| Item | Value |
|---|---|
| Candidate under validation | `a61571efef7e4931daa8a3cf642356dbd70d224b` |
| Working tree, `services/agent-orchestrator` at start | clean (`git status --porcelain` empty for that path) |
| Working directory for every run | `D:/Works/Tools/AI-QA-Test-Studio/services/agent-orchestrator` |
| Runner | `pytest` 9.2.0, Python 3.12.3 (win32), configfile `pyproject.toml` |
| Product code edited by this stage | **none** |
| Oracle files edited by this stage | `tests/test/test_ext_mcp_registry.py` (two AC-F050-3 cases added) and `qa/acceptance-map.json` (their two declarations) |
| `_state.md` / `_gates.json` | not touched |

The product bytes exercised are exactly the committed candidate's; the only worktree changes made
by this stage are the two acceptance cases, which are uncommitted test-scope edits on top of that
candidate. The producing stage that records Pass owns their commit.

**Brief premise corrected by evidence.** The work statement says the rules engine, skill registry,
MCP registry, hooks and builtin samples are "NOT implemented yet". That is not true of this
candidate: `git ls-tree -r HEAD -- services/agent-orchestrator/app/extensions` lists
`rules/{engine,pattern}.py`, `skills/registry.py`, `mcp/{registry,client,process}.py`, `hooks.py`,
`builtin/{rules,skills,mcp}/*.json`, and the `rule_engine.py` / `skill_registry.py` /
`mcp_registry.py` compatibility shims. The oracle therefore ran against the complete
implementation, and the "missing work order" grouping in §4 is empty because no work order is
missing.

## 2. Executed commands and verbatim output

### 2.1 The full battery (ten extension files + `test_account_lease.py` + the two F-035 files)

Command (one invocation, exactly the files named in the dispatch note):

```
pytest -q tests/test/test_ext_manifest.py tests/test/test_ext_loader.py \
  tests/test/test_ext_permissions.py tests/test/test_ext_audit.py \
  tests/test/test_ext_migration_v4.py tests/test/test_ext_rule_engine.py \
  tests/test/test_ext_skill_registry.py tests/test/test_ext_mcp_registry.py \
  tests/test/test_ext_hooks.py tests/test/test_ext_builtin_samples.py \
  tests/test/test_account_lease.py tests/test/test_explorer_site_model_store.py \
  tests/explorer/test_site_model_store.py
```

**Run 2 (final oracle bytes), receipt `run_call_00_pPXO5LN4CvzS3sy3itw29000`, exit code 0:**

```
...........s......s..................................................... [ 96%]
...                                                                      [100%]
=============================== warnings summary ===============================
tests/test/test_ext_loader.py::test_override_three_levels_single_row
tests/test/test_ext_loader.py::test_two_loads_byte_identical_no_duplicate_audit
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\tests\test\test_ext_loader.py:104: ExtensionsWarning: plugin 'R-01' shadows the builtin manifest
    return loader.load_extensions(root, **kwargs)

tests/test/test_ext_builtin_samples.py::test_builtin_override_records_hash_and_one_row
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\app\extensions\hooks.py:135: ExtensionsWarning: plugin 'R-API-STATUS' shadows the builtin manifest
    outcome = load_extensions(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
73 passed, 2 skipped, 3 warnings in 12.96s
```

73 passed + 2 skipped = 75 collected; nothing silently deselected. Both skips are the host-bound
symlink cases of §6.

### 2.2 Run 1 — the same battery before the oracle assertion was corrected

Receipt `run_call_00_5FD6SVKN58PJs1GxFIn03466`, exit code 1: **72 passed, 1 failed** — the single
failure was my own new case, and the cause was an oracle-authoring error, not product behaviour:

```
>           assert failed[0]["decision"] == "restart_cap"
E           AssertionError: assert 'failed' == 'restart_cap'
E             - restart_cap
E             + failed

tests\test\test_ext_mcp_registry.py:377: AssertionError
1 failed, 72 passed, 2 skipped, 3 warnings in 13.15s
```

In run 1 every other assertion of that case already held (three `restart` rows, level `None`,
targets `attempt=1..3`, `audit_errors == []`, state `failed`, `list_tools() == []`,
spawns == 4), and the second new case passed. `registry.py:372` writes
`_audit_row("failed", spec.id, "restart_cap", "failed", spec.level)` — the *reason* is the `target`
column and `decision` carries the closed-enum event value `failed`; a spawn failure is
distinguished the same way (`target="spawn_failed"`, `registry.py:259`). The case was corrected to
that contract (and now asserts both columns plus the `loaded.reason == "restart_cap"` fact), and the
whole battery went green on the identical product bytes in run 2. This is a test defect I fixed,
not a product defect and not a flake: product bytes did not change between the runs.

### 2.3 The owed AC-F050-3 cases (added to `tests/test/test_ext_mcp_registry.py`)

| Case | What it proves |
|---|---|
| `test_restart_cap_writes_one_row_per_attempt_and_one_failed_row` | With a **real** `PluginAuditWriter` over a real migrated database: exactly three `restart` rows (`level` NULL, `plugin_id=s1`, targets `attempt=1..3`), exactly one `failed` row (`target="restart_cap"`, `decision="failed"`, `level` NULL), `audit_errors == []`, state `failed`, no tools, spawns == 4 (no hidden retry). The pre-existing cap case builds `McpRegistry(audit=None)` and so could not observe a swallowed audit write. |
| `test_restart_refused_when_the_audit_write_fails` | A writer that raises `AuditWriteFailed` on `restart` (accepting every other event): the restart is refused — state `failed`, `loaded == {"started": False, "reason": "audit_failed"}`, `list_tools() == []`, the error surfaces in `audit_errors`, and the spawn ledger stays at **1** after a 0.5 s settle (no respawn behind the refusal). |

Both cases are declared in `qa/acceptance-map.json` under `AC-F050-3`.

## 3. Per-AC result (all 20 acceptance criteria)

Mapping is `qa/acceptance-map.json`. Every mapped test executed in §2.1 and passed, except the one
host-skipped covering case noted against AC-F051-1.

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
| AC-F050-3 | `test_ext_mcp_registry.py::test_restart_cap_fails_closed_and_drops_tools`; `::test_restart_cap_writes_one_row_per_attempt_and_one_failed_row`; `::test_restart_refused_when_the_audit_write_fails` | **GREEN** |
| AC-F050-4 | `test_ext_mcp_registry.py::test_stop_leaves_no_live_child` | **GREEN** |
| AC-F050-5 | `test_ext_mcp_registry.py::test_duplicate_server_id_single_spawn_and_namespaced_tools`; `test_ext_loader.py::test_duplicate_server_id_resolved_once` | **GREEN** |
| AC-F051-1 | `test_ext_permissions.py::test_write_outside_scope_denied_file_hash_unchanged`; `::test_scope_lookalike_prefix_and_traversal_denied`; `::test_symlink_swap_after_check_denied_zero_bytes` (**SKIPPED**) | **GREEN** on 2 of 3 executed; 1 covering test **unverified** (§6) |
| AC-F051-2 | `test_ext_permissions.py::test_network_denied_before_socket_open`; `::test_network_canonicalisation_denied`; `::test_redirect_hop_recheck_denies_second_hop` | **GREEN** |
| AC-F051-3 | `test_ext_migration_v4.py::test_audit_table_rejects_update_and_delete`; `::test_insert_via_writer_succeeds_on_v4`; `test_ext_audit.py::test_row_shape_and_append_failure_aborts_action` | **GREEN** |
| AC-F051-4 | `test_ext_audit.py::test_row_shape_and_append_failure_aborts_action`; `::test_append_once_dedupes_loaded_override_and_rejected_only`; `::test_hundred_denies_write_hundred_rows`; `::test_writer_thread_reentry_raises_not_deadlock`; `::test_verify_triggers_detects_missing_append_only_trigger`; `test_ext_migration_v4.py::test_project_delete_keeps_audit_rows_and_no_drop_trigger` | **GREEN** |
| AC-F051-5 | `test_ext_migration_v4.py::test_ladder_step_transactional_idempotent_newer_refused`; `::test_v4_step_has_no_if_not_exists_and_rolls_back` | **GREEN** |

Score: **20 / 20 green**, AC-F051-1 with one covering case host-skipped and therefore unverified.

## 4. Remaining failures, grouped by missing work order

**None — 0 failures across 75 collected items** (73 passed, 2 skipped, exit 0).

| Work order | Present on this candidate? | Covering evidence |
|---|---|---|
| WO-ext-rules (rules engine) | yes — `app/extensions/rules/{engine,pattern}.py` | `test_ext_rule_engine.py`, AC-F048-3, T-09 |
| WO-ext-skills (skill registry) | yes — `app/extensions/skills/registry.py` | `test_ext_skill_registry.py`, AC-F049-1..5 |
| WO-ext-mcp (lifecycle + restart/failed audit) | yes — `app/extensions/mcp/{registry,client,process}.py` | `test_ext_mcp_registry.py` 10 cases, AC-F050-1..5 |
| WO-ext-hooks | yes — `app/extensions/hooks.py` | `test_ext_hooks.py`, AC-F048-3 / F049-1 / F049-5, T-13 |
| WO-ext-builtin-samples | yes — `app/extensions/builtin/{rules,skills,mcp}/*.json` | `test_ext_builtin_samples.py`, AC-F048-2, T-05/T-15 |
| WO-ext-migration (migration 4) | yes — `plugin_audit`, `SCHEMA_VERSION = 4` | `test_ext_migration_v4.py`, AC-F051-3/5 |
| WO-ext-manifest / loader / permissions / audit | yes | `test_ext_{manifest,loader,permissions,audit}.py` |

## 5. Collateral files (not this module's criteria)

- `tests/test/test_account_lease.py`: **green** (16 of the 73 passes are this file's; it ran inside
  the single battery). The version pins the dispatching developer reported as literal `3` are
  **already generalised on the candidate**: `migrations.SCHEMA_VERSION`, `SCHEMA_VERSION - 2`
  (v2→current transaction count) and `SCHEMA_VERSION - 1` (v1→current), lines 373/384/398/401/408/411.
  One explicit transaction per bump, second-`migrate` idempotency and newer-version refusal are all
  still asserted — nothing was weakened. **No collateral failure remains and no edit was needed here.**
- `tests/test/test_explorer_site_model_store.py` and `tests/explorer/test_site_model_store.py`
  (F-035): **green** in the same run; no schema-version pin residue found on this revision.

## 6. Known limitation — unverified, explicitly not proven

Two host-bound symlink cases skip on this Windows host (no reliable symlink privilege):

1. `tests/test/test_ext_loader.py::test_symlink_manifest_rejected`
2. `tests/test/test_ext_permissions.py::test_symlink_swap_after_check_denied_zero_bytes` (a covering
   test of AC-F051-1)

They are evidence of neither a defect nor correctness. The symlink-swap hardening claim of
AC-F051-1 is proven on its other two covering tests only; case 2 must run on a POSIX host (or a
Windows host with `SeCreateSymbolicLinkPrivilege`) before it is treated as proven end to end.

## 7. Notes and assumptions

- `note:` `services/agent-orchestrator/app/extensions/mcp/registry.py` writes the restart-cap
  `failed` row as `target="restart_cap"`, `decision="failed"` (line 372), while the dispatch note
  phrased it as "`decision=restart_cap`". The AC text requires one audit row per restart/failed
  event, not a particular column; the two failed variants are discriminated by `target`
  (`spawn_failed` vs `restart_cap`). The case asserts the product's documented contract, and the
  dispatcher's phrasing is a wording difference, not a defect — flagged so the next reader is not
  surprised.
- `note:` Python `ruff` lint of the touched test file was not run (ruff is not installed in this
  sandbox); the change is two test functions and two JSON entries. Project-shape gates
  (`cargo build` / `cargo check` / `cargo clippy`) are Rust and no `.rs` file changed.
- `note:` `scripts/check_layers.py` was not re-run; the change set is Python test code under
  `tests/` plus a QA JSON record, outside the layer invariants it polices.
- `note:` both runs used the identical product bytes; run 1's red was corrected in the oracle, so
  there is no flake and no product regression.
- `assumption:` the candidate `a61571efe` is the artefact under validation, per the dispatch note's
  validation revision; a later code edit makes these receipts stale and needs a fresh run.

## 8. Verdict

All 20 acceptance criteria are green on executed evidence from the current candidate, with the
previously owed AC-F050-3 audit coverage now executed (both restart-row completeness and
fail-closed refusal), one covering case host-skipped and recorded as unverified, and zero
outstanding failures in the collateral files. **Pass.**
