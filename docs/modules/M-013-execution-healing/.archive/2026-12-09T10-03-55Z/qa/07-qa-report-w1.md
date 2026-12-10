# M-013 Execution & Healing — QA wave 1 report (acceptance oracle, authored red)

- **Stage:** `engineering-qa-engineer-wave-1`
- **Module:** M-013 `execution-healing` (risk L, 5 features)
- **Revision:** working tree of `65f58541eaa7/s-1468b6e3801b`, HEAD `chore(candidate): M-010 validation candidate (engineering-qa-engineer-wave-2)`. No commit made by this seat.
- **Source of truth:** `ba/00-lean-spec.md` (AC-29..AC-54, BR-1..BR-16) + the five `_features/*/feature-brief.md`.
- **Deliverables:** `qa/acceptance-map.json`, this report, 8 test files (7 pytest + 1 Rust).
- **Production source modified:** none — verified with `git status --porcelain=v1` (only new files under `tests/`, plus BA/designer doc edits owned by their seats).

## 1. What was authored

| File | Feature | AC coverage | Cases |
|---|---|---|---|
| `services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py` | F-052 | AC-29..AC-35 | 16 |
| `services/agent-orchestrator/tests/test/test_f053_verdict_rules.py` | F-053 | AC-36, AC-37 | 28 |
| `services/agent-orchestrator/tests/test/test_f053_frozen_oracle.py` | F-053 | AC-41 | 2 |
| `crates/qa-runner-mcp/tests/checks_http_response.rs` | F-053 | AC-38, AC-39, AC-40 | 7 |
| `services/agent-orchestrator/tests/test/test_f045_runner_healer.py` | F-045 | AC-42..AC-46 | 9 |
| `services/agent-orchestrator/tests/test/test_f046_analyzer.py` | F-046 | AC-47..AC-50 | 7 |
| `services/agent-orchestrator/tests/test/test_f047_evidence_v2.py` | F-047 | AC-51, AC-52, AC-54 | 7 |
| `services/agent-orchestrator/tests/test/test_f047_optimizer.py` | F-047 | AC-53 | 4 |

Every test name carries its AC id; `qa/acceptance-map.json` maps 26 criteria → 30 test entries.

## 2. Red-run receipts (commands exactly as executed)

All Python runs: workdir `services/agent-orchestrator`, `python 3.12.3 / pytest 9.2.0`. Pytest is invoked as the direct runner (`pytest <files>`), the form the harness accepts.

### R1 — `pytest tests/test/test_f053_verdict_rules.py` → **exit 2**

```
collected 0 items / 1 error
ERROR tests/test/test_f053_verdict_rules.py
E   ModuleNotFoundError: No module named 'app.campaigns'
============================== 1 error in 0.21s ===============================
```

### R2 — `pytest tests/test/test_f052_campaign_lifecycle.py tests/test/test_f045_runner_healer.py tests/test/test_f046_analyzer.py tests/test/test_f047_evidence_v2.py tests/test/test_f047_optimizer.py` → **exit 2**

```
collected 7 items / 4 errors
E   ModuleNotFoundError: No module named 'app.campaigns'        (test_f052_campaign_lifecycle.py:33)
E   ModuleNotFoundError: No module named 'app.agents.runner_healer'  (test_f045_runner_healer.py:36)
E   ModuleNotFoundError: No module named 'app.agents.analyzer'       (test_f046_analyzer.py:32)
E   ModuleNotFoundError: No module named 'app.agents.optimizer'      (test_f047_optimizer.py:20)
!!!!!!!!!!!!!!!!!!! Interrupted: 4 errors during collection !!!!!!!!!!!!!!!!!!!!
============================== 4 errors in 0.36s ===============================
```

pytest interrupts on collection errors, so `test_f047_evidence_v2.py` (whose module imports exist) was run separately in R3.

### R3 — `pytest tests/test/test_f047_evidence_v2.py` → **exit 1**, `6 failed, 1 passed`

```
tests\test\test_f047_evidence_v2.py F.FFFFF                              [100%]
E   AttributeError: 'EvidenceStore' object has no attribute 'verify_bundle'   (x4: AC-51, AC-54 x3)
E   AttributeError: 'EvidenceStore' object has no attribute 'render_report'   (x2: AC-52)
========================= 6 failed, 1 passed in 0.27s =========================
```

Red for the right reason: the v2 completeness check and the report renderer do not exist yet. The one green case (`test_ac51_manifest_on_disk_matches_the_verified_bundle`) exercises `EvidenceStore.record` as it ships today — an honest already-satisfied precondition, recorded as `note:` in §5.

