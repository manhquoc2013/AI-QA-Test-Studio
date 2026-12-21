---
module: M-031
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-21
features: F-102 Gate Parity & PR CI; F-103 Evidence Storage Retention; F-104 Residual Readiness Hardening
source: ba/00-lean-spec.md; _features/F-102..F-104 feature-briefs (AC-1..AC-16, BR-1..BR-9, NFR-1..NFR-2, OD-1..OD-6); design/00-design-plan.md (landed mid-stage, OD-1..OD-6 aligned)
---

## Summary

Wave-1 acceptance oracle for M-031: 16 acceptance rows in `qa/acceptance-map.json`
(one primary per AC-1..AC-16, layer `acceptance`, status `red-expected`), six new
Python oracle files under `services/agent-orchestrator/tests/test/` and one Rust
integration test under `crates/qa-workspace-mcp/tests/`. Nothing existing was
edited: no source, no existing test, no `docs/intel/**`, no `docs/JOURNAL.md`,
no `_state.md`, no other module. Tests are deterministic, offline (fake urlopen +
blocked socket; temp SQLite/evidence trees), stdlib + pytest only, no sleeps,
each file well under 60 s.

Baseline: 17 Python tests collect with zero collection errors — 4 pass (the
three verify-only ACs whose behaviour already ships: AC-10, AC-13, AC-14) and
13 fail only because the feature is unimplemented (missing script gates/CI
triggers, missing `STORAGE_SETTING_KEYS` + `maintenance prune`, missing residual
register). Rust: 2 tests — the unchanged-target success test passes; the race
oracle is red because the debug-only `QA_WORKSPACE_TEST_RACE_WRITE` seam is not
implemented yet.

## Baseline receipts

| What | Command (cwd) | Outcome |
|---|---|---|
| Python oracle bundle | `pytest -q tests/test/test_gate_parity.py tests/test/test_retention_prune.py tests/test/test_storage_indexes.py tests/test/test_healthz_provider_state.py tests/test/test_provision_hash.py tests/test/test_residual_register.py` (`services/agent-orchestrator`) | receipt `run_call_01_5xksSm4YAskDGWzovG3i5766`: 4 passed, 13 failed, 17 total, 1.89 s, exit 1 |
| Retention file after OD-2 alignment (`--dry-run --vacuum` ⇒ exit 2) | `pytest -q tests/test/test_retention_prune.py` (`services/agent-orchestrator`) | receipt `run_call_00_yf0xjjNrNurMZKB7FbZa5540`: 6 failed, 6 total, 1.07 s, exit 1 |
| Rust oracle | `cargo test -p qa-workspace-mcp --test write_atomic_toctou` (root) | 2 total: 1 passed, 1 failed, 0.05 s after build, exit 101 |
| Ruff on the six new Python files | `python -m ruff check tests/test/test_gate_parity.py ... test_residual_register.py` (`services/agent-orchestrator`) | All checks passed, exit 0 |

Why each red is the right red:

- AC-1 red: `scripts/test-all.ps1` has 6 non-build `Invoke-Gate` rows and misses
  `cargo fmt --all -- --check` / `cargo clippy --workspace --all-targets -- -D warnings`.
- AC-2 red: `ci.yml` has no `on.pull_request` and no `on.push.branches`.
- AC-3 red: `concurrency.group` is `ci-${{ github.ref }}` (no `github.event_name`)
  and `cancel-in-progress` is `false`.
- AC-4 red: no `paths` filter on `push` or `pull_request`.
- AC-5..AC-9 red: no module exposes `STORAGE_SETTING_KEYS`; `maintenance prune` absent.
- AC-11 red: `apply_patch` ignores the race seam and returns `is_error=false`
  (`applied=true`) where the re-check must return `CHECKSUM_MISMATCH`.
- AC-12/AC-15/AC-16 red: `docs/modules/M-031-system-hardening/issues/RESIDUAL-hardening-status.md`
  does not exist yet (the pinned frozen-file blob checks already pass).
- AC-10 green at baseline: v8 index `idx_runs_case_created` already in main;
  oracle locks it on fresh and v7→v8 DBs plus `EXPLAIN QUERY PLAN` and the
  `migrations.py` 0-diff blob hash.
