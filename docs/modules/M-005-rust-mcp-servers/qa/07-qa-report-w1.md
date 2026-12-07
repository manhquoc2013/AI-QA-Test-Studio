---
feature-id: M-005
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 1
last-updated: 2026-12-07
---
# QA Wave-1 Report — M-005 acceptance oracle
## What ran (this session, HEAD c2750df16)
1. cargo check --workspace --all-targets → exit 0 (last: `Finished `dev` profile [unoptimized + debuginfo] target(s) in 1.31s`)
2. cargo test --manifest-path crates/qa-core-py/Cargo.toml --test json_roundtrip → exit 0 (`test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s`)
3. cargo test --manifest-path crates/qa-core-py/Cargo.toml --test sha256_vectors → exit 0 (`test result: ok. 2 passed; 0 failed; ... finished in 0.01s`)
4. cargo test --manifest-path crates/qa-runner-mcp/Cargo.toml --test tools_contract → exit 0 (`test result: ok. 9 passed; 0 failed; ... finished in 30.18s` — includes the live Windows tree-kill AC-13)
5. cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract → exit 0 (`test result: ok. 7 passed; 0 failed; ... finished in 0.23s` — includes the junction symlink-escape AC-18)
6. pytest services/agent-orchestrator/tests/test_ipc_contract.py -q → exit 0 (`1 passed in 0.05s`; receipt run_call_05_qrRwY8ErYwLD3idXrNlk2440)
Executed counts quoted from runner output: 21 Rust passed + 1 pytest passed; 0 failed; 0 skipped/ignored/filtered across all six.
## Acceptance map
- qa/acceptance-map.json — 23 entries (recomputed at write time), every AC-1..AC-23 → exact probe; wave-2-owned SSOT: AC-1 maps to crates/qa-core-py/tests/workspace_contract.rs (authored, green), AC-8's file exists, AC-2..AC-23 carry due_stage engineering-qa-engineer-wave-2 (proof delivered — see qa/07-qa-report-w2.md). Consistent with the amended design plan and re-signed threat model TM-1..TM-7.
- SC coverage via AC unions: SC-2→AC-2,3 · SC-3→AC-4,5 · SC-7→AC-10,11 · SC-8→AC-12,16 · SC-10→AC-14,15 · SC-13→AC-19,22 · SC-14→AC-20,21,23 · SC-15→AC-7,8,9,22; the rest 1:1.
## Per-criterion probes (G2..G6 = the intake gate commands above)
- AC-1: `cargo check --workspace --all-targets` → exit 0; offline sandbox ⇒ zero external deps (BR-2 std-only); workspace_contract test pins members/resolver/edition/no-external-dep.
- AC-2 (G2, json_roundtrip_preserves_values_and_escapes): serialize escapes `"`→`\"`, `\`→`\\`, `\n`, `\t`; parse(serialize(v))==v for quote/backslash/newline/tab/non-ASCII.
- AC-3 (G2, json_malformed_inputs_error_never_panic): unterminated string, trailing garbage, invalid escape `\x`, `\u` non-hex → parse Err, never panic/partial; +TM-5: 10k-deep array and >1 MiB frame → Err, next request answered.
- AC-4 (G3, sha256_empty_and_abc_pinned_vectors): sha256(b"")==e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855; sha256(b"abc")==ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad.
- AC-5 (G3, sha256_nist_two_block_vector): sha256(b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq")==248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1.
- AC-6 (G2, mcp_request_roundtrip_and_bad_jsonrpc_rejected): McpRequest{jsonrpc,id,method,params} round-trips exactly; jsonrpc≠"2.0" or missing id/method → parse Err; McpResponse echoes id, result XOR error.
- AC-7 (G4+G5+G6): constants == schema's 6 tools exact-set equality; both servers' tools/list names+descriptions == constants == schema (TM-6) — green against the live binaries (2-tool runner decision confirmed in wave 2).
- AC-8 (G6, test_ipc_schema_asserts_six_tools_and_required_params): required == {run_tests:{command,timeout_sec}, collect_evidence:{run_id}, list_files:{}, read_file:{path}, preview_diff:{path,new_content}, apply_patch:{path,patch,expected_sha256}} — exact equality (TM-6).
- AC-9 (G4, initialize_and_tools_list_match_schema): initialize → matching id + serverInfo{name,version} non-empty; tools/list == exactly [run_tests, collect_evidence], descriptions == schema.
- AC-10 (G4, unknown_method_and_unknown_tool_return_32601_and_server_stays_alive): unknown method/tool → error.code==-32601; batch array → error, never dispatch (TM-5); server alive after.
- AC-11 (G4, run_tests_invalid_params_return_32602_and_server_stays_alive): missing command / non-integer timeout_sec → -32602; +TM-3 timeout cap, +TM-6 any tool's missing required param → -32602; alive.
- AC-12 (G4, run_tests_reports_exit_code_counts_tails_and_evidence_dir): child prints "3 passed, 1 failed" + stderr tail, exit 1 → {timed_out:false, exit_code:1, stdout_tail ⊃ "3 passed, 1 failed", duration_ms≥0, passed==3, failed==1, evidence_dir inside AI_QA_EVIDENCE_ROOT}; +TM-3 literal argv no shell; +TM-7 project_id="../../x" → error.
- AC-13 (G4, run_tests_timeout_kills_process_tree_with_zero_orphans): blocking command + attached heartbeat descendants, timeout_sec=1 → {timed_out:true, no exit_code, duration_ms≥1000}; 0 survivors; taskkill /PID <pid> /T /F via %SystemRoot%\System32\taskkill.exe; +TM-4 50 timeouts → no zombies.
- AC-14 (G4, collect_evidence_returns_artifact_paths_and_errors_on_unknown_run_id): → {run_id, artifact_paths inside root}; unknown run_id → error; +TM-7 run_id="..\.." → error, nothing listed outside.
- AC-15 (G4, run_tests_without_count_pattern_omits_counts): no "N passed, M failed" → passed/failed ABSENT, raw tail preserved.
- AC-16 (G4, run_tests_unspawnable_command_reports_failure_and_stays_alive): nonexistent binary → error result; next request answered.
- AC-17 (G5, list_files_and_read_file_return_content_and_missing_path_errors): list_files{} → entries [{name,is_dir}] ⊃ file+dir; read_file → {path,content}; nonexistent → error; alive.
- AC-18 (G5, traversal_absolute_and_symlink_escapes_are_refused): "../", absolute-outside, symlink/junction→outside → error; outside bytes unchanged; +TM-1 swapped-after-check refused (no-follow), 0 outside-root I/O.
- AC-19 (G5, preview_diff_returns_unified_diff_without_changing_bytes): diff ⊃ "-old" AND "+new"; bytes unchanged.
- AC-20 (G5, apply_patch_applies_when_checksum_matches): sha256 match → {applied:true}; read_file shows new content.
- AC-21 (G5, apply_patch_refuses_on_checksum_mismatch_and_bytes_unchanged): mismatch → error naming "checksum"; bytes unchanged; +TM-2 same-handle hash-and-write, full 32-byte compare.
- AC-22 (G5, tools_list_returns_exactly_four_schema_matching_tools): == exactly [list_files, read_file, preview_diff, apply_patch], descriptions == schema.
- AC-23 (G5, apply_patch_malformed_patch_errors_file_unchanged_server_alive): truncated hunk / invalid header → error; bytes unchanged; next request answered.
## Gate battery (intake verification_commands verbatim + Phase-1 regression — all executed green, receipts above and in 07-qa-report-w2.md)
- cargo check --workspace --all-targets · cargo test --manifest-path crates/qa-core-py/Cargo.toml --test json_roundtrip · cargo test --manifest-path crates/qa-core-py/Cargo.toml --test sha256_vectors · cargo test --manifest-path crates/qa-runner-mcp/Cargo.toml --test tools_contract · cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract · python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q
- Phase-1 regression: python -m pytest services/agent-orchestrator/tests/test_secret_masker.py services/agent-orchestrator/tests/test_storage.py services/agent-orchestrator/tests/test_ingestion.py services/agent-orchestrator/tests/test_sop_models.py -q → "103 passed" (wave-2 receipt: `103 passed in 1.60s`) · python scripts/check_layers.py → exit 0 (`check_layers: OK`)
## Failures
- None this session: all six gate commands green, 0 failed, 0 skipped.
## Gaps
- None: every AC/SC has an exact probe with execution evidence. Deferred by design: perf NFRs (engineering-business-analyst), macOS tree-kill (Q-05/GĐ4), detached-grandchild /T scope (TM-4 note).
## Verdict
Pass — wave-1 oracle authored and executed green; pipeline halt on this stage is liftable.
