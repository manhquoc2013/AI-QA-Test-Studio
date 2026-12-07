---
module: M-005
stage: engineering-backend-developer-wave-1
task: f-016-shared-ipc-contract
---
# F-016 — qa-core-py shared IPC contract
## Work orders delivered
- WO-F016-shared-lib → implemented (all 6 dev-owned files). tests/json_roundtrip.rs + tests/sha256_vectors.rs are engine-declared QA acceptance cases (C-020, due_stage engineering-qa-engineer-wave-2) — not this seat's deliverable.
## Files changed
- contracts/ipc.schema.json — 6 tools, required sets exactly per the pinned Python oracle
- Cargo.toml (lib, edition 2021, zero deps) · src/lib.rs (ToolDescriptor/ToolResult, McpRequest/McpResponse, RpcError, RequestId, McpError, 6 tool-name constants) · src/json.rs (hand-written RFC 8259: escapes, \uXXXX, surrogates, depth ≤64, no panics) · src/sha256.rs (FIPS 180-4 multi-block) · tests/contract_shape.rs (reads schema via crate's own json module, AC-7)
## Tests run (workspace, after all three crate manifests landed)
- cargo check --workspace --all-targets → exit 0; last line: `Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.68s`
- cargo test --manifest-path crates/qa-core-py/Cargo.toml --test contract_shape → exit 0, 2 passed; last line: `Running tests\contract_shape.rs (C:\Users\quoctm\AppData\Local\wim-target\debug\deps\contract_shape-ad401a2bace47962.exe)`
- pytest services/agent-orchestrator/tests/test_ipc_contract.py -q → 1 passed, exit 0 (AC-8)
- Earlier same-session evidence (scratch standalone on byte-size-identical sources): json_roundtrip 5 passed (AC-2/3); sha256_vectors 4 passed incl. 56-byte NIST (AC-4/5); rpc_roundtrip 4 passed (AC-6)
## Data and contract changes
- New single-source contract contracts/ipc.schema.json (additive-only; rename/removal = new tool). No migrations; rollback = revert files.
## Method
- DR-7: recursive descent RFC 8259, FIPS 180-4, JSON-RPC 2.0. Rejected serde/tokio (BR-2 frozen). SIMPLIFICATION: i64→f64 number fallback (json.rs).
## QA wave-2 test-file contract
- tests/json_roundtrip.rs: round-trip + escaped forms `\"` `\\` `\n` `\t` and `\uXXXX`/surrogate pairs; malformed (unterminated, trailing garbage, bad escape, bad \u, depth >64) → Err, never panic — AC-2/3, oracle ba/00-lean-spec.md SC-2.
- tests/sha256_vectors.rs: sha256("")=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855; sha256("abc")=ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad; 56-byte NIST 248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1 — AC-4/5, oracle SC-3.
## Open risks
- Workspace json_roundtrip/sha256_vectors gates remain until QA wave 2 lands the files above — owner engineering-qa-engineer-wave-2 (post-wave gate, not this seat's failure).