### R4 — `pytest tests/test/test_f053_frozen_oracle.py` → **exit 1**, `1 failed, 1 passed`

First run (assertion drafted as `len(tools) == 3`; `ipc.schema.json` describes all **7** MCP tools):

```
E   AssertionError: the runner keeps exactly three tools; checks is an argument, not a tool
E   assert 7 == 3
```

Corrected to `len(tools) == 7` and re-run — now red at exactly the intended point:

```
E   AssertionError: run_tests.input_schema.properties.checks is missing
E   assert 'checks' in {'command': {...}, 'timeout_sec': {...}, 'args': {...}, 'cwd': {...}, ...}
========================= 1 failed, 1 passed in 0.12s =========================
```

The tool count (7) and `run_tests.required == ["command", "timeout_sec"]` both pass; only the additive `checks` property is missing — the AC-41 gap the dev must close. The companion test (`test_ac41_tools_contract_oracle_was_not_rewritten_...`) passes: `tools_contract.rs` is untouched and still asserts exactly three runner tools.

### R5 — `cargo test -p qa-runner-mcp --test checks_http_response` → **exit 101**, `1 passed; 6 failed`

```
test ac38_without_checks_the_response_carries_no_check_results_key ... ok
test ac38_one_http_check_yields_one_machine_result_with_status_and_detail ... FAILED
test ac38_wrong_json_pointer_value_is_a_fail_naming_the_pointer ... FAILED
test ac38_malformed_checks_is_invalid_params ... FAILED
test ac39_https_and_remote_hosts_are_unsupported ... FAILED
test ac39_redirect_is_not_followed ... FAILED
test ac40_query_string_is_not_echoed_in_the_result ... FAILED

---- ac38_malformed_checks_is_invalid_params ----
expected an error response, got Object([("jsonrpc", ...), ("result", Object([("content", Object([...
---- ac38_one_http_check_... ----
response missing check_results: Object([("timed_out", Bool(false)), ("duration_ms", ...), ("exit_code", Number(Int(0)))])
test result: FAILED. 1 passed; 6 failed; 0 ignored; 0 measured; 0 filtered out; finished in 30.24s
```

Red for the right reason: the binary compiles and the test harness works (real binary spawned, loopback `TcpListener` bound on `127.0.0.1:0`), but `run_tests` ignores `checks`, returns no `check_results`, and does not reject a malformed `checks` with `-32602`. The passing case is the AC-38 "absent key by default" guard, which is true by construction today.

## 3. Per-criterion status

| AC | Test (primary) | Red result | Class |
|---|---|---|---|
| AC-29 | `test_ac29_design_persists_campaign_with_sorted_case_set_hash` | R2 import error | missing product |
| AC-30 | `test_ac30_start_moves_designed_to_running_and_rejects_a_second_start` | R2 import error | missing product |
| AC-31 | `test_ac31_record_case_result_pins_build_and_derives_verdict` | R2 import error | missing product |
| AC-32 | `test_ac32_resolve_build_sha_reads_this_git_workspace` | R2 import error | missing product |
| AC-33 | `test_ac33_resume_reuses_pass_and_flags_fail_as_missing` | R2 import error | missing product |
| AC-34 | `test_ac34_status_reports_counts_and_aggregate_verdict` | R2 import error | missing product |
| AC-35 | `test_ac35_legacy_database_upgrades_in_place_without_losing_rows` | R2 import error | missing product |
| AC-36 | `test_ac36_derive_verdict_applies_the_seven_rules_in_order` (15-row decision table + skip-only control) | R1 import error | missing product |
| AC-37 | `test_ac37_aggregate_verdict_priority` (11-row precedence table) | R1 import error | missing product |
| AC-38 | `ac38_one_http_check_yields_one_machine_result_with_status_and_detail` | R5 `missing check_results` | missing product |
| AC-39 | `ac39_https_and_remote_hosts_are_unsupported` | R5 `missing check_results` | missing product |
| AC-40 | `ac40_query_string_is_not_echoed_in_the_result` | R5 `missing check_results` | missing product |
| AC-41 | `test_ac41_checks_is_additive_and_runner_tool_shape_is_unchanged` | R4 `checks` absent from `run_tests.properties` | missing contract edit |
| AC-42 | `test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` | R2 import error | missing product |
| AC-43 | `test_ac43_heal_loop_stops_after_max_attempts_retries` | R2 import error | missing product |
| AC-44 | `test_ac44_high_confidence_writes_one_pending_patch_and_touches_no_source` | R2 import error | missing product |
| AC-45 | `test_ac45_confidence_boundaries_decide_the_heal_outcome` (0.649 / 0.65 / 0.849 / 0.85) | R2 import error | missing product |
| AC-46 | `test_ac46_product_assertion_failure_is_never_healed` | R2 import error | missing product |
| AC-47 | `test_ac47_twenty_labelled_failures_are_classified_20_out_of_20` | R2 import error | missing product |
| AC-48 | `test_ac48_labels_point_at_evidence_whose_sha256_matches_the_file` | R2 import error | missing product |
| AC-49 | `test_ac49_locator_result_carries_the_selector_and_writes_no_source` | R2 import error | missing product |
| AC-50 | `test_ac50_product_failure_keeps_fail_and_creates_no_patch` | R2 import error | missing product |
| AC-51 | `test_ac51_full_bundle_has_trace_video_screenshot_log_with_hash_and_size` | R3 `no attribute 'verify_bundle'` | missing product |
| AC-52 | `test_ac52_report_html_is_self_contained_and_opens_offline` | R3 `no attribute 'render_report'` | missing product |
| AC-53 | `test_ac53_selected_contains_every_failure_and_is_smaller_than_the_full_set` | R2 import error | missing product |
| AC-54 | `test_ac54_bundle_without_trace_is_incomplete` | R3 `no attribute 'verify_bundle'` | missing product |

