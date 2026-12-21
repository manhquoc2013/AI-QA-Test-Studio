---
module: M-031
feature-name: System Hardening & Resource Hygiene
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-21
revision: 9cbbaa6ffca1d365eb60bfeacee70a3706bebdbc
base-commits: cebf098e0 (gate scope) + ebff1cd37 (feat wave-1) + c2969bf4f (validation candidate / B1 rework) + 9cbbaa6ff (QA wave-2 artifacts + R1 tests committed; source identical to c2969bf4f)
working-tree: "Re-bind pass: QA edits only docs/modules/M-031-system-hardening/qa/07-qa-report-w2.md and qa/acceptance-map.json to record revision 9cbbaa6ff; no source or test changes in this pass (R1 oracle tests in test_retention_prune.py were authored in the previous pass on c2969bf4f and are already committed in 9cbbaa6ff)"
criteria: 16
passed: 16
failed: 0
gaps: 0
white-box-groups: 5
white-box-groups-green: 5
---

# QA Wave 2 Validation Report — M-031 "System Hardening & Resource Hygiene"

## Verdict

**Pass** on validation revision `9cbbaa6ffca1d365eb60bfeacee70a3706bebdbc`
("chore(M-031): QA wave-2 and code-review rework verification"), whose source code is
identical to the previously validated candidate `c2969bf4f`
(`git diff --stat c2969bf4f 9cbbaa6ff` touches only `docs/modules/M-031-system-hardening/**`
and `services/agent-orchestrator/tests/test/test_retention_prune.py`; product source, scripts,
CI and crates are byte-identical).

- **16 / 16 acceptance criteria (AC-1..AC-16) pass**, 0 failed, 0 gaps.
- **Reviewer B1 rework verified by oracle:** `app/evidence/store.py` `_running_campaign_ids`
  now catches only `sqlite3.OperationalError`, tolerates only "no such table", and raises
  `EvidenceError` for any other read error; `maintenance prune --apply --json` exits 2
  with a typed `maintenance_error` before any deletion and leaves evidence dirs + DB rows
  intact.
- **Reviewer R1 test gap closed:** two deterministic, offline, Windows-portable oracle
  tests in `services/agent-orchestrator/tests/test/test_retention_prune.py` cover
  invalid_layout (nested NTFS junction in a run dir, plus a link-like run dir) and
  invalid_timestamp (unparsable and empty `created_at`); both pass, no skips.
- R2 (`scripts/test-all.ps1` ASCII header comment), R3 (`provision.py` `_SHA256_PIN`
  `fullmatch`), R4 (residual register R-1 anchor `main.rs:1060-1089`) and the `/healthz`
  row path (`app/llm/factory.py`) are present in the delivered code and validated by the
  existing oracle set.
- All 5 declared `white_box_scopes.M-031` groups in `docs/intel/_gates.json` pass on the
  delivered source (**33 passed / 33** combined: 7 + 9 + 3 + 2 + 12), the 6-file oracle
  bundle re-run on `9cbbaa6ff` is **19 passed / 19** (2.27 s), `write_atomic_toctou`
  re-run on `9cbbaa6ff` is **2 passed / 2** (0.15 s), `tools_contract` is **17 passed / 17**,
  `test_context_compression` is **28 passed / 28**, ruff is clean, `check_layers.py` is
  clean (196 files), and `cargo fmt --all -- --check` / `cargo clippy --workspace
  --all-targets -- -D warnings` are clean.

## Re-bind verification on HEAD `9cbbaa6ff`

- `git diff --stat c2969bf4f 9cbbaa6ff`: only `_state.md`, `reviewer/08-review-report.md`,
  `qa/07-qa-report-w2.md`, `qa/acceptance-map.json` and
  `tests/test/test_retention_prune.py` (the committed R1 tests) changed — 0 product-source
  diff, so the c2969bf4f rework checks carry over.
- Fresh 6-file oracle bundle re-run on `9cbbaa6ff` (cwd `services/agent-orchestrator`):
  receipt `run_call_00_twdhFJcjzMqxPnysPoj35192` — **19 passed / 19**, 2.27 s, exit 0.
  (Also recorded as `run_call_01_FJNr1oiWQBt5jBO9qVaF4384`, 19 passed / 19, 2.30 s, same
  content.)
- Fresh Rust re-run on `9cbbaa6ff` (cwd repo root):
  `cargo test -p qa-workspace-mcp --test write_atomic_toctou` — **2 passed / 2**, 0.15 s,
  exit 0 (`test result: ok. 2 passed; 0 failed`).
- Working tree after this pass: only the two QA artifact files
  (`qa/07-qa-report-w2.md`, `qa/acceptance-map.json`) modified; no source/tests touched.

