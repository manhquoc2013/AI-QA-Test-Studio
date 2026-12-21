---
feature-id: M-031
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-21
revision: 9cbbaa6ff
---
## Gates cited
- This seat on `9cbbaa6ff`: `python -m ruff check app tests` (cwd `services/agent-orchestrator`, includes the new oracle tests) All checks passed exit 0. Product source is byte-identical to `c2969bf4f` where this seat ran `python scripts/check_layers.py` OK 196 files exit 0, `cargo fmt --all -- --check` exit 0, `cargo clippy --workspace --all-targets -- -D warnings` exit 0, and repro `verify_b1_rework.py` (exit 0, 17/17 PASS).
- Carried receipts: QA wave-2 on `c2969bf4f` (QA test file identical to `9cbbaa6ff`) 6-file bundle `run_call_00_BYXMa5hnA4WIkzRDG9Hq3504` 19 passed / 19 and retention+indexes `run_call_02_tIgKC2YBvI25ayyYgzsV9234` 9 passed / 9, including the two new AC-6 tests; dev receipt `run_call_02_ET_md6PAdg4SfkUVxgURIfp2502` 60 passed. `pytest`/`cargo test` NOT re-run by this seat (no `test_runner` grant) — QA owns acceptance execution and release joins both verdicts on `9cbbaa6ff`.
## Scope inspected
Delta `c2969bf4f..9cbbaa6ff` = 5 files only: `services/agent-orchestrator/tests/test/test_retention_prune.py` (+224: docstring reasons, `import os`, `test_f103_ac6_campaigns_read_error_fails_closed_before_deletion`, `test_f103_ac6_skips_link_layouts_and_invalid_timestamps`, helpers `_make_dir_link`/`_remove_dir_link`/`_seed_run_raw_timestamp`), `qa/07-qa-report-w2.md`, `qa/acceptance-map.json` (revision bumped to `c2969bf4f`, AC-6 evidence names the R1 siblings), `_state.md`, `reviewer/08-review-report.md`; nothing else (`git diff --stat` verified). New tests checked against production: fail-closed case drives real `prune_evidence(apply=True)` → `EvidenceError` and the real CLI (`--apply --json` → exit 2, `error.code == maintenance_error`, no traceback, evidence dirs and `execution_runs` rows intact); link case matches `store.py:619-624` (`invalid_layout`), `:626-634` (`invalid_timestamp`, empty string included), `:606-607` (link-like run dir silently skipped, never candidate/deleted) with an eligible control run deleted so the prune provably ran; no existing assertion changed or weakened, B1 verification is codified not disputed. Prior pass (`99648cff5..c2969bf4f`) covered all 29 files in full, boundaries intact (`migrations.py` 0 diff, `SCHEMA_VERSION = 8`, M-019/M-014/H-10/Cargo files/`JOURNAL.md` 0 diff, `docs/intel` commits only `_gates.json` with the 5 declared M-031 groups, `#![forbid(unsafe_code)]`, `#[cfg(debug_assertions)]` seam, tag CI job preserved).
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| R6 (nit, open) | low × possible | `services/agent-orchestrator/tests/test/test_provision_hash.py:85-96` | Oracle does not assert 0 `urlopen` calls or 63/65-hex pins for malformed pins; production rejects via `_SHA256_PIN.fullmatch` (`provision.py:235`), dev scratch verify_rework: 0 urlopen, 0 `.part`. | `provision.py:224,235`; test loop discards `calls`. | Optional oracle tightening next time QA touches the file. | qa-engineer |
| R5 (note) | low × likely | `crates/qa-workspace-mcp/tests/write_atomic_toctou.rs` + `tests/tools_contract.rs` | Race-seam test exists twice (QA oracle + dev test in `tools_contract.rs`); intended split per design seam lines 28/31. | Both spawn the binary with `QA_WORKSPACE_TEST_RACE_WRITE`. | None. | — |
## Verdict
Pass at `9cbbaa6ff` — B1 fix verified (fail-closed `running_campaign` guard, `maintenance_error` exit 2 before any deletion, lazy absent table still unprotected), R2/R3/R4 verified; R1 closed by the QA-owned `test_retention_prune.py` additions, which test AC-6 protections accurately and do not weaken the B1 evidence; delta carries no product source change; no blocking defect remains.
## Untested edges
- `pytest` oracle bundle and Rust test binaries not re-executed by this seat (no `test_runner` grant); reliance on QA wave-2 and dev receipts above.
- No live `scripts/test-all.ps1` 8-tier run on Windows PowerShell 5.1 in this seat.
- The link-layout test calls `pytest.skip` where the platform cannot create directory links (e.g. Windows without symlink privilege and without `_winapi.CreateJunction`); it did execute on this Windows host under QA.
