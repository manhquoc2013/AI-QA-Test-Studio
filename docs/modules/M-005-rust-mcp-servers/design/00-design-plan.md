---
module: M-005
stage: engineering-solution-designer
---
# Design Plan — M-005 Rust MCP Servers & IPC Contract

## Decision record
- DR-1 Evidence root: Q-07 wins over D-12 (AGENTS.md:5 defers to spec; §13:564 appendix wins). Default `<app_data_dir>/evidence/<project_id>/<run_id>/<case_id>/` (spec:574); app_data_dir = `%APPDATA%\ai-qa-test-studio` / `~/Library/Application Support/ai-qa-test-studio`. Rejected: D-12 as default (Q-07 override only). Reversal: §13 change. Method: platform app-data-dir convention.
- DR-2 Patch flow: `preview_diff{path,new_content}` generates the diff; `apply_patch{path,patch,expected_sha256}` applies. Rejected: patch dry-run (echo; §10.2 "tạo"). Reversal: M-006 needs patch→patch preview. Method: POSIX diff -u.
- DR-3 Run identity: run_tests optional `project_id/run_id/case_id`; path = root + supplied segments (absent omitted, run_id generated); session registry `run_id→evidence_dir` serves collect_evidence. Rejected: ids required (breaks AC-12); fs scan (traversal). Reversal: cross-session lookup. Method: in-memory registry.
- DR-4 Workspace root: env `QA_WORKSPACE_ROOT` at spawn, else cwd; fixed at startup. Rejected: per-call root param (re-targetable). Reversal: spawner can't set env. Method: spawn-time config seam.
- DR-5 apply_patch gate = optimistic concurrency: sha256(current bytes)==expected_sha256 else refuse; error names mismatch. Rejected: file locking (not std-only; misses out-of-process edits). Reversal: hashless mutating tool. Method: content-hash compare-and-write.
- DR-6 Timeout: poll `try_wait()`; on deadline `taskkill /PID <pid> /T /F` (AC-13); kill isolated in one fn = macOS seam (Q-05→GĐ4). Rejected: Job Objects (not std-only). Method: polling + tree kill, monotonic Instant.
- DR-7 Zero deps, hand-written JSON/SHA-256/JSON-RPC: frozen (BR-2); serde/tokio/rmcp excluded. Reversal: task-brief change. Methods: recursive descent/RFC 8259; FIPS 180-4; JSON-RPC 2.0 table.

## Quality-attribute scenarios
- NFR-1 containment: 1000 adversarial paths (`..`, outside-root, symlink) → 1000 refusals, 0 outside-root I/O. Oracle: workspace tools_contract (AC-18).
- NFR-1 integrity: stale expected_sha256 apply_patch → refused, bytes unchanged. Oracle: workspace tools_contract (AC-21/23).
- NFR-2 orphans: blocking command with 2+ descendants past timeout_sec → tree killed, 0 survivors. Oracle: runner tools_contract (AC-13).

## Seams and contracts
- Greenfield: no root `Cargo.toml`, no `crates/` (verified); all below NEW. Deps: runner/workspace → qa-core-py path deps, zero external. Reused seam: `services/agent-orchestrator/tests/conftest.py:8`.
- stdio: newline-delimited JSON-RPC 2.0 (no raw `\n` emitted); stderr=logs; exit on stdin EOF; alive after every error. `initialize`→`{serverInfo:{name,version}}`; `tools/list`→descriptors from qa-core-py constants; `tools/call{name,arguments}`. Responses echo id, result xor error. Errors -32700/-32600/-32601/-32602 (parse/invalid request/not found/params); no batches. Caps: frame ≤ ~1 MiB, depth ≤ ~64, no panics, single-line escaped responses.
- `ipc.schema.json` (F-016 single source; JSON Schema 2020-12 subset; later edits = contract authoring, additive only):
  run_tests: required `command`, `timeout_sec`(int>0); optional `args`, `cwd`, `project_id`, `run_id`, `case_id`. Result `{exit_code?:int, timed_out:bool, duration_ms, stdout_tail, stderr_tail, evidence_dir, passed?:int, failed?:int}`; spawn failure → error result; timeout → `timed_out:true`, no exit_code, `duration_ms ≥ timeout_sec×1000`; counts absent if no "N passed, M failed".
  collect_evidence: required `run_id` → `{run_id, artifact_paths:[absolute]}`; unknown/no artifacts → error result.
  list_files: optional `path`(default "") → `{entries:[{name,is_dir}]}`. read_file: required `path` → `{path,content}`. preview_diff: required `path`,`new_content` → `{path,diff}`. apply_patch: required `path`,`patch`,`expected_sha256` → `{path,applied:true}`; sha256 of current canonical-path bytes must equal expected_sha256 before write; mismatch/malformed → error naming cause, bytes unchanged.