## Environment and commands (revision `9cbbaa6ff`; source identical to `c2969bf4f`)

- Base revision: `9cbbaa6ff` (HEAD). Runtime: Python 3.12.3, pytest 9.2.0, win32; offline
  (no network/model calls); NTFS junction creation via `os.symlink` fallback
  `_winapi.CreateJunction`.
- Declared M-031 white-box groups (`docs/intel/_gates.json` `white_box_scopes.M-031`):

| # | Declared command | cwd | Receipt | Result | Duration |
|---|---|---|---|---|---|
| 1 | `pytest -q tests/test/test_gate_parity.py tests/test/test_residual_register.py` | `services/agent-orchestrator` | `run_call_01_JWzJzwJ9OHrWiQTumLXe7642` (reused on identical content) | **7 passed / 7**, exit 0 | 0.31 s |
| 2 | `pytest -q tests/test/test_retention_prune.py tests/test/test_storage_indexes.py` | `services/agent-orchestrator` | `run_call_02_tIgKC2YBvI25ayyYgzsV9234` (reused on identical content) | **9 passed / 9**, exit 0 | 1.66 s |
| 3 | `pytest -q tests/test/test_healthz_provider_state.py tests/test/test_provision_hash.py` | `services/agent-orchestrator` | `run_call_03_sCN32LXIlAN3UyWVECYe2374` (reused on identical content) | **3 passed / 3**, exit 0 | 1.05 s |
| 4 | `cargo test -p qa-workspace-mcp --test write_atomic_toctou` | repo root | bash receipt (exit 0), re-run on `9cbbaa6ff` | **2 passed / 2**, 0 failed | 0.15 s |
| 5 | `pytest -q tests/test/test_provision_cli.py tests/test/test_provision_integrity.py` | `services/agent-orchestrator` | `run_call_04_mNbPYUFuxY5HGd54WthP8961` (reused on identical content) | **12 passed / 12**, exit 0 | 2.02 s |

Combined across the 5 declared groups: **33 passed / 33, 0 failed, 0 skipped.** Group 4 was
run through `bash` because `test_runner` accepts only vitest/jest/pytest/bun/node runners;
counts were read from the cargo summary line (`test result: ok. 2 passed; 0 failed`).

- 6-file oracle bundle (brief command, cwd `services/agent-orchestrator`):
  `python -m pytest tests/test/test_retention_prune.py tests/test/test_gate_parity.py
  tests/test/test_storage_indexes.py tests/test/test_healthz_provider_state.py
  tests/test/test_provision_hash.py tests/test/test_residual_register.py -q` →
  receipt `run_call_00_twdhFJcjzMqxPnysPoj35192` on `9cbbaa6ff`: **19 passed / 19**,
  exit 0, 2.27 s (15 Python primary oracle tests + 2 siblings + 2 new R1 AC-6 sibling
  tests). Rust AC-11 primary + sibling covered by group 4 (2 / 2).
- Regression relevant to touched code (all on source identical to `c2969bf4f`):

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
file + function and carrying the `9cbbaa6ff` / identical-source receipts.

| AC | Oracle test (file) | Receipt(s) | Result |
|---|---|---|---|
| AC-1 | `test_f102_ac1_test_all_script_runs_all_eight_gates_in_eight_rows` (`test_gate_parity.py`) | group 1, bundle `run_call_00_twdhFJcjzMqxPnysPoj35192` | Pass |
| AC-2 | `test_f102_ac2_ci_triggers_pr_and_branches_and_jobs_run_full_gates` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-3 | `test_f102_ac3_concurrency_cancels_only_pull_requests_and_keeps_tag_job` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-4 | `test_f102_ac4_path_filters_cover_code_and_ignore_docs_only_changes` (`test_gate_parity.py`) | group 1, bundle | Pass |
| AC-5 | `test_f103_ac5_dry_run_reports_old_runs_and_apply_deletes_only_them_idempotent` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-6 | `test_f103_ac6_protects_running_campaign_latest_pass_and_skips_orphan_dirs` + R1 siblings `test_f103_ac6_campaigns_read_error_fails_closed_before_deletion`, `test_f103_ac6_skips_link_layouts_and_invalid_timestamps` (`test_retention_prune.py`) | group 2 (8 tests in file), bundle | Pass |
| AC-7 | `test_f103_ac7_zero_or_missing_settings_noop_and_invalid_values_are_422` + sibling `test_f103_ac7_max_bundles_keeps_newest_per_project_and_protection_wins_cap` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-8 | `test_f103_ac8_cli_json_contract_exit_codes_and_human_table` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-9 | `test_f103_ac9_vacuum_analyze_only_with_apply_flag_and_dry_run_writes_nothing` (`test_retention_prune.py`) | group 2, bundle | Pass |
| AC-10 | `test_f103_ac10_idx_runs_case_created_exists_and_serves_case_time_query` (`test_storage_indexes.py`) | group 2, bundle | Pass |
| AC-11 | `r1_apply_patch_recheck_returns_checksum_mismatch_when_target_changes_before_rename` + sibling `r1_apply_patch_replaces_atomically_when_target_is_unchanged` (`crates/qa-workspace-mcp/tests/write_atomic_toctou.rs`) | group 4 (bash re-run on `9cbbaa6ff`, exit 0) | Pass |
| AC-12 | `test_f104_ac12_std_only_constraint_and_r1_accepted_narrowed_tested` (`test_residual_register.py`) | group 1, bundle | Pass |
| AC-13 | `test_f104_ac13_pins_are_hex_and_download_refuses_bad_digest_without_extract` + sibling `test_f104_ac13_stamp_shortcut_only_valid_when_pin_matches` (`test_provision_hash.py`) | group 3, bundle | Pass |
| AC-14 | `test_f104_ac14_healthz_degraded_when_provider_deleted_or_disabled_then_ok` (`test_healthz_provider_state.py`) | group 3, bundle | Pass |
| AC-15 | `test_f104_ac15_m019_r_i_and_r_j_recorded_with_measured_status_and_m019_m014_untouched` (`test_residual_register.py`) | group 1, bundle | Pass |
| AC-16 | `test_f104_ac16_h10_out_of_scope_pending_and_no_handshake_change` (`test_residual_register.py`) | group 1, bundle | Pass |