- AC-13 green at baseline: `UV_SHA256`/`NODE_SHA256` pins and digest-before-extract
  already in main; oracle adds 64-hex pin format, empty/malformed pin refusal,
  0 `_unzip` calls, no `.part`/stamp, and zero-network fake transport.
- AC-14 green at baseline: M-016 readiness already treats deleted/disabled
  providers as missing; oracle locks HTTP 200 + `status: degraded`, degraded →
  unconfigured → ok sequence, `missing_roles` role-only, no secret/base_url/id leak.

## Test inventory

| File | Tests | Covers |
|---|---|---|
| `services/agent-orchestrator/tests/test/test_gate_parity.py` | `test_f102_ac1_test_all_script_runs_all_eight_gates_in_eight_rows`, `test_f102_ac2_ci_triggers_pr_and_branches_and_jobs_run_full_gates`, `test_f102_ac3_concurrency_cancels_only_pull_requests_and_keeps_tag_job`, `test_f102_ac4_path_filters_cover_code_and_ignore_docs_only_changes` | AC-1..AC-4 (static stdlib reading of `scripts/test-all.ps1`, `.github/workflows/ci.yml`, `apps/desktop-ui/package.json`) |
| `services/agent-orchestrator/tests/test/test_retention_prune.py` | `test_f103_ac5_dry_run_reports_old_runs_and_apply_deletes_only_them_idempotent`, `test_f103_ac6_protects_running_campaign_latest_pass_and_skips_orphan_dirs`, `test_f103_ac7_zero_or_missing_settings_noop_and_invalid_values_are_422`, `test_f103_ac7_max_bundles_keeps_newest_per_project_and_protection_wins_cap` (sibling), `test_f103_ac8_cli_json_contract_exit_codes_and_human_table`, `test_f103_ac9_vacuum_analyze_only_with_apply_flag_and_dry_run_writes_nothing` | AC-5..AC-9 |
| `services/agent-orchestrator/tests/test/test_storage_indexes.py` | `test_f103_ac10_idx_runs_case_created_exists_and_serves_case_time_query` | AC-10 (verify-only) |
| `services/agent-orchestrator/tests/test/test_residual_register.py` | `test_f104_ac12_std_only_constraint_and_r1_accepted_narrowed_tested`, `test_f104_ac15_m019_r_i_and_r_j_recorded_with_measured_status_and_m019_m014_untouched`, `test_f104_ac16_h10_out_of_scope_pending_and_no_handshake_change` | AC-12, AC-15, AC-16 |
| `services/agent-orchestrator/tests/test/test_provision_hash.py` | `test_f104_ac13_pins_are_hex_and_download_refuses_bad_digest_without_extract`, `test_f104_ac13_stamp_shortcut_only_valid_when_pin_matches` (sibling) | AC-13 (verify-only) |
| `services/agent-orchestrator/tests/test/test_healthz_provider_state.py` | `test_f104_ac14_healthz_degraded_when_provider_deleted_or_disabled_then_ok` | AC-14 (verify-only) |
| `crates/qa-workspace-mcp/tests/write_atomic_toctou.rs` | `r1_apply_patch_recheck_returns_checksum_mismatch_when_target_changes_before_rename` (primary), `r1_apply_patch_replaces_atomically_when_target_is_unchanged` (sibling) | AC-11 |

## AC → test map

