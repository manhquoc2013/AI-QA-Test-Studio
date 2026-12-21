---
module: M-031
feature-name: System Hardening & Resource Hygiene
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-21
revision: ebff1cd37896e80a58f2e1247ddb281e50a84c06
base-commits: cebf098e0 (gate scope) + ebff1cd37 (feat wave-1)
working-tree: "QA wave-2 writes only docs/modules/M-031-system-hardening/qa/07-qa-report-w2.md and qa/acceptance-map.json; product source, tests, .github/**, docs/intel/**, _state.md, JOURNAL.md untouched (peer edits to _state.md / dev report / _evidence.json were already present and left alone)"
criteria: 16
passed: 16
failed: 0
gaps: 0
white-box-groups: 5
white-box-groups-green: 5
---

# QA Wave 2 Validation Report — M-031 "System Hardening & Resource Hygiene"

## Verdict

**Pass.** All 16 acceptance criteria (AC-1..AC-4 F-102 gate parity / PR CI,
AC-5..AC-10 F-103 evidence retention, AC-11..AC-16 F-104 residual readiness hardening)
are green on the delivered validation revision `ebff1cd37896e80a58f2e1247ddb281e50a84c06`
("feat(M-031): F-102 gate parity/PR CI, F-103 retention prune, F-104 residual hardening")
with declared scope commit `cebf098e0`. All 5 declared `white_box_scopes.M-031` groups in
`docs/intel/_gates.json` pass with fresh receipts (31 passed / 31 combined: 7 + 7 + 3 + 2 +
12), the 6-file oracle bundle passes **17 passed / 17**, the Rust `tools_contract`
regression passes **17 passed / 17**, `test_context_compression.py` regression passes **28
passed / 28**, ruff is clean, `check_layers.py` is clean (196 files), and `cargo fmt` /
`cargo clippy --workspace --all-targets -- -D warnings` are clean.

No application source, tests, `.github/**`, `docs/intel/**`, `_state.md`, `JOURNAL.md` or
other module was edited. `qa/07-qa-report-w1.md` is signed wave-1 baseline evidence and is
left unchanged.

## Environment and commands (revision `ebff1cd37`)

- Base revision: `ebff1cd37896e80a58f2e1247ddb281e50a84c06` (HEAD). Product and test files
  under `services/`, `scripts/`, `.github/`, `crates/`, `apps/` are clean in the working
  tree (`git status --porcelain -- services scripts .github crates` → empty). Only peer
  edits to `_state.md` / `dev/05-dev-w1-system-hardening.md` / `_evidence.json` are dirty
  and were not touched by QA.
- Runtime: Python 3.12.3, pytest 9.2.0, win32; offline (no network/model calls).
- Declared M-031 white-box groups (`docs/intel/_gates.json` `white_box_scopes.M-031`),
  all executed on the current tree:

| # | Declared command | cwd | Receipt | Result | Duration |
|---|---|---|---|---|---|
| 1 | `pytest -q tests/test/test_gate_parity.py tests/test/test_residual_register.py` | `services/agent-orchestrator` | `run_call_00_wkWhM7Z5Hc2F1dU22tvL7352` | **7 passed / 7**, exit 0 | 0.30 s |
| 2 | `pytest -q tests/test/test_retention_prune.py tests/test/test_storage_indexes.py` | `services/agent-orchestrator` | `run_call_01_mGS8F6z3LgGDKrEcQPHf8494` | **7 passed / 7**, exit 0 | 1.53 s |
| 3 | `pytest -q tests/test/test_healthz_provider_state.py tests/test/test_provision_hash.py` | `services/agent-orchestrator` | `run_call_02_MZyh8I6K6yRk4t1tOfjR1351` | **3 passed / 3**, exit 0 | 1.11 s |
| 4 | `cargo test -p qa-workspace-mcp --test write_atomic_toctou` | repo root | bash receipt (exit 0) | **2 passed / 2**, 0 failed | 0.45 s |
| 5 | `pytest -q tests/test/test_provision_cli.py tests/test/test_provision_integrity.py` | `services/agent-orchestrator` | `run_call_03_Y1X3EbMasJ4FFcekbWSi8318` | **12 passed / 12**, exit 0 | 2.02 s |

