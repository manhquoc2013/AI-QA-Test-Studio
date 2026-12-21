---
module: M-031
feature-name: System Hardening & Resource Hygiene
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-21
revision: c2969bf4f48e53a13e91112eba9c221d3d424fe3
base-commits: cebf098e0 (gate scope) + ebff1cd37 (feat wave-1) + c2969bf4f (validation candidate / B1 rework)
working-tree: "QA writes only services/agent-orchestrator/tests/test/test_retention_prune.py (R1 oracle cases), docs/modules/M-031-system-hardening/qa/07-qa-report-w2.md and qa/acceptance-map.json; product source, .github/**, docs/intel/**, _state.md, JOURNAL.md and other modules untouched (peer edits to _state.md and reviewer report left alone)"
criteria: 16
passed: 16
failed: 0
gaps: 0
white-box-groups: 5
white-box-groups-green: 5
---

# QA Wave 2 Validation Report — M-031 "System Hardening & Resource Hygiene"

## Verdict

**Pass** on validation revision `c2969bf4f48e53a13e91112eba9c221d3d424fe3`
("chore(candidate): M-031 validation candidate", on top of wave-1 `ebff1cd37` and gate
scope `cebf098e0`).

- **16 / 16 acceptance criteria (AC-1..AC-16) pass**, 0 failed, 0 gaps.
- **Reviewer B1 rework verified by oracle:** `app/evidence/store.py` `_running_campaign_ids`
  now catches only `sqlite3.OperationalError`, tolerates only "no such table", and raises
  `EvidenceError` for any other read error; `maintenance prune --apply --json` exits 2
  with a typed `maintenance_error` before any deletion and leaves evidence dirs + DB rows
  intact.
- **Reviewer R1 test gap closed:** two new deterministic, offline, Windows-portable oracle
  tests in `services/agent-orchestrator/tests/test/test_retention_prune.py` cover
  invalid_layout (nested NTFS junction in a run dir, plus a link-like run dir) and
  invalid_timestamp (unparsable and empty `created_at`); both pass, no skips.
- R2 (`scripts/test-all.ps1` ASCII header comment), R3 (`provision.py` `_SHA256_PIN`
  `fullmatch`), R4 (residual register R-1 anchor `main.rs:1060-1089`) and the `/healthz`
  row path (`app/llm/factory.py`) are present in the candidate and validated by the
  existing oracle set.
- All 5 declared `white_box_scopes.M-031` groups in `docs/intel/_gates.json` pass on
  `c2969bf4f` (**33 passed / 33** combined: 7 + 9 + 3 + 2 + 12), the 6-file oracle bundle
  is **19 passed / 19**, `tools_contract` is **17 passed / 17**, `test_context_compression`
  is **28 passed / 28**, ruff is clean, `check_layers.py` is clean (196 files), and
  `cargo fmt --all -- --check` / `cargo clippy --workspace --all-targets -- -D warnings`
  are clean.

## Environment and commands (revision `c2969bf4f`)

- Base revision: `c2969bf4f` (HEAD; product, script, CI and test files clean before QA's
  R1 test edit). Working tree after QA: only `tests/test/test_retention_prune.py` (R1
  cases) plus `qa/07-qa-report-w2.md` and `qa/acceptance-map.json`; peer-dirty `_state.md`
  and reviewer report were not touched.
- Runtime: Python 3.12.3, pytest 9.2.0, win32; offline (no network/model calls); NTFS
  junction creation via `os.symlink` fallback `_winapi.CreateJunction`.
- Declared M-031 white-box groups (`docs/intel/_gates.json` `white_box_scopes.M-031`),
  all executed on the current tree:

