# Dev report — wave 1: qa-supervisor (F-024)

WO-TRI-1796619900068-cdf9-backend: **implemented**. Files: root `Cargo.toml` (members += `crates/qa-supervisor`, rest byte-identical); `crates/qa-supervisor/Cargo.toml` (no `[dependencies]` — std-only, BR-4); `src/lib.rs` (`Supervisor`: spawn/wait_timeout/healthcheck/stop/stop_all/Drop; mandatory `Timeout`, zero refused; Windows `taskkill /T /F`, Unix `process_group(0)`+`killpg` SIGTERM→SIGKILL — BA Q-05 decision resolved); `src/bin/sup_helper.rs` + `tests/supervisor_lifecycle.rs` (test-only helper process, 4 cases).

## Tests run

- `cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle` → exit 0: `test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.66s` — AC-10 spawn+stop, AC-11 timeout tree-kill incl. grandchild dead at OS level, AC-12 stop_all idempotent, AC-13/§7.2 no orphan after drop (pid-level probes).
- `cargo check --workspace --all-targets` → exit 0: `    Finished \`dev\` profile [unoptimized + debuginfo] target(s) in 0.25s`
- `cargo clippy --manifest-path crates/qa-supervisor/Cargo.toml --all-targets -- -D warnings` → exit 0 (one `io_other_error` fix).
- WO verify #1: literal `npx tsc --noEmit -p apps/desktop-ui` not runnable here (npx resolves wrong package); package script `npm run typecheck --prefix apps/desktop-ui` → exit 0.

Data/contract changes: `none` (new crate only).

## Method

No design stage; brief + intake record. std-only ⇒ hand-declared Win32/libc externs (only `unsafe`); rejected windows/nix crates (BR-4) and Job Objects (ceiling recorded as `SIMPLIFICATION:` with upgrade path). Idempotence via `HashMap::remove`/`drain`; poisoned-lock recovery so Drop cannot leak; direct child reaped after every tree-kill.

## Open risks

- taskkill "already gone" detection is English-substring based; non-English locale degrades the clean no-op to the direct-kill fallback. Owner: reviewer / future windows-crate migration.
- Fallback kill covers only the direct child when taskkill fails; Job Objects close the gap. Owner: future maintainer.
- `docs/JOURNAL.md` append owed by orchestrator (outside my write boundary): "M-007/F-024: added std-only crate crates/qa-supervisor (§7.2 no-orphan supervisor) as 4th workspace member".

## Addendum — re-plan-rung confirmation (ladder-mandated)

The delivered crate `crates/qa-supervisor` is **unchanged** and satisfies the current plan: QA's
re-plan pass added 2 acceptance tests to `crates/qa-supervisor/tests/supervisor_lifecycle.rs`
(`supervisor_is_workspace_member_std_only_with_full_api` for AC-8, `lifecycle_suite_covers_spawn_stop_timeout_stop_all_drop`
for AC-14 — owned by the QA seat, no product code touched), bringing the suite to **6/6 passed,
exit 0** on both `cargo test -p qa-supervisor --test supervisor_lifecycle` and the dispatch's
exact `--manifest-path crates/qa-supervisor/Cargo.toml` form (receipts: qa/07-qa-report-w2.md §5/§6,
fresh compile of the real tree, revision 3a1914f11). QA Changes-requested carries zero product
blockers. Re-verified this rung: `cargo check --workspace --all-targets` → exit 0 (`Finished dev
profile`). WO-supervisor-rs (C-1, C-2; AC-8..AC-14): **implemented**, delivered revision green.