Combined across the 5 declared groups: **31 passed / 31, 0 failed, 0 skipped**. Group 4 was
run through `bash` because `test_runner` accepts only vitest/jest/pytest/bun/node runners;
counts were read from the cargo summary line (`test result: ok. 2 passed; 0 failed`).

- 6-file oracle bundle (brief command, cwd `services/agent-orchestrator`):
  `python -m pytest tests/test/test_gate_parity.py tests/test/test_retention_prune.py
  tests/test/test_storage_indexes.py tests/test/test_healthz_provider_state.py
  tests/test/test_provision_hash.py tests/test/test_residual_register.py -q` →
  receipt `run_call_00_4ofcfQTQq2KDJjiJTfY27018`: **17 passed / 17**, exit 0, 2.10 s
  (15 Python primary oracle tests + 2 sibling tests). Rust AC-11 primary +
  sibling covered by group 4 (2 / 2).
- Regression relevant to touched code:

| Check | Command | cwd | Result |
|---|---|---|---|
| Rust contract regression | `cargo test -p qa-workspace-mcp --test tools_contract` | repo root | **17 passed / 17**, 0.32 s, exit 0 |
| Context compression (settings catalog touched) | `pytest -q tests/test/test_context_compression.py` | `services/agent-orchestrator` | receipt `run_call_01_ebuYFIiA6P5tkQ1RutH50883`: **28 passed / 28**, 20.27 s, exit 0 |
| Provision CLI + integrity | `pytest -q tests/test/test_provision_cli.py tests/test/test_provision_integrity.py` | `services/agent-orchestrator` | group 5: **12 passed / 12**, 2.02 s, exit 0 |
| Python lint | `python -m ruff check app tests` | `services/agent-orchestrator` | `All checks passed!`, exit 0 |
| Import invariants | `python scripts/check_layers.py` | repo root | `check_layers: OK - 196 file(s) scanned, imports clean`, exit 0 |
| Rust format | `cargo fmt --all -- --check` | repo root | exit 0, no output |
| Rust lint | `cargo clippy --workspace --all-targets -- -D warnings` | repo root | exit 0, no warnings |

## Acceptance criteria — AC-1..AC-16 (16/16 pass)

All 16 rows in `qa/acceptance-map.json` are `status: pass`, each naming the exact test
file + function and carrying the fresh `ebff1cd37` receipts.