**16 / 16 pass, 0 failed, 0 gaps.**

## R1 oracle additions (committed in `test_retention_prune.py` on `9cbbaa6ff`)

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

## Reviewer rework verification

- **B1 (blocking) — `_running_campaign_ids` fail-open:** verified by code inspection
  (`store.py` catches `sqlite3.OperationalError`, matches only "no such table", raises
  `EvidenceError` otherwise) and by the new oracle test above (exit 2 `maintenance_error`,
  zero deletion).
- **R2 — ASCII-only `scripts/test-all.ps1` header:** em dash replaced by `-`; gate-parity
  oracle still passes (8 gate rows intact).
- **R3 — `_SHA256_PIN.fullmatch`:** `provision.py` now uses `fullmatch` so trailing
  newline cannot pass pin validation; provision hash/integrity/CLI oracles all pass.
- **R4 — residual register anchors:** R-1 now cites `crates/qa-workspace-mcp/src/main.rs:1060-1089`
  (the re-check block), and the `/healthz` row cites `app/llm/factory.py`; residual
  register oracle passes.
- **Wave-1 delivered behaviour re-confirmed:** F-102 8 gate rows + CI
  triggers/paths/concurrency; F-103 SELECT-only prune, `running_campaign`/`latest_pass`/
  `no_run_record` protections, default-off int settings, JSON contract, VACUUM/ANALYZE only
  with `--apply --vacuum`; F-104 debug-only race seam, provision pins, `/healthz` degraded,
  residual register rows. Frozen blobs (migrations.py v8, Cargo.toml/lock, Tauri lib.rs,
  M-019/M-014, JOURNAL.md) keep 0 diff `99648cff5..9cbbaa6ff`.

## Notes, assumptions and recommendations

- `assumption:` AC-1's runtime "exit 1 on red / exit 0 on green" remains pinned from the
  script text (`$bad` increments → `exit 1`; green `exit 0`) and its static oracle, not by
  running the full 8-tier `scripts/test-all.ps1` in this bounded verification; the full
  script run belongs to the repository gate. Overturnable by the orchestrator running the
  repository gate.
- `note:` Group receipts for groups 1, 2, 3, 5 and the regression checks (`tools_contract`,
  `test_context_compression`, ruff, check_layers, fmt, clippy) were produced on the
  identical source of `c2969bf4f`; on `9cbbaa6ff` the 6-file oracle bundle
  (`run_call_00_twdhFJcjzMqxPnysPoj35192`) and `write_atomic_toctou` were executed fresh and
  match the same counts. `cargo fmt`, `cargo clippy` and Rust tests run through `bash`
  because `test_runner` accepts only JS/Python runners.
- `recommendation:` R3's test-hardening suggestion (assert 0 `urlopen` calls and 63/65-hex
  pins in `test_provision_hash.py`) was outside this rework's QA edit scope; the production
  `fullmatch` fix is in place and existing provision oracles are green. Optional follow-up.
- `note:` No rendered-UI evidence is owed: M-031 changes are scripts/CI/CLI/API/library
  only (R-I's missing rendered UI confirmation for M-019 remains recorded in the residual
  register as open).
