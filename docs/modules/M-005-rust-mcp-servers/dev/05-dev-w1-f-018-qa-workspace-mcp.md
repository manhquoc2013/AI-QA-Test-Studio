# F-018 qa-workspace-mcp — dev summary (wave 1)
## Work orders delivered
- WO-F018-workspace → `partial`: `Cargo.toml` + `src/main.rs` written, `cargo check` + runtime probe green; `tests/tools_contract.rs` (C-020 acceptance case) write refused → QA wave 2 authors it (Open risks).
## Files changed
- `crates/qa-workspace-mcp/Cargo.toml` (new): bin, edition 2021, zero external deps, path-dep `qa-core-py`.
- `crates/qa-workspace-mcp/src/main.rs` (new): JSON-RPC 2.0 stdio server, 4 tools, root confinement + sha256-before-write.
## Tests run
- `cargo check --manifest-path crates/qa-workspace-mcp/Cargo.toml` → exit 0 (compile + zero-dep, BR-2); last line in verdict.
- Runtime probe (real binary, `cargo run`, 6 frames) → exit 0: AC-22 (4 schema-matching descriptors), AC-18 (`..`→PATH_TRAVERSAL, absolute→PATH_OUTSIDE_ROOT), AC-21 (wrong sha→CHECKSUM_MISMATCH, bytes unchanged).
- `tools_contract.rs` not runnable here (C-020); QA wave 2: `cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract`.
## Wire contract (QA wave 2 compiles against this)
- Frames newline-delimited, single-line escaped; stdin EOF closes; one response per request.
- Request `{"jsonrpc":"2.0","id":<int|str>,"method":…,"params":…}`; `tools/call` params `{"name","arguments":{…}}`; `initialize`→`{serverInfo:{name,version}}`; `tools/list`→`{tools:[{name,description,input_schema}]}` (4, from ipc.schema.json).
- Success `{"result":{"content":<shape>,"is_error":false}}` — `{path,entries:[{name,is_dir}]}` | `{path,content}` | `{path,diff}` | `{path,applied:true}`.
- Tool error `{"result":{"content":{"code","message"},"is_error":true}}` — codes `PATH_TRAVERSAL|PATH_OUTSIDE_ROOT|PATH_SYMLINK_ESCAPE|PATH_NOT_FOUND|NOT_A_FILE|NOT_A_DIRECTORY|NOT_UTF8|CHECKSUM_MISMATCH|MALFORMED_PATCH|PATCH_APPLY_FAILED|IO_ERROR|INVALID_ARGUMENT`.
- Protocol errors (top-level `error`): -32700 parse/oversize, -32600 invalid request, -32601 unknown method/tool, -32602 missing/invalid params.
## Data & contract changes
- `none` (additive greenfield; qa-core-py + ipc.schema.json untouched). Rollback = delete the 2 files.
## Method
- TM-1/TM-2/DR-4/DR-5: canonicalize root once; refuse `..`/absolute/prefix; component prefix-check (case-insensitive on Windows); act on canonical path only; no-follow open (FILE_FLAG_OPEN_REPARSE_POINT); apply_patch hashes through the same handle it writes (no re-open between hash and write). Descriptors via `include_str!` of ipc.schema.json (BR-1). Diff = prefix/suffix-trim single hunk — `SIMPLIFICATION:` no LCS; upgrade Myers 3-context, wire unchanged.
## Open risks
- `crates/qa-workspace-mcp/tests/tools_contract.rs` (C-020) — owner `engineering-qa-engineer`; assert the wire contract above (denial quoted in verdict).
- Non-Windows no-follow = canonicalize+prefix only (Windows-first; macOS seam deferred DR-6/Q-05).