| AC | Oracle test (file) | Receipt(s) | Result |
|---|---|---|---|
| AC-1 | `test_f102_ac1_test_all_script_runs_all_eight_gates_in_eight_rows` (`test_gate_parity.py`) | `run_call_00_wkWhM7Z5Hc2F1dU22tvL7352`, bundle `run_call_00_4ofcfQTQq2KDJjiJTfY27018` | Pass |
| AC-2 | `test_f102_ac2_ci_triggers_pr_and_branches_and_jobs_run_full_gates` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-3 | `test_f102_ac3_concurrency_cancels_only_pull_requests_and_keeps_tag_job` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-4 | `test_f102_ac4_path_filters_cover_code_and_ignore_docs_only_changes` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-5 | `test_f103_ac5_dry_run_reports_old_runs_and_apply_deletes_only_them_idempotent` (`test_retention_prune.py`) | `run_call_01_mGS8F6z3LgGDKrEcQPHf8494`, bundle | Pass |
| AC-6 | `test_f103_ac6_protects_running_campaign_latest_pass_and_skips_orphan_dirs` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-7 | `test_f103_ac7_zero_or_missing_settings_noop_and_invalid_values_are_422` + sibling `test_f103_ac7_max_bundles_keeps_newest_per_project_and_protection_wins_cap` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-8 | `test_f103_ac8_cli_json_contract_exit_codes_and_human_table` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-9 | `test_f103_ac9_vacuum_analyze_only_with_apply_flag_and_dry_run_writes_nothing` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-10 | `test_f103_ac10_idx_runs_case_created_exists_and_serves_case_time_query` (`test_storage_indexes.py`) | group 2, bundle | Pass |
| AC-11 | `r1_apply_patch_recheck_returns_checksum_mismatch_when_target_changes_before_rename` + sibling `r1_apply_patch_replaces_atomically_when_target_is_unchanged` (`crates/qa-workspace-mcp/tests/write_atomic_toctou.rs`) | group 4 (bash, exit 0) | Pass |
| AC-12 | `test_f104_ac12_std_only_constraint_and_r1_accepted_narrowed_tested` (`test_residual_register.py`) | group 1, bundle | Pass |
| AC-13 | `test_f104_ac13_pins_are_hex_and_download_refuses_bad_digest_without_extract` + sibling `test_f104_ac13_stamp_shortcut_only_valid_when_pin_matches` (`test_provision_hash.py`) | `run_call_02_MZyh8I6K6yRk4t1tOfjR1351`, bundle | Pass |
| AC-14 | `test_f104_ac14_healthz_degraded_when_provider_deleted_or_disabled_then_ok` (`test_healthz_provider_state.py`) | group 3, bundle | Pass |
| AC-15 | `test_f104_ac15_m019_r_i_and_r_j_recorded_with_measured_status_and_m019_m014_untouched` (`test_residual_register.py`) | group 1, bundle | Pass |
| AC-16 | `test_f104_ac16_h10_out_of_scope_pending_and_no_handshake_change` (`test_residual_register.py`) | group 1, bundle | Pass |

**16 / 16 pass, 0 failed, 0 gaps.**

## Behaviour spot-checks on `ebff1cd37`

