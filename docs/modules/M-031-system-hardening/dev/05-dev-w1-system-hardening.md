# M-031 W1 dev report — system hardening (F-102, F-103, F-104)
## Work orders delivered
- WO-m031-f102-gate-parity → partial: scripts/test-all.ps1 now runs 8 tiers (cargo fmt + clippy; AC-1 green). .github/workflows/ci.yml NOT edited — seat permission denies .github/workflows/**.
- WO-m031-f103-retention-prune → partial: registry keys, SHIPPED merge, prune_evidence, maintenance CLI, pin update shipped and scratch-proven; QA oracle fails in fixture `_connect` (thread-bound sqlite) before product code.
- WO-m031-f104-residual-readiness → partial: debug race seam, tools_contract race test, provision pin/.part hardening, residual register shipped; cargo test unreachable from this seat (shell deny `*go test*`).
## Files changed
scripts/test-all.ps1; app/settings/registry.py; app/api/server.py (+STORAGE_SETTING_KEYS only); app/evidence/store.py; app/cli/maintenance_run.py (NEW); app/cli/__init__.py; app/mcp/provision.py; tests/test/test_context_compression.py (pin); crates/qa-workspace-mcp/src/main.rs; crates/qa-workspace-mcp/tests/tools_contract.rs; docs/modules/M-031-system-hardening/issues/RESIDUAL-hardening-status.md (NEW). ci.yml unchanged.
## Tests owed (test seat, exact files)
- `cargo test --workspace` (cwd `.`) → AC-11: write_atomic_toctou.rs + tools_contract.rs race test.
- `pytest tests/test/test_retention_prune.py` (cwd services/agent-orchestrator) → AC-5..AC-9 after qa fixes `_connect` (check_same_thread=False).
- `pytest tests/test/test_gate_parity.py` → AC-1 green; AC-2..AC-4 red until ci.yml edited.
- Receipt run_call_00_6Zrook20KZf68Qipsgo31632: 50 passed / 6 failed, all 6 at `_set_retention` fixture thread error.
- Scratch verify_prune.py exit 0: AC-5..AC-9 flows asserted (dry/apply 4, cap=1, exit 2 usage, 0 DML, VACUUM<ANALYZE, sqlite_stat1).
## Build, lint, typecheck run
- `python -m ruff check app tests` exit 0; `python scripts/check_layers.py` exit 0 (196 files); `cargo clippy --workspace --all-targets -- -D warnings` exit 0; `cargo check --workspace --all-targets` exit 0.
- `cargo fmt --all -- --check` exit 1, diffs only in QA-owned write_atomic_toctou.rs; rustfmt clean on my Rust files. Not runnable here: scripts/test-all.ps1, cargo test.
## Data and contract changes
No migration: migrations.py 0 diff, SCHEMA_VERSION == 8. Additive: storage.retention.days + storage.retention.max_bundles_per_project (int>=0, default 0 = no-op) merged into SHIPPED_SETTING_KEYS (rollback: drop tuple+merge). No DB rows deleted. New CLI `qa-studio maintenance prune`; new residual register.
## Method
OD-1..OD-6 as designed: depth-2 run-dir scan with `_SEGMENT` + `_is_link_like` + root confinement; protections running_campaign, latest_pass, no_run_record, invalid_layout, invalid_timestamp; debug-only env seam compiled out of release; `--vacuum` runs VACUUM then ANALYZE only after `--apply`.
## Open risks
- ci.yml refused by seat rules (AC-2..AC-4) → owner: orchestrator / root session.
- QA fixture test_retention_prune.py::_connect thread-bound → owner: qa-engineer.
- QA oracle write_atomic_toctou.rs not rustfmt-clean + Rust test execution owed → owner: qa-engineer / test seat.