25 of 26 criteria are red for "the behaviour does not exist yet"; none is red for a broken or mis-shaped test. AC-41 is red because `ipc.schema.json` has not been extended yet (the additive `checks` property), not because a test is wrong.

### Unhappy paths demanded by the brief — where each is pinned

| Required path | Test |
|---|---|
| `policy_blocked` → BLOCKED | `test_ac36_derive_verdict_applies_the_seven_rules_in_order[policy_wins_over_fail]` |
| timeout → INDETERMINATE | `...[timeout_wins_over_pass]` |
| counts NULL → UNKNOWN | `...[passed_null_is_unknown]`, `...[failed_null_is_unknown]` |
| skip-only → INDETERMINATE | `...[skip_only]` + `test_ac36_skip_only_is_never_pass_under_any_shape` |
| `https://` / non-loopback → UNSUPPORTED | `ac39_https_and_remote_hosts_are_unsupported` |
| malformed `checks` → `-32602` | `ac38_malformed_checks_is_invalid_params` |
| missing evidence → `insufficient_evidence` | `test_ac48_bundle_without_evidence_raises_insufficient_evidence`, `..._file_deleted_after_recording_is_insufficient` |
| bundle gap → `incomplete` | `test_ac54_bundle_without_trace_is_incomplete`, `..._tampered_artefact_is_incomplete`, `..._empty_case_directory_is_incomplete` |
| 50 real cases (BR-12) | `test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` |

## 4. BR-12 harness (50 real cases) — stated explicitly

The test does not mock a runner. `test_f045_runner_healer.py`:

1. resolves `qa-runner-mcp` from `$QA_RUNNER_MCP_BIN`, else `target/debug/qa-runner-mcp{,.exe}`, else runs `cargo build -p qa-runner-mcp --quiet` once (600 s budget);
2. `CampaignService.design` pins 50 `test_cases`, each `payload_json` = `{"command", "args", "timeout_sec", "error_kind"}`; the command is `sys.executable -c "..."`, i.e. a real child process with a real exit code and measured duration;
3. 45 cases exit 0, 5 print an `AssertionError` and exit 1;
4. assertions run on the database and the disk, not on a return value: exactly **50** `execution_runs` rows for the campaign, one per designed `case_id`, each with non-null `exit_code`, non-null `duration_ms`, an existing `evidence_dir`, a `manifest.json` whose every entry resolves to a file with a matching `sha256`.

The 50-case count is therefore assertable independently of how the healer is implemented.

## 5. Oracle vs. `design/00-design-plan.md` — contract deltas for the designer

`design/00-design-plan.md` was written in parallel with this wave and names a different API surface for 6 of the 8 seams my oracles pin. The AC text does not settle these names, so one side must move before the dev can go green. Ordered by cost to reconcile:

