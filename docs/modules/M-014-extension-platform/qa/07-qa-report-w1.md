---
module: M-014
stage: engineering-qa-engineer-wave-1
status: complete
verdict: pass
authored: 2026-12-09
inputs:
  - ba/00-lean-spec.md (rev3)
  - _features/F-048-rule-engine/feature-brief.md
  - _features/F-049-skill-registry/feature-brief.md
  - _features/F-050-mcp-registry/feature-brief.md
  - _features/F-051-permissions-audit/feature-brief.md
  - design/00-design-plan.md (rev2, C1-C10)
  - security/03-threat-model.md (T-01..T-15)
run_receipt: run_call_00_fXPDmeiGhDfI695FjLXh8957
---

# QA wave 1 — M-014 Extension Platform (lane L): the acceptance oracle, proven RED

## 1. Scope and result

I authored the executable acceptance oracle for the 20 criteria of F-048..F-051 and proved it
RED before any product code exists. Nothing under `app/` was created or edited; `migrations.py`,
the two F-035 version-pin files, `_state.md` and `_gates.json` are untouched (orchestrator owns
the gates). This wave's deliverable is the oracle plus this evidence — not a green build.

| Item | Value |
|---|---|
| Files created | 10 test files + `tests/test/fixtures/extensions/stub_mcp_server.py` |
| Test cases authored | 57 distinct test functions |
| Acceptance map | `qa/acceptance-map.json` — **68 entries** (42 AC + 26 security-checklist), covering **20 AC ids + 15 threat ids** over those 57 functions |
| Executed result (current revision, no `app/extensions`) | **55 failed, 1 passed, 1 skipped**, exit 1, 2.54 s |
| Red cause | `ModuleNotFoundError: No module named 'app.extensions'` (47 cases) and, for the five ladder cases, the absent v4 step / `plugin_audit` table |
| Reused, already-green invariant | `skill_registry::test_replay_does_not_charge_tokens` (M-013 replay, 1 passed) |
| Environment skip | `permissions::test_symlink_swap_after_check_denied_zero_bytes` (this Windows host cannot create symlinks without elevation) |

## 2. AC → test map

Each row names the criterion in the feature brief, the test in one of the ten planned files, and
what the oracle observes. A criterion with two independent oracles lists both.