| # | Declared command | cwd | Receipt | Result | Duration |
|---|---|---|---|---|---|
| 1 | `pytest -q tests/test/test_gate_parity.py tests/test/test_residual_register.py` | `services/agent-orchestrator` | `run_call_01_JWzJzwJ9OHrWiQTumLXe7642` | **7 passed / 7**, exit 0 | 0.31 s |
| 2 | `pytest -q tests/test/test_retention_prune.py tests/test/test_storage_indexes.py` | `services/agent-orchestrator` | `run_call_02_tIgKC2YBvI25ayyYgzsV9234` | **9 passed / 9**, exit 0 | 1.66 s |
| 3 | `pytest -q tests/test/test_healthz_provider_state.py tests/test/test_provision_hash.py` | `services/agent-orchestrator` | `run_call_03_sCN32LXIlAN3UyWVECYe2374` | **3 passed / 3**, exit 0 | 1.05 s |
| 4 | `cargo test -p qa-workspace-mcp --test write_atomic_toctou` | repo root | bash receipt (exit 0) | **2 passed / 2**, 0 failed | 0.16 s |
| 5 | `pytest -q tests/test/test_provision_cli.py tests/test/test_provision_integrity.py` | `services/agent-orchestrator` | `run_call_04_mNbPYUFuxY5HGd54WthP8961` | **12 passed / 12**, exit 0 | 2.02 s |

Combined across the 5 declared groups: **33 passed / 33, 0 failed, 0 skipped.** Group 4 was
run through `bash` because `test_runner` accepts only vitest/jest/pytest/bun/node runners;
counts were read from the cargo summary line (`test result: ok. 2 passed; 0 failed`).

- 6-file oracle bundle (brief command, cwd `services/agent-orchestrator`):
  `python -m pytest tests/test/test_gate_parity.py tests/test/test_retention_prune.py
  tests/test/test_storage_indexes.py tests/test/test_healthz_provider_state.py
  tests/test/test_provision_hash.py tests/test/test_residual_register.py -q` →
  receipt `run_call_00_BYXMa5hnA4WIkzRDG9Hq3504`: **19 passed / 19**, exit 0, 2.27 s
  (15 Python primary oracle tests + 2 siblings + 2 new R1 AC-6 sibling tests). Rust AC-11
  primary + sibling covered by group 4 (2 / 2).
- Regression relevant to touched code:

| Check | Command | cwd | Result |
|---|---|---|---|
| Rust contract regression | `cargo test -p qa-workspace-mcp --test tools_contract` | repo root | **17 passed / 17**, 0.32 s, exit 0 |
| Context compression (settings catalog touched) | `pytest -q tests/test/test_context_compression.py` | `services/agent-orchestrator` | receipt `run_call_00_q09yVAVtW4Pm0RCtZeQ13057`: **28 passed / 28**, 17.03 s, exit 0 |
| Provision CLI + integrity | `pytest -q tests/test/test_provision_cli.py tests/test/test_provision_integrity.py` | `services/agent-orchestrator` | group 5: **12 passed / 12**, 2.02 s, exit 0 |
| Python lint | `python -m ruff check app tests` | `services/agent-orchestrator` | `All checks passed!`, exit 0 |
| Import invariants | `python scripts/check_layers.py` | repo root | `check_layers: OK - 196 file(s) scanned, imports clean`, exit 0 |
| Rust format | `cargo fmt --all -- --check` | repo root | exit 0, no output |
| Rust lint | `cargo clippy --workspace --all-targets -- -D warnings` | repo root | exit 0, no warnings |

## Acceptance criteria — AC-1..AC-16 (16/16 pass)

All 16 rows in `qa/acceptance-map.json` are `status: pass`, each naming the exact test
file + function and carrying the fresh `c2969bf4f` receipts.