- F-018 paths: root-relative only; absolute/`..`/empty → refusal; nonexistent → error result. Confinement: canonicalize → prefix-check vs canonicalized root → open the canonical path (no-follow, symlink escape caught, TOCTOU-safe).
- F-017 internals: spawn via `Command::new`, literal argv (no shell); cwd confined (canonicalized, must exist, inside `QA_WORKSPACE_ROOT` when set); bounded tails + timeout cap (constants); collect_evidence ids `[A-Za-z0-9._-]` + canonical prefix-check vs root.
- Evidence root (F-017): DR-1 default; override env `AI_QA_EVIDENCE_ROOT` (NEW) = seam for `projects.evidence_root_dir`; dirs created on demand.
- Schema load (tests): Rust tools_contract via CARGO_MANIFEST_DIR path; Python via PROJECT_DIR (conftest.py:8).
- Test layout + ownership: all 15 intake files dev-owned per triage write_parts; QA wave 1 owns only `qa/**` oracle (acceptance-map.json, 07-qa-report-w1.md). json_roundtrip (round-trip + malformed, AC-2/3/6); sha256_vectors (FIPS, AC-4/5); runner tools_contract (AC-9..16); workspace tools_contract (AC-17..23); test_ipc_contract.py (names + required params, AC-7/8) — exists as engine-granted QA draft; dev wave rewrites and finalizes it per #seams-and-contracts.
- Security: no auth (Q-04); re-checks confinement+checksum itself; no credentials; no new boundaries.

## Compatibility and rollback
- Additive only: all 15 triage files NEW; nothing to migrate. Schema evolution = additive params; rename/removal = new tool name. Rollback = revert wave files (evidence files are outputs, not schema). `projects.evidence_root_dir` consumption + Q-07 `.gitignore` → GĐ3, owner engineering-business-analyst.

## Work orders
Verify = targets of the triage's exact gates.
| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-F016-shared-lib | engineering-backend-developer-wave-1 | `Cargo.toml`, `crates/qa-core-py/{Cargo.toml,contracts/ipc.schema.json,src/{json.rs,sha256.rs,lib.rs},tests/{json_roundtrip.rs,sha256_vectors.rs}}`, `services/agent-orchestrator/tests/test_ipc_contract.py` | #seams-and-contracts; schema verbatim — later edits = contract authoring; parser caps, no panics; test_ipc_contract.py = dev rewrite of existing QA draft | AC-1..AC-8 | `cargo check --workspace --all-targets`; qa-core-py `json_roundtrip`, `sha256_vectors`; `python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q` | 4 gates exit 0; zero deps; constants==schema tools |
| WO-F017-runner | engineering-backend-developer-wave-1 | `crates/qa-runner-mcp/{Cargo.toml,src/main.rs,tests/tools_contract.rs}` | #seams-and-contracts; no shell, cwd confined, resource caps, id charset+prefix checks | AC-9..AC-16 | qa-runner-mcp `tools_contract` | exit 0 incl. tree-kill, unknown method/tool, bad params |
| WO-F018-workspace | engineering-backend-developer-wave-1 | `crates/qa-workspace-mcp/{Cargo.toml,src/main.rs,tests/tools_contract.rs}` | #seams-and-contracts; no-follow open, sha256-before-write on canonical path | AC-17..AC-23 | qa-workspace-mcp `tools_contract` | exit 0 incl. traversal/symlink/mismatch cases |

## Acceptance mapping
- AC-1→root Cargo.toml→cargo check. AC-2/3→json.rs→json_roundtrip. AC-4/5→sha256.rs→sha256_vectors. AC-6→lib.rs McpRequest/McpResponse→json_roundtrip. AC-7→constants→tools_contract+pytest. AC-8→test_ipc_contract.py (dev rewrite)→pytest -q.
- AC-9..16→WO-F017 (DR-1/3/6)→runner tools_contract. AC-17..23→WO-F018 (DR-4/5)→workspace tools_contract.

## Risks & open decisions
- Perf NFRs unspecified — engineering-business-analyst.
- Required-params pinned (run_tests = command+timeout_sec per AC-11); QA wave 1's acceptance-map.json must match — engineering-qa-engineer-wave-1 (via PMO).
- Schema change control after initial transcription — pmo-software-project-manager.
- macOS tree-kill (Q-05) → GĐ4; seam isolated per DR-6 — engineering-solution-designer (GĐ4).
- Sandbox `cargo` may hang (AGENTS.md); re-route env if verify can't run — pmo-software-project-manager.