| AC | Planned test file | Test(s) |
|---|---|---|
| AC-F048-1 override per level, higher wins | `test_ext_loader.py` | `test_override_three_levels_single_row` — one surviving `R-01` carrying the project payload, override rows naming builtin+project |
| AC-F048-2 3 builtin samples load cleanly | `test_ext_builtin_samples.py` | `test_clean_install_loads_three_builtin_samples` — `rejected == []`, kinds `{rule, skill, mcp}`, `manifest_sha256` per entry, mcp not started, `socket.socket` monkeypatched to raise |
| AC-F048-3 block finding stops the artifact | `test_ext_rule_engine.py`, `test_ext_hooks.py` | `test_block_finding_names_rule_path_and_line` (rule/path/line 3, severity `block`); `test_block_finding_stops_pipeline_writes_blocked_json_one_audit_row` (`RuleBlocked`, `blocked.json`, exactly one audit row) |
| AC-F048-4 invalid schema rejected, peers load | `test_ext_manifest.py`, `test_ext_loader.py` | `test_negative_token_budget_and_bad_requires_rejected`; `test_invalid_plugin_rejected_valid_ones_loaded_no_raise` (1 rejected, 1 loaded, no raise, status `ready`) |
| AC-F048-5 two loads byte-identical | `test_ext_loader.py` | `test_two_loads_byte_identical_no_duplicate_audit` — equal `digest`, audit row count unchanged |
| AC-F049-1 charge over skill budget → no LLM call, FAILED `budget_exceeded` | `test_ext_skill_registry.py`, `test_ext_hooks.py` | `test_budget_exceeded_blocks_before_llm_call` (`SkillUnavailable.reason == budget_exceeded`, `tokens_used == 0`, `llm.calls == []`); `test_before_step_requires_mcp_refuses_before_any_call` |
| AC-F049-2 failed `requires.mcp` → no LLM call, reason | `test_ext_skill_registry.py` | `test_requires_mcp_unavailable_refuses_before_llm_call`; `test_requires_mcp_is_checked_before_budget` (ordering, T-12) |
| AC-F049-3 skill override recorded + deterministic | `test_ext_loader.py` | `test_skill_override_shadowed_once` — one `S-9`, project content, one override row, identical digest on reload, still one row |
| AC-F049-4 wrong type / negative budget rejected | `test_ext_manifest.py` | `test_negative_token_budget_and_bad_requires_rejected` (`token_budget=-1`, non-list `requires.mcp`, missing `prompt`) |
| AC-F049-5 charge equal allowed, +1 blocked | `test_ext_hooks.py` | `test_budget_boundary_equal_allowed_one_over_blocked` — `tokens_used == charge == budget`, `remaining_budget == 0`, then `charge - 1` ⇒ `StepFailed('budget_exceeded')`, 0 tokens, 0 calls |
| AC-F050-1 two servers healthy, overlapping span | `test_ext_mcp_registry.py` | `test_two_servers_healthy_with_overlapping_span` — both `healthy` in one observation, distinct pids, 2 spawns |
| AC-F050-2 probe failure isolated | `test_ext_mcp_registry.py` | `test_probe_failure_marks_restarting_keeps_peer_healthy` — child killed ⇒ `unhealthy/restarting` within deadline, peer `healthy`, peer tools still listed |
| AC-F050-3 restart cap ⇒ failed, tools dropped | `test_ext_mcp_registry.py` | `test_restart_cap_fails_closed_and_drops_tools` — state `failed`, spawn ledger ≤ 4, `list_tools() == []` |
| AC-F050-4 stop leaves no live child | `test_ext_mcp_registry.py` | `test_stop_leaves_no_live_child` — no respawn after `stop()`, a fresh registry starts again |
| AC-F050-5 one spec/tool per id | `test_ext_mcp_registry.py`, `test_ext_loader.py` | `test_duplicate_server_id_single_spawn_and_namespaced_tools` (2 spawns, unique namespaced tools); `test_duplicate_server_id_resolved_once` |
| AC-F051-1 fs denied outside scope, hash unchanged, one row | `test_ext_permissions.py` | `test_write_outside_scope_denied_file_hash_unchanged`; `test_scope_lookalike_prefix_and_traversal_denied`; `test_symlink_swap_after_check_denied_zero_bytes` |
| AC-F051-2 network denied before the socket | `test_ext_permissions.py` | `test_network_denied_before_socket_open` (`opened == []`); `test_network_canonicalisation_denied`; `test_redirect_hop_recheck_denies_second_hop` |
| AC-F051-3 append-only audit, INSERT path works | `test_ext_migration_v4.py`, `test_ext_audit.py` | `test_audit_table_rejects_update_and_delete` (UPDATE/DELETE raise, row byte-identical); `test_row_shape_and_append_failure_aborts_action`; `test_insert_via_writer_succeeds_on_v4` |
| AC-F051-4 row shape, enum, masked detail, fail-closed | `test_ext_audit.py` | `test_row_shape_and_append_failure_aborts_action`; `test_append_once_dedupes_loaded_override_and_rejected_only`; `test_hundred_denies_write_hundred_rows`; `test_writer_thread_reentry_raises_not_deadlock`; `test_verify_triggers_detects_missing_append_only_trigger`; `test_ext_migration_v4.py::test_project_delete_keeps_audit_rows_and_no_drop_trigger` |
| AC-F051-5 one transaction, idempotent, downgrade refused | `test_ext_migration_v4.py` | `test_ladder_step_transactional_idempotent_newer_refused`; `test_v4_step_has_no_if_not_exists_and_rolls_back` |

The machine-readable form of this table is `qa/acceptance-map.json` (JSON array of
`{ac_id, file, test_name}`). It holds 68 entries over 57 distinct test functions: 42 AC entries
(eleven of the 57 functions serve two ids — e.g. `test_negative_token_budget_and_bad_requires_rejected`
covers AC-F048-4 and AC-F049-4, `test_row_shape_and_append_failure_aborts_action` covers
AC-F051-3 and AC-F051-4) and 26 security entries for T-01..T-15, whose extra rows exist because
T-01/T-04/T-09/T-13 carry several oracles each. Every `test_name` is an exact `def` in one of the
ten files; no entry points at a test that does not exist.

`migrations.SCHEMA_VERSION` is the only version literal in the oracle: the v4 tests build a
`SCHEMA_VERSION - 1` database through the product's own `_LADDER` steps, then assert
`migrate() == migrations.SCHEMA_VERSION`. No `4` appears in an assertion, so a later v5 keeps
these tests meaningful.

