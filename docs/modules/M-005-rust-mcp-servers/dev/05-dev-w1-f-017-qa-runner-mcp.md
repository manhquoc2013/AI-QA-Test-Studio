# WO-F017-runner — qa-runner-mcp (bin)
## Work orders delivered
- WO-F017-runner → `implemented` (dev-owned files); `tests/tools_contract.rs` = C-020 acceptance case → write denied (QA-owned); per dispatch: continue, QA wave 2 authors.
## Files changed
- `crates/qa-runner-mcp/Cargo.toml` (bin, edition 2021, zero external deps, path-dep qa-core-py); `crates/qa-runner-mcp/src/main.rs` (stdio JSON-RPC 2.0; run_tests literal-argv + monitor-thread timeout → Windows `taskkill /PID <pid> /T /F` via `%SystemRoot%` → child.kill(); tails ≤64 KiB; counts parse; collect_evidence registry lookup + charset/canonical confinement).
## Tests run
- `cargo check --manifest-path crates/qa-runner-mcp/Cargo.toml` (once, per dispatch) → exit 101; last stderr line verbatim: `  either src/lib.rs, src/main.rs, a [lib] section, or [[bin]] section must be present` — sibling qa-workspace-mcp has Cargo.toml but no src/main.rs (F-018 mid-write); expected, not this crate's defect.
- Isolated typecheck (session-scratch workspace, #[path]-includes of REAL bytes of both crates): `cargo check` → exit 0 (Build succeeded, 302 ms) — main.rs typechecks against the real qa-core-py API; invariants: std-only, no panics, alive-after-error.
- tools_contract.rs (AC-7, AC-9..AC-16 oracle) not authored/run here — C-020 denial; QA wave 2.
## Response shapes — contract QA wave 2 compiles against
- Frame: one request/line; response ONE escaped line; stderr=logs; stdin EOF → exit; cap 1 MiB. `initialize` → `{serverInfo:{name:"qa-runner-mcp",version:"0.1.0"}}`; `tools/list` → `{tools:[{name,description,input_schema}]}` = exactly `[run_tests, collect_evidence]`, metadata read from ipc.schema.json (CARGO_MANIFEST_DIR-relative); `tools/call` `{name,arguments}` → `{content:<tool object>, is_error:bool}`.
- `run_tests` → `{timed_out, duration_ms, stdout_tail, stderr_tail, evidence_dir, exit_code?(absent on timeout), passed?, failed?}`; spawn failure → `{content:{error:..}, is_error:true}`. `collect_evidence` → `{run_id, artifact_paths:[absolute]}`; unknown run_id / no artifacts → error content.
- Errors: -32700 parse · -32600 invalid request · -32601 unknown method/tool · -32602 params · -32603 schema unavailable; alive after every error; batch arrays rejected, never dispatched.
## Data and contract changes
- `none` persisted; registry run_id→evidence_dir in-memory (DR-3). Evidence root: `AI_QA_EVIDENCE_ROOT` else app-data default (DR-1). Ids `[A-Za-z0-9._-]{1,64}`, `.`/`..` refused, symlink components refused, canonical prefix-check before mkdir/list (TM-7). Rollback = revert wave files.
## Method
- Design-plan DR-1/3/6, TM-3/4/7; timeout = monitor thread + main poll try_wait (reaps, no zombie). `SIMPLIFICATION:` non-Windows = direct-child kill only (Q-05/GĐ4 seam); tree verification = taskkill exit status (TM-4).
## Open risks
- tools_contract.rs (C-020) unwritten; denial verbatim: "Denied resource(s): `crates/qa-runner-mcp/tests/tools_contract.rs`" · "This path is a DECLARED ACCEPTANCE CASE — listed in `docs/modules/M-005-rust-mcp-servers/qa/acceptance-map.json` … C-020/INC-006 denies it to every PRODUCER seat". Owner: engineering-qa-engineer (wave 2).
- Dispatch note read tools/list as "6 tool names"; AC-9/SC-6/design:25/QA-report:24 pin exactly `[run_tests, collect_evidence]` — implemented 2 (oracle wins). Owner: engineering-qa-engineer-wave-2.
- Workspace gate pending F-018 src/main.rs. Owner: pmo-software-project-manager. · AC-13 live tree-kill probes need real Windows children — QA wave 2.