| AC | Feature | File | Test |
|---|---|---|---|
| AC-1 | F-102 | `test_gate_parity.py` | `test_f102_ac1_test_all_script_runs_all_eight_gates_in_eight_rows` |
| AC-2 | F-102 | `test_gate_parity.py` | `test_f102_ac2_ci_triggers_pr_and_branches_and_jobs_run_full_gates` |
| AC-3 | F-102 | `test_gate_parity.py` | `test_f102_ac3_concurrency_cancels_only_pull_requests_and_keeps_tag_job` |
| AC-4 | F-102 | `test_gate_parity.py` | `test_f102_ac4_path_filters_cover_code_and_ignore_docs_only_changes` |
| AC-5 | F-103 | `test_retention_prune.py` | `test_f103_ac5_dry_run_reports_old_runs_and_apply_deletes_only_them_idempotent` |
| AC-6 | F-103 | `test_retention_prune.py` | `test_f103_ac6_protects_running_campaign_latest_pass_and_skips_orphan_dirs` |
| AC-7 | F-103 | `test_retention_prune.py` | `test_f103_ac7_zero_or_missing_settings_noop_and_invalid_values_are_422` |
| AC-8 | F-103 | `test_retention_prune.py` | `test_f103_ac8_cli_json_contract_exit_codes_and_human_table` |
| AC-9 | F-103 | `test_retention_prune.py` | `test_f103_ac9_vacuum_analyze_only_with_apply_flag_and_dry_run_writes_nothing` |
| AC-10 | F-103 | `test_storage_indexes.py` | `test_f103_ac10_idx_runs_case_created_exists_and_serves_case_time_query` |
| AC-11 | F-104 | `crates/qa-workspace-mcp/tests/write_atomic_toctou.rs` | `r1_apply_patch_recheck_returns_checksum_mismatch_when_target_changes_before_rename` |
| AC-12 | F-104 | `test_residual_register.py` | `test_f104_ac12_std_only_constraint_and_r1_accepted_narrowed_tested` |
| AC-13 | F-104 | `test_provision_hash.py` | `test_f104_ac13_pins_are_hex_and_download_refuses_bad_digest_without_extract` |
| AC-14 | F-104 | `test_healthz_provider_state.py` | `test_f104_ac14_healthz_degraded_when_provider_deleted_or_disabled_then_ok` |
| AC-15 | F-104 | `test_residual_register.py` | `test_f104_ac15_m019_r_i_and_r_j_recorded_with_measured_status_and_m019_m014_untouched` |
| AC-16 | F-104 | `test_residual_register.py` | `test_f104_ac16_h10_out_of_scope_pending_and_no_handshake_change` |

## Pinned seams (design/dev must keep these; aligned with design/00-design-plan.md)

1. **F-102 script** — `scripts/test-all.ps1`: exactly 8 non-build `Invoke-Gate -Name "..."`
   rows (pytest, ruff, check_layers, cargo fmt, clippy, cargo test, node --test,
   tsc --noEmit); `cargo fmt --all -- --check` and
   `cargo clippy --workspace --all-targets -- -D warnings` inside the
   `if (-not $SkipRust)` block; `$bad` → `exit 1`, green → `exit 0`; `build` stays
   the `-WithBuild` extra row.
2. **F-102 workflow** — `.github/workflows/ci.yml`: `on.pull_request` and
   `on.push.branches: [main]` with `paths` on both = exactly the 7 OD-1 paths
   (`crates/**`, `services/**`, `apps/**`, `scripts/**`, `Cargo.toml`,
   `Cargo.lock`, `.github/workflows/**`), no `docs/**`, no `**`; `push.tags` SemVer
   and `workflow_dispatch` kept; `concurrency.group` includes
   `github.event_name` and `github.ref`; `cancel-in-progress` is the expression
   `github.event_name == 'pull_request'` (evaluator accepts quotes/whitespace,
   rejects `true`/`&&`); jobs rust/python/invariants/desktop-ui keep all existing
   commands, desktop-ui runs `node --test` on `tests/**/*.test.ts` (direct or via
   npm script) plus build, and `tsc --noEmit` directly or via `npm run typecheck`.
3. **F-103 settings** — `STORAGE_SETTING_KEYS` exported from
   `app.settings.registry` (the oracle also scans `app.storage.retention`,
   `app.evidence.retention`, `app.evidence.store`), keys
   `storage.retention.days` and `storage.retention.max_bundles_per_project`,
   `SettingKey(type="int", default=0, secret=False)`; both merged into
   `SHIPPED_SETTING_KEYS`; invalid writes return 422 with 0 `app_settings` and
   0 `app_settings_audit` rows.