## 3. RED evidence (verbatim)

Working directory: `services/agent-orchestrator`. Runner: `pytest` (pytest 9.2.0, Python 3.12.3),
command `pytest <ten exact files>` through `test_runner` (receipt
`run_call_00_fXPDmeiGhDfI695FjLXh8957`).

```
platform win32 -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator
configfile: pyproject.toml
collected 57 items

tests\test\test_ext_audit.py FFFFF                                       [  8%]
tests\test\test_ext_builtin_samples.py FF                                [ 12%]
tests\test\test_ext_hooks.py FFFFFF                                      [ 22%]
tests\test\test_ext_loader.py FFFFFFFF                                   [ 36%]
tests\test\test_ext_manifest.py FFFFFFFF                                 [ 50%]
tests\test\test_ext_mcp_registry.py FFFFFFFF                             [ 64%]
tests\test\test_ext_migration_v4.py FFFFF                                [ 73%]
tests\test\test_ext_permissions.py FFsFFF                                [ 84%]
tests\test\test_ext_rule_engine.py FFFFF                                 [ 92%]
tests\test\test_ext_skill_registry.py FFF.                               [100%]
...
=========================== short test summary info ===========================
FAILED tests/test/test_ext_audit.py::test_row_shape_and_append_failure_aborts_action
FAILED tests/test/test_ext_audit.py::test_hundred_denies_write_hundred_rows
FAILED tests/test/test_ext_audit.py::test_append_once_dedupes_loaded_override_and_rejected_only
FAILED tests/test/test_ext_audit.py::test_writer_thread_reentry_raises_not_deadlock
FAILED tests/test/test_ext_audit.py::test_verify_triggers_detects_missing_append_only_trigger
FAILED tests/test/test_ext_builtin_samples.py::test_clean_install_loads_three_builtin_samples
FAILED tests/test/test_ext_builtin_samples.py::test_builtin_override_records_hash_and_one_row
FAILED tests/test/test_ext_hooks.py::test_budget_boundary_equal_allowed_one_over_blocked
FAILED tests/test/test_ext_hooks.py::test_block_finding_stops_pipeline_writes_blocked_json_one_audit_row
FAILED tests/test/test_ext_hooks.py::test_before_step_requires_mcp_refuses_before_any_call
FAILED tests/test/test_ext_hooks.py::test_audit_unavailable_disables_extensions_and_main_exits_2
FAILED tests/test/test_ext_hooks.py::test_invalid_manifest_keeps_main_exit_zero
FAILED tests/test/test_ext_hooks.py::test_empty_report_hooks_are_noops
FAILED tests/test/test_ext_loader.py::test_override_three_levels_single_row
FAILED tests/test/test_ext_loader.py::test_two_loads_byte_identical_no_duplicate_audit
FAILED tests/test/test_ext_loader.py::test_invalid_plugin_rejected_valid_ones_loaded_no_raise
FAILED tests/test/test_ext_loader.py::test_symlink_manifest_rejected
FAILED tests/test/test_ext_loader.py::test_yaml_and_overlay_files_rejected
FAILED tests/test/test_ext_loader.py::test_capacity_cap_reports_over_capacity
FAILED tests/test/test_ext_loader.py::test_skill_override_shadowed_once
FAILED tests/test/test_ext_loader.py::test_duplicate_server_id_resolved_once
FAILED tests/test/test_ext_manifest.py::test_valid_rule_skill_and_mcp_round_trip
FAILED tests/test/test_ext_manifest.py::test_negative_token_budget_and_bad_requires_rejected
FAILED tests/test/test_ext_manifest.py::test_extra_field_forbidden
FAILED tests/test/test_ext_manifest.py::test_unknown_kind_rejected
FAILED tests/test/test_ext_manifest.py::test_file_too_large_checked_before_json_parse
FAILED tests/test/test_ext_manifest.py::test_malformed_recursion_and_encoding_never_escape
FAILED tests/test/test_ext_manifest.py::test_env_literal_restart_range_and_unsafe_pattern
FAILED tests/test/test_ext_manifest.py::test_absolute_and_traversing_scope_rejected
FAILED tests/test/test_ext_mcp_registry.py::test_no_spawn_without_optin
FAILED tests/test/test_ext_mcp_registry.py::test_repo_supplied_enablement_does_not_spawn
FAILED tests/test/test_ext_mcp_registry.py::test_two_servers_healthy_with_overlapping_span
FAILED tests/test/test_ext_mcp_registry.py::test_probe_failure_marks_restarting_keeps_peer_healthy
FAILED tests/test/test_ext_mcp_registry.py::test_restart_cap_fails_closed_and_drops_tools
FAILED tests/test/test_ext_mcp_registry.py::test_stop_leaves_no_live_child
FAILED tests/test/test_ext_mcp_registry.py::test_child_env_carries_no_parent_credential
FAILED tests/test/test_ext_mcp_registry.py::test_duplicate_server_id_single_spawn_and_namespaced_tools
FAILED tests/test/test_ext_migration_v4.py::test_ladder_step_transactional_idempotent_newer_refused
FAILED tests/test/test_ext_migration_v4.py::test_audit_table_rejects_update_and_delete
FAILED tests/test/test_ext_migration_v4.py::test_v4_step_has_no_if_not_exists_and_rolls_back
FAILED tests/test/test_ext_migration_v4.py::test_insert_via_writer_succeeds_on_v4
FAILED tests/test/test_ext_migration_v4.py::test_project_delete_keeps_audit_rows_and_no_drop_trigger
FAILED tests/test/test_ext_permissions.py::test_write_outside_scope_denied_file_hash_unchanged
FAILED tests/test/test_ext_permissions.py::test_scope_lookalike_prefix_and_traversal_denied
FAILED tests/test/test_ext_permissions.py::test_network_denied_before_socket_open
FAILED tests/test/test_ext_permissions.py::test_network_canonicalisation_denied
FAILED tests/test/test_ext_permissions.py::test_redirect_hop_recheck_denies_second_hop
FAILED tests/test/test_ext_rule_engine.py::test_block_finding_names_rule_path_and_line
FAILED tests/test/test_ext_rule_engine.py::test_warn_severity_does_not_block
FAILED tests/test/test_ext_rule_engine.py::test_unsafe_pattern_refused_at_load
FAILED tests/test/test_ext_rule_engine.py::test_megabyte_line_bounded
FAILED tests/test/test_ext_rule_engine.py::test_path_glob_limits_scope
FAILED tests/test/test_ext_skill_registry.py::test_budget_exceeded_blocks_before_llm_call
FAILED tests/test/test_ext_skill_registry.py::test_requires_mcp_unavailable_refuses_before_llm_call
FAILED tests/test/test_ext_skill_registry.py::test_requires_mcp_is_checked_before_budget
=================== 55 failed, 1 passed, 1 skipped in 2.54s ===================
```

