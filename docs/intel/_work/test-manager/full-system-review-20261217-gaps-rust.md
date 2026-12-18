# Full-system review 2026-12-17 — Rust coverage-gap analysis

- Repo: `D:\Works\Tools\AI-QA-Test-Studio`; scope `crates/qa-core-py`, `qa-supervisor`, `qa-runner-mcp`, `qa-workspace-mcp`.
- Baseline (at `15f0184d6`): clippy pass, 93 tests pass, `cargo fmt --all -- --check` FAIL (RUST-FMT-01).
- Read-only analysis; no source or test file modified.

## A. Missing high-value tests (prioritised)

| Id | Target file | Scenario | Source |
|---|---|---|---|
| J-1 | `crates/qa-core-py/tests/json_edge_cases.rs` | JSON escape forms (`\" \\ \/ \b \f \n \r \t`, `\u0000`, `\u001f`, uppercase hex, surrogate pairs), raw control byte 0x01 rejected, truncated/lone surrogates rejected without panic | `json.rs:306`, `:353`, `:536` |
| J-2 | same | duplicate keys: `{"method":"initialize","method":"tools/call"}` first-wins in Rust `field()` vs Python last-wins `json.loads` (pin or reject) | `json.rs:231`, `lib.rs:335` |
| J-3 | same | depth boundary 64 ok / 65 `DepthExceeded`; number grammar `00`, `01`, `+1`, `.5`, `1.`, `1e`, `1e+`, `1e999`, `-0`, i64 overflow -> Float; empty/whitespace/trailing commas error | `json.rs:15`, `:231`, `:277`, `:392` |
| J-4 | `crates/qa-core-py/tests/json_roundtrip.rs` | JSON-RPC id edges: float id / `9007199254740993` -> Err(BadId), null id -> `RequestId::Null`, notification parse, array params | `lib.rs:309`, `:202`, `:178` |
| J-5 | `crates/qa-core-py/tests/sha256_vectors.rs` | pinned vectors at 55/56/63/64/65/119/120/128 bytes and NIST 1M x 'a' | `sha256.rs:26`, `:153` |
| J-6 | `crates/qa-supervisor/tests/supervisor_lifecycle.rs` | concurrent `stop()` from two threads: one Killed, one AlreadyExited, tracked_len 0, no panic | `lib.rs:251`, `:284` |
| J-7 | same | spawn failure registers nothing, does not consume a slot, next spawn works | `lib.rs:199`, `:197-198` |
| J-8 | same | `wait_timeout` + `stop_all` race, `wait_timeout` unknown id -> NotFound | `lib.rs:315-368`, `:284-306` |
| J-9 | same | natural-exit drop, `Timeout` sub-ms and `u64::MAX` ms boundary | `lib.rs:50-56`, `:423-483`, `:491-507` |
| J-10 | `crates/qa-runner-mcp/tests/tools_contract.rs` | HTTP check deadline against silent listener; malformed HTTP (conflicting Content-Length, bad chunk terminator, `+3` chunk size, garbage response) -> FAIL, never PASS/panic | `main.rs:961-1037`, `:1039-1197`, `:1199-1315` |
| J-11 | same | `http://localhost:<port>` against IPv4-only listener (client only uses `addrs[0]`) | `main.rs:1207-1217` |
| J-12 | same | oversize frame (>1 MiB) -> -32700 parse error, stream recovers on next valid frame; exact 1 MiB handled deterministically | `main.rs:214-250`, `:110-117` |
| J-13 | same | `run_tests` stderr capture collision leaves `stdout.log` behind so retry fails; pre-spawn setup failure should clean up | `main.rs:645-666`, `:700-710` |
| J-14 | same | `collect_evidence` after evidence dir removed -> typed error; `parse_counts` last occurrence / word boundaries (`x10 passed`, `failedok`) | `main.rs:1528-1535`, `:1961-2011` |
| J-15 | `crates/qa-workspace-mcp/tests/tools_contract.rs` | typed tool errors: NOT_A_FILE, NOT_A_DIRECTORY, NOT_UTF8, INVALID_ARGUMENT, unknown tool -32601, missing arg -32602, malformed JSON -32700 | `main.rs:633-714`, `:429-489`, `:1105-1115` |
| J-16 | same | standard unified diff insertion (`@@ -1,0 +2,1 @@`) needs zero-length adjustment; empty-file insertion should be accepted | `main.rs:1352`, `:1429`, `:1176-1181` |
| J-17 | same | truncated hunk accepted via synthetic trailing empty line; overlapping hunks / wrong counts / out-of-range leave file unchanged | `main.rs:1227`, `:1246-1250`, `:1312-1325`, `:1428-1442` |
| J-18 | same | `preview_diff` identical content -> empty diff; missing file -> PATH_NOT_FOUND; in-root symlink refused `PATH_SYMLINK_ESCAPE` | `main.rs:887-895`, `:1148-1151`, `:671-690`, `:764-816` |
| J-19 | `crates/qa-runner-mcp/tests/checks_http_response.rs` | JSON pointer `~0`/`~1` escapes and invalid `~2`, missing leading `/`, root `""`; semantic equality key-order and duplicate keys | `main.rs:1410-1503`, `:1493-1499` |

## B. Suspected product bugs (code reading; verify by test)

- **B-1 [Medium]** standard unified-diff insertion mis-applied / empty-file insertion rejected —
  `crates/qa-workspace-mcp/src/main.rs:1352`, `:1429`, `:1176-1181`.
- **B-2 [Medium]** truncated hunk accepted via synthetic trailing empty line — `main.rs:1227`, `:1246-1250`, `:1312-1325`.
- **B-3 [Medium]** duplicate JSON keys differ Rust (first wins) vs Python (last wins) — `crates/qa-core-py/src/json.rs:231`, `lib.rs:335`.
- **B-4 [Low-Medium]** `run_tests` leaves `stdout.log` when `stderr.log` capture creation fails — `crates/qa-runner-mcp/src/main.rs:645-666`, `:700-710`.
- **B-5 [Medium]** HTTP check connects only `addrs[0]` — `main.rs:1207-1217`.
- **B-6 [Low]** `json_semantic_eq` duplicate-key false PASS — `main.rs:1493-1499`.
- **B-7 [Low]** `parse_counts` lacks word boundaries (`x10 passed`, `failedok`) — `main.rs:1972-1994`.
- **B-8 [Low]** `McpResponse` can serialize with neither result nor error — `crates/qa-core-py/src/lib.rs:282-297`.
- **B-9 [Low]** `wait_timeout` TimedOut race after kill `AlreadyExited` discarded — `crates/qa-supervisor/src/lib.rs:356-360`.
- **B-10 [Info]** `decode_chunked` accepts `+`/whitespace chunk sizes — `crates/qa-runner-mcp/src/main.rs:1009-1017`.

## C. Existing coverage already strong (do not duplicate)

MCP framing CRLF/EOF/UTF-8 on both servers; workspace traversal/absolute/symlink escape outside root,
atomic patch replace, CRLF preservation, size caps, multi-file refusal, double-dash lines; runner schema
parity, unknown tool/method, -32602, timeout tree kill, run_id reuse, evidence symlink refusal, pointer
array tokens and >2^53 equality; supervisor spawn/stop, tree-kill, stop_all idempotence, drop no-orphan,
cloned handles, stop-on-exited no-op, wait_timeout vs stop non-blocking, spawn-timeout bound, healthcheck.