4. **F-103 CLI** — `qa-studio maintenance prune (--dry-run|--apply) [--json] [--vacuum]`
   through `app.cli.__main__`; env `QA_DB_PATH` and `QA_EVIDENCE_ROOT` /
   `AI_QA_EVIDENCE_ROOT`; JSON has all 7 keys
   (`mode`, `days`, `max_bundles_per_project`, `candidates`, `deleted` int,
   `bytes_freed` int, `skipped`); candidate items may be `run_id` strings or
   `{project_id, run_id, bytes}` dicts; skipped items `{project_id, run_id, reason}`
   with reasons `running_campaign`, `latest_pass`, `no_run_record`; usage errors
   (no mode, both modes, `--dry-run --vacuum`, unknown verb/flag) exit 2 with
   `{"error": {"code", "message"}}` and zero maintenance; `--vacuum` with
   `--apply` runs `VACUUM` before `ANALYZE` and never on dry-run/plain apply.
5. **F-103 index** — `SCHEMA_VERSION == 8`, index `idx_runs_case_created` on
   `(case_id, created_at)`, `EXPLAIN QUERY PLAN` uses it; `app/storage/migrations.py`
   git-blob sha1 stays `928161a3d7899aded40ae1e9f4cb60a043191abf`.
6. **F-104 R-1 race seam** — debug-only (`#[cfg(debug_assertions)]`) env
   `QA_WORKSPACE_TEST_RACE_WRITE=<content>`: `write_atomic` overwrites the target
   with the literal env value after temp fsync and before the re-check; re-check
   returns `CHECKSUM_MISMATCH`, target keeps those bytes, `write_atomic` leaves
   no temp file, server keeps answering.
7. **F-104 register** — `docs/modules/M-031-system-hardening/issues/RESIDUAL-hardening-status.md`,
   markdown table rows starting `| id |` for `R-1`, `S-1`, `/healthz`, `R-I`,
   `R-J`, `H-10` with columns `id | origin | status | evidence | owner | next_action`.
   R-1 must contain `accepted (narrowed + tested)`, cite `main.rs` + `write_atomic`
   (or `main.rs:<line>`) + `write_atomic_toctou` or `CHECKSUM_MISMATCH`, name the
   OS-lock/`openat` next action, and not be `closed`. R-I must say open + missing
   rendered UI receipt; R-J must say POSIX closed plus remaining open parts
   (win32/junction/dry_run/injected/rollback). H-10 must carry `out-of-scope`,
   `pending user approval`, owner `product owner`.
8. **F-104 frozen blobs (0 diff)** — M-019 `CARRIED-findings-at-release.md`
   `b447f5dbacbe9305c85f6d8089b7c3054be6c491`, M-014 `RISK-open-residuals.md`
   `727de9673ecf0e79eae20cb60a7298437c4d0945`, Tauri `lib.rs`
   `d434e37f56aebf1bc4f2327ba6b9152c8aea4f4b`; no `h10`/`challenge-response`
   file under `apps/**/src-tauri/src`, `apps/desktop-ui/src`, `crates`,
   `services/agent-orchestrator/app`, `docs/modules/M-031-system-hardening`.

## Notes and assumptions

- `assumption:` The design plan was absent when authoring started and landed
  before final verification; the oracle was aligned to it on two seams:
  `--dry-run --vacuum` is a typed usage error exit 2 (OD-2), and
  `QA_WORKSPACE_TEST_RACE_WRITE` carries literal content, not a file path (OD-6).
  Overturnable by solution designer if those choices change.
- `assumption:` AC-1's runtime "exit 1 on red / exit 0 on green" is pinned from
  the script text (gate failure increments `$bad`, `exit 1`; green `exit 0`)
  rather than executing the 8-tier suite inside a bounded unit test; the full
  script run belongs to the repository gate.
- `note:` AC-10, AC-13 and AC-14 are verify-only; their oracles are green on
  the current baseline because the behaviour already ships in main. Map rows
  still carry `status: red-expected` as the wave-1 declaration.
- `note:` The design plan's work order names the Rust test appended to
  `crates/qa-workspace-mcp/tests/tools_contract.rs`; the oracle lives in its own
  file `write_atomic_toctou.rs` under the same tests directory (task brief
  explicitly allows a Rust integration test under `crates/qa-workspace-mcp/tests/`).
  Both run under `cargo test --workspace`; the developer may add their test
  beside it without touching the oracle.
- `gap:` none. Every AC-1..AC-16 has a primary executable row.