Representative cause — every seam-based file fails on the absent package, never on the test's own
logic:

```
tests\test\test_ext_audit.py:30: Failed
E           Failed: missing implementation seam app.extensions.audit: No module named 'app.extensions'

tests\test\test_ext_mcp_registry.py:32: Failed
E           Failed: missing implementation seam app.extensions.loader: No module named 'app.extensions'

tests\test\test_ext_manifest.py:40: Failed
E           Failed: missing implementation seam app.extensions.manifest: No module named 'app.extensions'
```

The five ladder cases fail for the v4 reason, not a seam (correct — no `app.extensions` is needed
to observe the ladder):

```
tests\test\test_ext_migration_v4.py:76: AssertionError
E           AssertionError: assert 'plugin_audit' in {'account_leases', 'accounts', 'api_ops', ...}
E            +  where {...} = _tables(<sqlite3.Connection object at 0x...>)

tests\test\test_ext_migration_v4.py:97: sqlite3.OperationalError: no such table: plugin_audit
tests\test\test_ext_migration_v4.py:132: Failed: DID NOT RAISE Exception
```

Two remaining reds outside the seam are frozen-contract gaps the dev wave must close, and the
oracle names them rather than hiding them:

```
tests\test\test_ext_hooks.py:82: AssertionError
E       AssertionError: C9: AgentRuntime must expose remaining_budget for the pre-call hook
E       assert None == 0

tests\test\test_ext_hooks.py:192: Failed
E           Failed: app.main must wire load_extensions (C9)
```

Per-file command, identical form (run from `services/agent-orchestrator`):