| AC | Oracle test (file) | Receipt(s) | Result |
|---|---|---|---|
| AC-1 | `test_f102_ac1_test_all_script_runs_all_eight_gates_in_eight_rows` (`test_gate_parity.py`) | `run_call_01_JWzJzwJ9OHrWiQTumLXe7642`, bundle `run_call_00_BYXMa5hnA4WIkzRDG9Hq3504` | Pass |
| AC-2 | `test_f102_ac2_ci_triggers_pr_and_branches_and_jobs_run_full_gates` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-3 | `test_f102_ac3_concurrency_cancels_only_pull_requests_and_keeps_tag_job` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-4 | `test_f102_ac4_path_filters_cover_code_and_ignore_docs_only_changes` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-5 | `test_f103_ac5_dry_run_reports_old_runs_and_apply_deletes_only_them_idempotent` (`test_retention_prune.py`) | `run_call_02_tIgKC2YBvI25ayyYgzsV9234`, bundle | Pass |
| AC-6 | `test_f103_ac6_protects_running_campaign_latest_pass_and_skips_orphan_dirs` + new R1 siblings `test_f103_ac6_campaigns_read_error_fails_closed_before_deletion`, `test_f103_ac6_skips_link_layouts_and_invalid_timestamps` (`test_retention_prune.py`) | group 2 (8 tests in file), bundle | Pass |
| AC-7 | `test_f103_ac7_zero_or_missing_settings_noop_and_invalid_values_are_422` + sibling `test_f103_ac7_max_bundles_keeps_newest_per_project_and_protection_wins_cap` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-8 | `test_f103_ac8_cli_json_contract_exit_codes_and_human_table` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-9 | `test_f103_ac9_vacuum_analyze_only_with_apply_flag_and_dry_run_writes_nothing` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-10 | `test_f103_ac10_idx_runs_case_created_exists_and_serves_case_time_query` (`test_storage_indexes.py`) | group 2, bundle | Pass |
| AC-11 | `r1_apply_patch_recheck_returns_checksum_mismatch_when_target_changes_before_rename` + sibling `r1_apply_patch_replaces_atomically_when_target_is_unchanged` (`crates/qa-workspace-mcp/tests/write_atomic_toctou.rs`) | group 4 (bash, exit 0) | Pass |
| AC-12 | `test_f104_ac12_std_only_constraint_and_r1_accepted_narrowed_tested` (`test_residual_register.py`) | group 1, bundle | Pass |
| AC-13 | `test_f104_ac13_pins_are_hex_and_download_refuses_bad_digest_without_extract` + sibling `test_f104_ac13_stamp_shortcut_only_valid_when_pin_matches` (`test_provision_hash.py`) | `run_call_03_sCN32LXIlAN3UyWVECYe2374`, bundle | Pass |
| AC-14 | `test_f104_ac14_healthz_degraded_when_provider_deleted_or_disabled_then_ok` (`test_healthz_provider_state.py`) | group 3, bundle | Pass |
| AC-15 | `test_f104_ac15_m019_r_i_and_r_j_recorded_with_measured_status_and_m019_m014_untouched` (`test_residual_register.py`) | group 1, bundle | Pass |
| AC-16 | `test_f104_ac16_h10_out_of_scope_pending_and_no_handshake_change` (`test_residual_register.py`) | group 1, bundle | Pass |

**16 / 16 pass, 0 failed, 0 gaps.**

## R1 oracle additions (in `test_retention_prune.py`)

Both tests use temp SQLite + temp evidence trees, no network and no sleeps, and skip only
if the platform cannot create directory links (on this Windows runner the NTFS junction
fallback succeeded and the tests **passed**, not skipped).

1. `test_f103_ac6_campaigns_read_error_fails_closed_before_deletion` (B1 fail-closed):
   - healthy-schema baseline: `--dry-run --json` protects the running-campaign run
     (`running_campaign`), only the free old run is a candidate;
   - then `campaigns` is replaced by `campaigns (id TEXT PRIMARY KEY)` (no `status`
     column) so the read raises `OperationalError: no such column: status`;
   - direct seam: `prune_evidence(..., days=7, apply=True)` raises `EvidenceError`;
   - CLI seam: `maintenance prune --apply --json` exits **2** with typed
     `{"error": {"code": "maintenance_error", "message": ...}}`, no traceback, both
     evidence dirs still present, `execution_runs` row ids unchanged.
