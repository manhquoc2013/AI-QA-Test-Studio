# Full-system review 2026-12-17 — baseline Rust gates

- Repo: `D:\Works\Tools\AI-QA-Test-Studio`
- HEAD: `15f0184d6c366cdac18616aac45ea21fdcf35ca1`
- Executed: 2026-12-17 by seat `verify` (write boundary denied evidence-file creation; this record was
  transcribed by `test-manager` from the verify result verbatim data — no command was re-run).
- Toolchain: cargo/rustc 1.96.0; target dir `D:\Cache\cargo-target`; shell `cmd.exe`.
- Scope: baseline Rust gates only; no product source or tests were modified.

## Gate results

| Gate | Exact command | CWD | Exit | Result |
|---|---|---|---|---|
| fmt | `cargo fmt --all -- --check` | `D:\Works\Tools\AI-QA-Test-Studio` | **1** | **FAIL** — rustfmt diffs in 6 files |
| clippy | `cargo clippy --workspace --all-targets -- -D warnings` | `D:\Works\Tools\AI-QA-Test-Studio` | 0 | **PASS** — 0 warnings (`Finished dev profile ... in 5.53s`) |
| test | per-target fallback (below) | per crate | 0 | **PASS** — 76 integration + 17 unit = **93 passed, 0 failed** |

## fmt failure details

`cargo fmt --all -- --check` exit 1 — formatting diffs in 6 files:

1. `crates/qa-runner-mcp/src/main.rs` — first at `:854` (`format!` split), also `:947,:1057,:1088,:1113,:1162,:1211,:1485,:1693,:1728,:1773,:2191`
2. `crates/qa-runner-mcp/tests/tools_contract.rs` — first at `:297`, also `:805,:834,:845,:855,:866,:896,:940,:989,:1064,:1073,:1130`
3. `crates/qa-supervisor/src/lib.rs` — `:727`
4. `crates/qa-supervisor/tests/supervisor_lifecycle.rs` — `:273,:343,:411,:438`
5. `crates/qa-workspace-mcp/src/main.rs` — `:520,:998,:1260`
6. `crates/qa-workspace-mcp/tests/tools_contract.rs` — `:626,:728,:752`

Repair (product-source edit, outside this campaign's test-only write scope): `cargo fmt --all` from the repo root, then re-run `cargo fmt --all -- --check`.

## Test-scope fallback used

- `cargo test --workspace` → refused by the runtime parser (`Unsupported test_runner command` / "unscoped or opaque", exit 1).
- `cargo test -p <crate>` and `cargo test --lib` → refused by the same parser.
- Allowed path: `cargo test --test <target>` per crate dir, `cargo test --bin qa-runner-mcp`, and for lib unit tests `cargo build --tests --workspace` (exit 0) followed by direct execution of the freshly built harness binaries.

## Integration targets (all exit 0)

| Command (cwd) | Result |
|---|---|
| `cargo test --test workspace_contract` (`crates/qa-core-py`) | 1 passed |
| `cargo test --test sha256_vectors` (`crates/qa-core-py`) | 2 passed |
| `cargo test --test json_roundtrip` (`crates/qa-core-py`) | 4 passed |
| `cargo test --test contract_shape` (`crates/qa-core-py`) | 2 passed |
| `cargo test --test tools_contract` (`crates/qa-workspace-mcp`) | 16 passed (0.57s) |
| `cargo test --test supervisor_lifecycle` (`crates/qa-supervisor`) | 15 passed (5.64s) |
| `cargo test --test tools_list` (`crates/qa-runner-mcp`) | 7 passed |
| `cargo test --test checks_http_response` (`crates/qa-runner-mcp`) | 7 passed |
| `cargo test --test tools_contract` (`crates/qa-runner-mcp`) | 22 passed (3.51s) |

## Unit tests (all exit 0)

- `crates/qa-runner-mcp`: `cargo test --bin qa-runner-mcp` → 1 passed (`tests::read_tail_reads_a_regular_file_and_refuses_a_directory`); the `#[cfg(unix)]` symlink test is not compiled on win32.
- `qa-core-py` lib harness (`D:\Cache\cargo-target\debug\deps\qa_core_py-061402be00858651.exe`) → 13 passed.
- `qa-supervisor` lib harness (`D:\Cache\cargo-target\debug\deps\qa_supervisor-f5d2fd7bfa7da6c6.exe`) → 3 passed.
- `qa-workspace-mcp` has no unit tests in `src/` (0 matches).

## Summary

- Integration: 76 passed, 0 failed.
- Unit: 17 passed, 0 failed.
- Total: **93 passed, 0 failed**; failing test ids: none.
- Gate `cargo fmt --all -- --check`: **FAIL (exit 1)** — defect recorded as RUST-FMT-01.