```
python -m pytest tests/test/test_ext_manifest.py
python -m pytest tests/test/test_ext_loader.py
python -m pytest tests/test/test_ext_permissions.py
python -m pytest tests/test/test_ext_audit.py
python -m pytest tests/test/test_ext_migration_v4.py
python -m pytest tests/test/test_ext_rule_engine.py
python -m pytest tests/test/test_ext_skill_registry.py
python -m pytest tests/test/test_ext_mcp_registry.py
python -m pytest tests/test/test_ext_hooks.py
python -m pytest tests/test/test_ext_builtin_samples.py
```

The single-file form is the bounded command surface for this package. The grouped run above was
executed through `test_runner` (`pytest` + the ten exact file paths) because the seat's shell
firewall refuses a multi-file `python -m pytest … ` line as unscoped.

## 4. Expected-GREEN conditions (what "done" looks like for the dev wave)

Ordered by cost of getting them wrong:

1. **Migration 4** — `SCHEMA_VERSION` bumped by one, a step registered in `_LADDER` at that
   version, `plugin_audit` created **without** `IF NOT EXISTS`, two append-only triggers
   (`BEFORE UPDATE`, `BEFORE DELETE`, `RAISE(ABORT, …)`). `test_ext_migration_v4.py` goes green
   (5 cases).
2. **`app/extensions/manifest.py`** — Pydantic envelope with `extra="forbid"`, the 64 KiB ceiling
   before `json.loads`, `reason_code` from the closed C1 set, `ManifestInvalid` for every refusal,
   `pattern_unsafe` for `(a+)+$` / back-reference, env values restricted to secret refs.
3. **`app/extensions/permissions.py`** — component-wise scope match on the resolved path,
   `O_NOFOLLOW` open, `check_net` before any socket syscall, host canonicalisation. **Contract
   note:** AC-F051-1 needs one deny audit row, which C3's two-argument constructor cannot emit;
   the oracle calls `PermissionGuard(scope_root, spec, audit=writer)` and fails with an explicit
   message when that sink is missing. Owner: solution-designer (C3) / backend developer.
4. **`app/extensions/audit.py`** — `PluginAuditWriter(write_tx)` with `append` / `append_once` /
   `verify_triggers`, reentry detection on thread name `storage-single-writer`, exception type
   `AuditWriterReentered`.
5. **`app/extensions/loader.py`** — three levels, rank order, `digest` stable across loads,
   `LoadReport(loaded, rejected, overrides, digest)`, `statuses` including
   `extensions_disabled_audit_failed`, builtin level always included.
6. **`app/extensions/rule_engine.py`, `skill_registry.py`, `mcp_registry.py`, `hooks.py`** —
   `RuleEngine.apply`, `SkillRegistry.prepare(…, charge=, remaining_budget=)` with
   mcp-before-budget ordering, `McpRegistry.start/list_servers/list_tools/stop` with child-env
   allowlist + declared refs, `hooks.load/after_generate/before_step`.
7. **`app/agents/runtime.py`** — `AgentRuntime.remaining_budget` property; the `>` boundary at
   line 145 must not change (charge == remaining is allowed).
8. **`app/main.py`** — `load_extensions` imported at module level; `main()` returns 2 when the
   report status is `extensions_disabled_audit_failed`, 0 otherwise.

## 5. Security checklist coverage (03-threat-model.md)