**F-102 — gate parity & PR CI**
- `scripts/test-all.ps1`: 8 non-build `Invoke-Gate` rows (pytest, ruff, check_layers,
  cargo fmt, cargo clippy, cargo test --workspace, node --test, tsc --noEmit);
  `cargo fmt --all -- --check` and `cargo clippy --workspace --all-targets -- -D warnings`
  sit inside `if (-not $SkipRust)`; `$bad` counts failures → `exit 1`, otherwise `exit 0`;
  summary line fixed (`"`n" + $bad + " tang DO ..."`).
- `.github/workflows/ci.yml`: `on.push` branches `[main]` + tags + 7 OD-1 paths,
  `on.pull_request` branches `[main]` + same 7 paths (no `docs/**`, no `**`),
  `workflow_dispatch` kept; `concurrency.group` carries
  `github.event_name` + `github.ref` with `cancel-in-progress` true only for pull_request;
  `permissions: contents: read`; desktop-ui `node-version: "24"`, `node --test
  "apps/desktop-ui/tests/**/*.test.ts"`, `tsc --noEmit`, build; rust fmt/clippy/test;
  python ruff+pytest; invariants `check_layers.py`.

**F-103 — evidence storage retention & prune**
- `app/settings/registry.py`: `STORAGE_SETTING_KEYS` (3 int keys, default 0, minimum 0,
  non-secret) merged into `SHIPPED_SETTING_KEYS`; `DEFAULT_SETTING_KEYS` stays empty
  (`DEFAULT OFF`).
- `app/evidence/store.py` `prune_evidence`: SELECT-only on `execution_runs` (no DML
  DELETE anywhere; DB rows are never deleted), directory deletion via `shutil.rmtree`
  confined under evidence root (`_inside_root`), protects runs in a running campaign
  (`running_campaign`) and latest PASS per `(project_id, case_id)` (`latest_pass`), skips
  orphan dirs (`no_run_record`), symlinked/invalid layout (`invalid_layout`) and invalid
  timestamps, dry-run is read-only and idempotent.
- `app/cli/maintenance_run.py`: `maintenance prune` with exactly one of `--dry-run` /
  `--apply`, `--vacuum` only with `--apply` (`--dry-run --vacuum` → exit 2 typed error per
  OD-2), JSON payload 7 keys, exit 0 / 2, VACUUM then ANALYZE only on `--apply --vacuum`,
  `_open_db` uses `open_connection` without `initialize_schema`.

**F-104 — residual readiness hardening**
- `crates/qa-workspace-mcp/src/main.rs`: `QA_WORKSPACE_TEST_RACE_WRITE` seam is inside
  `#[cfg(debug_assertions)]` (lines 1065-1070); post-temp-write re-check before rename
  returns `CHECKSUM_MISMATCH` and leaves no temp file; `#![forbid(unsafe_code)]` intact and
  `Cargo.toml` deps unchanged (`qa-core-py` only).
- `app/mcp/provision.py`: `UV_SHA256`/`NODE_SHA256` pins validated as 64-hex before
  download; `_download_once` raises before `replace` and deletes `.part`; `provision_node`
  re-raises `ProvisionError` to main's failure path (non-zero, no retry); sha-bound stamp
  shortcut only valid when pin matches.
- `/healthz`: no production edit needed; oracle proves deleted/disabled provider → HTTP 200
  `status: degraded`, `models.status: degraded`, `missing_roles: [optimizer]`, no
  secret/base_url/provider-id leak; all deleted → `unconfigured`; reconfigured → `ok/ready`.
- `issues/RESIDUAL-hardening-status.md`: 6 rows (R-1 accepted narrowed+tested citing
  `main.rs:1073` + race test; S-1 verified; `/healthz` verified; R-I open with measured
  status and missing rendered UI receipt; R-J POSIX-closed with open win32/junction/
  injected/dry_run parts; H-10 out-of-scope pending user approval, owner product owner).

**Frozen / out-of-scope constraints (verified by `git diff 99648cff5..ebff1cd37`)**
- 0 diff on `services/agent-orchestrator/app/storage/migrations.py` (SCHEMA_VERSION stays
  8), `Cargo.toml`, `Cargo.lock`, `crates/qa-workspace-mcp/Cargo.toml`,
  `apps/desktop-ui/src-tauri/src/lib.rs`, `docs/modules/M-019-skill-packages`,
  `docs/modules/M-014-extension-platform`, `docs/JOURNAL.md`.
- 0 diff on `apps/desktop-ui/**` (no H-10 challenge-response work, R-I UI receipt still
  open as recorded).
- `docs/intel/_gates.json` change is confined to the declared scope commit `cebf098e0`
  (white-box gate scope declaration, not edited by this seat).

## Notes, assumptions and recommendations

- `assumption:` AC-1's runtime "exit 1 on red / exit 0 on green" is pinned from the script
  text (`$bad` increments → `exit 1`; green `exit 0`) and its static oracle, not by running
  the full 8-tier `scripts/test-all.ps1` inside this bounded verification; the full script
  run belongs to the repository gate. Same assumption as wave-1; overturnable by the
  orchestrator running the repository gate.
- `note:` `cargo fmt --all -- --check` and `cargo clippy --workspace --all-targets -- -D
  warnings` were executed directly on the root workspace (run via `bash`; not wrapped in
  `test_runner`, which only accepts JS/Python runners). Both exited 0 on `ebff1cd37`.
- `recommendation:` `issues/RESIDUAL-hardening-status.md` row `/healthz` cites
  `app/models/factory.py` for `status()`, but the file on disk is `app/llm/factory.py`
  (matches design plan `app/llm/factory.py`). No test or observable behaviour depends on
  this path; developer owner should correct the reference in a follow-up doc edit.
- `note:` No rendered-UI evidence is owed: M-031 changes are scripts/CI/CLI/API/library
  only (R-I's missing rendered UI confirmation for M-019 remains recorded in the residual
  register as open).
- `note:` The developer report and `_state.md` carried pre-existing uncommitted edits from
  parallel sessions at validation time; QA did not touch them, and the product/test files
  validated here match `ebff1cd37` exactly.
