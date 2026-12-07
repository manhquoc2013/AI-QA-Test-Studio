---
feature-id: M-005
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-07
---
# QA wave-2 — M-005 rust-mcp-servers

## What ran
1. `cargo check --workspace --all-targets` → exit 0 (last line: `    Finished `dev` profile [unoptimized + debuginfo] target(s) in 1.02s`)
2. `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test workspace_contract` → exit 0 (last: `test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s`)
3. `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test json_roundtrip` → exit 0 (last: `test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s`)
4. `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test sha256_vectors` → exit 0 (last: `test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s`)
5. `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test contract_shape` → exit 0 (last: `test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s`)
6. `cargo test --manifest-path crates/qa-runner-mcp/Cargo.toml --test tools_contract` → exit 0 (last: `test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 30.18s`)
7. `cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract` → exit 0 (last: `test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.18s`)
8. `python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q` → exit 0 (last: `1 passed in 0.02s`)
9. `python -m pytest services/agent-orchestrator/tests/test_secret_masker.py services/agent-orchestrator/tests/test_storage.py services/agent-orchestrator/tests/test_ingestion.py services/agent-orchestrator/tests/test_sop_models.py -q` → exit 0 (last: `103 passed in 1.60s`) — matches the pinned Phase-1 expectation exactly
10. `python scripts/check_layers.py` → exit 0 (last: `check_layers: OK — 30 file(s) scanned, imports clean`)
11. `cargo fmt --all -- --check` → exit 1 (diffs across dev src + QA files). QA files reformatted via `rustfmt --edition 2021` (the 4 QA test files) → exit 0; dev-owned diffs remain.
12. `cargo clippy --workspace --all-targets -- -D warnings` → exit 101; after fixing the one QA-file lint, re-run → exit 101 (last line: `error: could not compile `qa-runner-mcp` (bin "qa-runner-mcp" test) due to 1 previous error`)

## Acceptance map
`qa/acceptance-map.json` — 23 entries. Executed counts (runner output): cargo tests 24 passed (1+3+2+2+9+7); pytest 104 passed (1+103). AC-1 now maps to `crates/qa-core-py/tests/workspace_contract.rs`::`cargo_check_workspace_all_targets_exit_0` (pins members/resolver/edition/no-external-dep; exit-0 half = item-1 gate receipt). Every AC-1..AC-23 has execution evidence; zero skipped/ignored/filtered in every run.

## Runtime proof
Both tools_contract suites boot the compiled binaries (`CARGO_BIN_EXE_qa-runner-mcp`, `CARGO_BIN_EXE_qa-workspace-mcp`) over real stdio, incl. a live Windows tree-kill (AC-13: `cmd` batch → `python` grandchild with unique command-line marker; post-timeout `Get-CimInstance` probe found zero orphans).

## tools/list decision — confirmed
Exactly `[run_tests, collect_evidence]` (2 tools), asserted against the live binary by AC-7 (`tools_list_names_and_descriptions_match_schema`) and AC-9 (`initialize_and_tools_list_match_schema`), both green: names + descriptions + input_schema equal `contracts/ipc.schema.json`. The 6-tool dispatch note is contradicted by the pinned oracle (AC-9/SC-6/design:25) — 2 tools wins.

## Failures
- QA-test defects (this seat, fixed, re-run green): `CARGO_BIN_EXE_*` env!→std::env::var (hyphen-preserved name); `format!` brace collision; stderr log inside root; clippy needless_borrow; AC-1 map entry named a nonexistent test (now authored).
- Dev-source defects (reported, NOT edited — owner `engineering-backend-developer`, all cosmetic, non-AC): clippy `needless_lifetimes` at `crates/qa-core-py/tests/contract_shape.rs:24`; clippy `single_match` at `crates/qa-runner-mcp/src/main.rs:1015`; `cargo fmt` diffs in dev src.
- Environment: none.

## Gaps
None. Every in-scope criterion (AC-1..AC-23) has direct, current execution evidence; each authored case names the input that turns it red (pinned vectors, pinned error variants, pinned error codes -32601/-32602, pinned counts 3/1, exact checksum mismatch, junction escape).