| # | Oracle pins (this wave) | Design plan (WO ids) | Recommended resolution |
|---|---|---|---|
| D1 | `checks[].json_pointers[] = {"pointer", "equals"}` | `{"pointer", "expected"}` (WO-5) | **Design plan wins** — one word; QA renames in `checks_http_response.rs` when the contract lands |
| D2 | `build_identity ∈ {"git", "unresolved"}` | `{"resolved", "caller_supplied", "unresolved"}` (OD-3) | **Design plan wins** — QA updates one assertion in `test_f052_campaign_lifecycle.py` |
| D3 | `design(..., build_path=...)` | `design(project_id, case_ids, *, build_sha=None, build_identity=None)` | **Design plan wins** — QA replaces `build_path=` with `build_sha=service.resolve_build_sha(WORKSPACE_ROOT)` at 4 call sites |
| D4 | `store.render_report(...)` | `store.write_report(...)` (WO-7) + `mismatched` list | **Design plan wins** — QA renames 2 call sites and moves the tamper assertion from `missing` to `mismatched` |
| D5 | `ensure_campaign_schema(conn)` from `app.campaigns.service` | `migrations._v3_campaigns` / `db._migrate_added_columns` (OD-3) | **Designer decides**: expose one callable name AC-35 can invoke, or QA drives `migrate(conn)` instead |
| D6 | `Analyzer(store).analyze(project_id, run_id, case_id) -> dict` | `Analyzer.analyze(*, project_id, run_id, case_ids, store) -> list` (WO-8) | **Design plan wins**; QA's 20-fixture set survives, only the entry point changes |
| D7 | `RunnerHealer(repo, evidence, runner_binary=..., heal_provider=...)` | `RunnerHealer(runner, repository, store, service, analyzer, patch_proposer=None, max_attempts=None)` (WO-9) | **Design plan wins**; QA injects a fake `runner` + `analyzer` instead of `runner_binary`/`heal_provider` — note this weakens BR-12 unless the fake `runner` is the real MCP client, so the 50-case test must keep a real-binary variant |
| D8 | `Optimizer(repo).select(campaign_id, case_ids)` | `Optimizer.select(*, case_ids, history)` (WO-10) | **Design plan wins**; QA builds `history` from `list_campaign_runs` |

D7 is the one with an acceptance risk rather than a naming risk: if the healer takes an injected `runner` object, the 50-case oracle must be wired to the real `qa-runner-mcp` client (not a stub) or BR-12 silently degrades to a mock. The designer should confirm which concrete runner object the dev injects in production.

**None of these deltas changes a verdict**: the criteria stay as written; only the seam names move.

## 6. Gaps and notes

- `note:` AC-51's manifest-shape half is already green on today's `EvidenceStore.record`; the criterion stays red through `verify_bundle`, which is the part v2 adds.
- `note:` AC-38's "absent `checks` ⇒ old shape" guard passes today by construction; it becomes meaningful only once `checks` exists (it then proves the additive rule).
- `note:` AC-41's frozen-oracle half passes today (`tools_contract.rs` untouched); the additive-schema half is red until WO-5 lands.
- `note:` The frozen-oracle file was corrected during this wave (`len(tools) == 3` → `== 7`, since the schema describes 7 MCP tools). The R4 receipt above is the *pre-correction* run; the corrected assertion reads `7 == 7` and passes for the tool-count part.
- `risk:` `[::1]` (IPv6 loopback) is not exercised — binding an IPv6 listener inside the Rust test would fail on hosts without IPv6. `127.0.0.1` and `localhost` are covered by construction.
- `deferred:` `cargo clippy`/`cargo fmt` were not run for the new test file; wave 2's test seat owns the suite run and these gates.
- `note:` the 50-case run takes ~30 s per `run_tests` call on Windows because `cmd /C echo ok` holds the child until the runner's timeout; a faster child command would shorten wave-2 runs but does not affect the oracle.
- `assumption:` `case_set_hash = sha256("\n".join(sorted(f"{case_id}@{version}")))` with `version = "1"` (no `version` column exists yet); matches the design plan.
- `assumption:` `max_attempts=N` means N retries after the first attempt, so `attempts = N + 1` (the brief's "mặc định 2 lần retry").
- `assumption:` the AC-38 phrase "verdict của lượt chạy" is satisfied by F-053's `derive_verdict` reading `check_results`, not by a Rust-side verdict field; the runner exposes `passed`/`failed` counts for that purpose.

## 7. Handoff

- **Developer (wave 1):** implement against `design/00-design-plan.md`; the six D-items above are the only places where the oracle and the plan disagree.
- **Test seat (wave 2):** run the 8 files after the dev Pass; `test_f045_runner_healer.py` needs `cargo build -p qa-runner-mcp` once, and `pytest` must be invoked per file (a multi-file pytest call is interrupted by any collection error).
- **Designer:** confirm D5 and D7.