| Threat | Oracle | Test |
|---|---|---|
| T-01 hostile manifest (size, recursion, encoding, yaml, overlay, symlink, env literal, absolute scope) | `test_ext_manifest.py`, `test_ext_loader.py` | `test_file_too_large_checked_before_json_parse`, `test_malformed_recursion_and_encoding_never_escape`, `test_env_literal_restart_range_and_unsafe_pattern`, `test_absolute_and_traversing_scope_rejected`, `test_yaml_and_overlay_files_rejected`, `test_symlink_manifest_rejected` |
| T-02 scope look-alike / traversal | `test_ext_permissions.py` | `test_scope_lookalike_prefix_and_traversal_denied` |
| T-03 TOCTOU symlink swap | `test_ext_permissions.py` | `test_symlink_swap_after_check_denied_zero_bytes` (skips where the host forbids symlinks) |
| T-04 host canonicalisation, redirect hop | `test_ext_permissions.py` | `test_network_canonicalisation_denied`, `test_redirect_hop_recheck_denies_second_hop` |
| T-05 no network / no spawn at load | `test_ext_builtin_samples.py`, `test_ext_mcp_registry.py` | `test_clean_install_loads_three_builtin_samples` (socket monkeypatched to raise), `test_no_spawn_without_optin` |
| T-06 repo-supplied enablement is not consent | `test_ext_mcp_registry.py` | `test_repo_supplied_enablement_does_not_spawn` (**T-14 oracle**, named in the threat model) |
| T-07 child env carries no parent credential | `test_ext_mcp_registry.py` | `test_child_env_carries_no_parent_credential` (`QA_ORCH_TOKEN` / provider key absent, `PATH` present) |
| T-08 manifest cannot raise the restart cap | `test_ext_mcp_registry.py` | `test_restart_cap_fails_closed_and_drops_tools` (declares 100000, spawn ledger ≤ 4) |
| T-09 ReDoS / hostile rule input | `test_ext_rule_engine.py`, `test_ext_manifest.py` | `test_unsafe_pattern_refused_at_load`, `test_megabyte_line_bounded` (1 MiB line < 2 s), `test_capacity_cap_reports_over_capacity` |
| T-10 audit flood / writer-thread reentry | `test_ext_audit.py` | `test_hundred_denies_write_hundred_rows`, `test_writer_thread_reentry_raises_not_deadlock` (thread joined at 10 s — a deadlock fails the test) |
| T-11 audit tamper / trigger drop / project delete | `test_ext_migration_v4.py`, `test_ext_audit.py` | `test_audit_table_rejects_update_and_delete`, `test_project_delete_keeps_audit_rows_and_no_drop_trigger` (also scans `app/**/*.py` for `DROP TRIGGER`), `test_verify_triggers_detects_missing_append_only_trigger` |
| T-12 requires.mcp → budget → LLM order | `test_ext_skill_registry.py` | `test_requires_mcp_is_checked_before_budget` |
| T-13 block ⇒ `blocked.json`, invalid manifest keeps exit 0 | `test_ext_hooks.py` | `test_block_finding_stops_pipeline_writes_blocked_json_one_audit_row`, `test_invalid_manifest_keeps_main_exit_zero`, `test_empty_report_hooks_are_noops` |
| T-14 repo-supplied enablement does not spawn | `test_ext_mcp_registry.py` | `test_repo_supplied_enablement_does_not_spawn` |
| T-15 builtin override records the hash | `test_ext_builtin_samples.py` | `test_builtin_override_records_hash_and_one_row` |

## 6. Assumptions and gaps (for the next seats)

- **assumption (loader layout).** `<root>/<builtin|workspace|project>/<rules|skills|mcp>/*.json`,
  with the builtin level shipped inside the package and always loaded. C2 names the levels and the
  report but not the directory names; this is the reading of D1/D3 the oracle pins. Overturn by
  solution-designer if C2 was meant differently.
- **assumption (guard argument order).** `PermissionGuard(scope_root, spec)`,
  `check_fs(mode, rel)`, `check_net(host, port)`, `ScopeSpec(fs_read=…, fs_write=…, hosts=…)` from
  C3. Overturn by solution-designer.
- **assumption (mcp manifest fields).** `transport`, `command`, `env`, `health`, `restart` per C1;
  only C1's fields are asserted, never an extra one.
- **assumption (T-09 flood size).** The capacity case writes 250 manifests rather than 10 000: the
  cap (200 manifests / 1000 entries) is crossed earlier, so 10 000 would only add wall-clock, not
  coverage. Bound: the load must complete in < 3 s.
- **gap (C3 vs AC-F051-1).** C3's `PermissionGuard(scope_root, spec)` has no audit sink, yet
  AC-F051-1 requires exactly one deny row. The oracle requests `audit=` and fails loudly if the
  constructor refuses it — a design decision for solution-designer, not a test to weaken.
- **gap (bilingual/encoding note).** `test_ext_hooks.py` docstring line 1 lost one byte to the
  cp1252 pytest console; the file itself is UTF-8 and passes collection. Cosmetic only.
- **not covered by design, so not asserted:** `health.tool` override beyond `initialize`, the
  `blocked.json` schema beyond "names the rule and the path", and the extension digest algorithm.
- **frozen files respected:** no product code, no `migrations.py`, no F-035 version-pin test, no
  `_state.md`, no `_gates.json` was written by this stage.

## 7. Recommendation to the orchestrator

The oracle is complete for all 20 ACs and red is demonstrated on the current revision. Dispatch
the dev wave (WO-ext-manifest … WO-ext-hooks) and declare the Python test gates for the ten exact
files; the second run belongs to this seat and should be the same ten-file command, expected green
except the one environment-dependent symlink skip.