2. `test_f103_ac6_skips_link_layouts_and_invalid_timestamps`:
   - eligible control run `RUN-CONTROL` deleted (proves prune ran);
   - `RUN-NESTED-LINK` contains a nested junction to an outside directory → whole run dir
     skipped with reason `invalid_layout`, not a candidate, link entry and outside target
     bytes intact;
   - `RUN-DIR-LINK` is itself a link-like run directory → never followed, never a
     candidate, never deleted, outside target intact;
   - `RUN-INVALID-TS` (`created_at="not-a-timestamp"`) and `RUN-EMPTY-TS` (`created_at=""`)
     → skipped with reason `invalid_timestamp`, dirs intact, not candidates;
   - `execution_runs` rows unchanged.
   Links are removed in `finally` (`os.rmdir` on Windows / `os.unlink` on POSIX).

## Reviewer rework verification on `c2969bf4f`

- **B1 (blocking) — `_running_campaign_ids` fail-open:** verified by code inspection
  (`store.py` catches `sqlite3.OperationalError`, matches only "no such table", raises
  `EvidenceError` otherwise) and by the new oracle test above (exit 2 `maintenance_error`,
  zero deletion).
- **R2 — ASCII-only `scripts/test-all.ps1` header:** em dash replaced by `-` in the
  candidate; gate-parity oracle still passes (8 gate rows intact).
- **R3 — `_SHA256_PIN.fullmatch`:** `provision.py` now uses `fullmatch` so trailing
  newline cannot pass pin validation; provision hash/integrity/CLI oracles all pass.
- **R4 — residual register anchors:** R-1 now cites `crates/qa-workspace-mcp/src/main.rs:1060-1089`
  (the re-check block), and the `/healthz` row cites `app/llm/factory.py`; residual
  register oracle passes.
- **Wave-1 delivered behaviour re-confirmed on the candidate:** F-102 8 gate rows + CI
  triggers/paths/concurrency; F-103 SELECT-only prune, `running_campaign`/`latest_pass`/
  `no_run_record` protections, default-off int settings, JSON contract, VACUUM/ANALYZE only
  with `--apply --vacuum`; F-104 debug-only race seam, provision pins, `/healthz` degraded,
  residual register rows. Frozen blobs (migrations.py v8, Cargo.toml/lock, Tauri lib.rs,
  M-019/M-014, JOURNAL.md) keep 0 diff `99648cff5..c2969bf4f`.

## Notes, assumptions and recommendations

- `assumption:` AC-1's runtime "exit 1 on red / exit 0 on green" remains pinned from the
  script text (`$bad` increments → `exit 1`; green `exit 0`) and its static oracle, not by
  running the full 8-tier `scripts/test-all.ps1` in this bounded verification; the full
  script run belongs to the repository gate. Overturnable by the orchestrator running the
  repository gate.
- `note:` `cargo fmt`, `cargo clippy` and the Rust tests were executed via `bash` on the
  root workspace because `test_runner` accepts only JS/Python runners; all exited 0.
- `note:` `qa/acceptance-map.json` row AC-6 now records the two R1 sibling tests and the
  B1 fail-closed assertion; all rows cite fresh `c2969bf4f` receipts.
- `recommendation:` R3's test-hardening suggestion (assert 0 `urlopen` calls and 63/65-hex
  pins in `test_provision_hash.py`) was outside this rework's QA edit scope
  (`test_retention_prune.py` only); the production `fullmatch` fix is in place and the
  existing provision oracles are green. Optional follow-up for a future wave.
- `note:` No rendered-UI evidence is owed: M-031 changes are scripts/CI/CLI/API/library
  only (R-I's missing rendered UI confirmation for M-019 remains recorded in the residual
  register as open).
