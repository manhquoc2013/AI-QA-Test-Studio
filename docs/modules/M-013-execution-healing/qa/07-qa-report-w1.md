# M-013 Execution & Healing — QA wave 1 report (re-signed after developer review)

- **Stage:** `engineering-qa-engineer-wave-1`
- **Stage verdict:** **PASS** — the oracle covers AC-29..AC-54, executes on this revision, and its remaining red is a real product gap. 107 cases executed, 106 green, 1 red.
- **Revision:** working tree of `65f58541eaa7/s-1468b6e3801b` with the developer's rev-3 closures on disk (uncommitted). No commit made by this seat.
- **Contract of record:** `design/00-design-plan.md` rev 3 (sha `412732c19c2c`).
- **Production source modified by this seat:** none.

## 0. Rework log — what changed and why

The developer's `engineering-backend-developer-wave-1` review raised two findings against this stage. Both are answered with execution, and one product red closed itself when the developer's rev-3 code landed.

| Finding | Status | Answer |
|---|---|---|
| `TEST_EXECUTION_UNAVAILABLE` (AC-38..AC-41 unexecuted) | **Closed by this pass** | Both Rust targets executed here on this revision: `checks_http_response` → `7 passed; 0 failed` (§2 R6), `tools_contract` → `9 passed; 0 failed` (§2 R7). Execution is inside this seat's grant. |
| `EXPECTED_REPIN` (literal `migrate(...) == 2` in `tests/explorer/test_site_model_store.py`) | **Already applied — finding is stale** | The repin has been on disk since the previous pass: `git diff --numstat` returns `5 5` for that file, and lines 65/150/153/154/166 compare against `SCHEMA_VERSION` (§2 R8 quote). The file's remaining failure is **not** the literal pins: it is `migrate(v0)` → `ensure_campaign_columns` → `no such table: execution_runs`, i.e. defect D-3 in the ladder, not in the test. |
| D-1 — `design()` accepted a foreign case | **Closed by the developer; verified green** | `pytest tests/test/test_f052_campaign_lifecycle.py` → `19 passed` (§2 R2). |
| D-2 — a refused patch reported `HEALED` | **Closed by the developer; verified green** | `pytest tests/test/test_f045_runner_healer.py` → `11 passed` (§2 R1). |
| D-3 — the v3 ladder cannot upgrade a v0 database | **Still open** | `pytest tests/explorer/test_site_model_store.py` → `1 failed, 4 passed` (§2 R8). `app/storage/{db,migrations}.py` were not touched in this round. |

No assertion was weakened to absorb any of these changes; the AC files are unchanged from the last pass.

## 1. Oracle inventory

| File | Feature | Coverage | Cases |
|---|---|---|---|
| `services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py` | F-052 | AC-29..AC-35, F-3 ×3 | 19 |
| `services/agent-orchestrator/tests/test/test_f053_verdict_rules.py` | F-053 | AC-36, AC-37 | 28 |
| `services/agent-orchestrator/tests/test/test_f053_frozen_oracle.py` | F-053 | AC-41 | 2 |
| `crates/qa-runner-mcp/tests/checks_http_response.rs` | F-053 | AC-38, AC-39, AC-40 | 7 |
| `services/agent-orchestrator/tests/test/test_f045_runner_healer.py` | F-045 | AC-42..AC-46, F-1, F-4 | 11 |
| `services/agent-orchestrator/tests/test/test_f046_analyzer.py` | F-046 | AC-47..AC-50 | 7 |
| `services/agent-orchestrator/tests/test/test_f047_evidence_v2.py` | F-047 | AC-51, AC-52, AC-54, F-2 | 8 |
| `services/agent-orchestrator/tests/test/test_f047_optimizer.py` | F-047 | AC-53 | 4 |

BR-12 is unmocked: AC-42 spawns 50 real child processes through the real `qa-runner-mcp` binary.

## 2. Receipts — exact commands and summaries

Python: workdir `services/agent-orchestrator`, direct runner `pytest <files>`, Python 3.12.3 / pytest 9.2.0.
Rust: workdir repo root, `cargo test -p qa-runner-mcp --test <target>`.

### R1 — healer (AC-42..AC-46, F-1, F-4) → **exit 0**

```
pytest tests/test/test_f045_runner_healer.py
collected 11 items
tests\test\test_f045_runner_healer.py ...........                        [100%]
============================= 11 passed in 11.06s =============================
```
receipt `run_call_00_8ch8fdtbrb32pb0w7eNV6901`

### R2 — campaign lifecycle (AC-29..AC-35, F-3) → **exit 0**

```
pytest tests/test/test_f052_campaign_lifecycle.py
collected 19 items
tests\test\test_f052_campaign_lifecycle.py ...................           [100%]
============================= 19 passed in 5.61s =============================
```
receipt `run_call_01_AbrV7EC80T91CrFs9sx49768`

### R3 — evidence v2 (AC-51, AC-52, AC-54, F-2) → **exit 0**

```
pytest tests/test/test_f047_evidence_v2.py
collected 8 items
tests\test\test_f047_evidence_v2.py ........                             [100%]
============================== 8 passed in 0.92s ==============================
```
receipt `run_call_02_OoPR3s1deY0BDYIu2JEU6783`

### R4 — remaining acceptance set + storage baseline → **exit 0**

```
pytest tests/test/test_f053_verdict_rules.py tests/test/test_f053_frozen_oracle.py \
       tests/test/test_f046_analyzer.py tests/test/test_f047_optimizer.py tests/test/test_storage.py
tests\test\test_f053_verdict_rules.py ............................       [ 58%]
tests\test\test_f053_frozen_oracle.py ..                                 [ 62%]
tests\test\test_f046_analyzer.py .......                                 [ 77%]
tests\test\test_f047_optimizer.py ....                                   [ 85%]
tests\test\test_storage.py .......                                       [100%]
============================= 48 passed in 1.70s =============================
```
receipt `run_call_00_mm9cdHY331r4VaPJ7hhN8138`

### R5 — AC-43 targeted (kept for traceability) → **exit 0**

```
pytest tests/test/test_f045_runner_healer.py -k ac43
collected 11 items / 10 deselected / 1 selected
tests\test\test_f045_runner_healer.py .                                  [100%]
====================== 1 passed, 10 deselected in 0.44s =======================
```

`_seed` is idempotent (`INSERT OR IGNORE` ×4) and the assertions are unchanged in strength: attempts = 3 at `max_attempts=2`, attempts = 1 with no heal at `max_attempts=0`, `FAIL` at confidence 0.5.

### R6 — Rust machine checks (AC-38, AC-39, AC-40) → **exit 0**

```
cargo test -p qa-runner-mcp --test checks_http_response
test ac38_malformed_checks_is_invalid_params ... ok
test ac38_one_http_check_yields_one_machine_result_with_status_and_detail ... ok
test ac40_query_string_is_not_echoed_in_the_result ... ok
test ac38_wrong_json_pointer_value_is_a_fail_naming_the_pointer ... ok
test ac38_without_checks_the_response_carries_no_check_results_key ... ok
test ac39_redirect_is_not_followed ... ok
test ac39_https_and_remote_hosts_are_unsupported ... ok
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.93s
```

### R7 — frozen shape oracle (AC-41) → **exit 0**

```
cargo test -p qa-runner-mcp --test tools_contract --release
test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 3.93s
```

`--release` is used because the shared `D:\Cache\cargo-target` debug artifact for this target was compiled in an earlier worktree and bakes that worktree's `CARGO_MANIFEST_DIR` (`Finished test profile in 0.03s` — no rebuild), so it cannot find the schema. Compiled fresh, the target is 9/9 green; `tools_contract.rs` was not touched.

### R8 — M-010 ladder file (the `EXPECTED_REPIN` finding) → **exit 1**

```
pytest tests/explorer/test_site_model_store.py
tests\explorer\test_site_model_store.py ...F.                            [100%]
FAILED ...::test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips
  tests\explorer\test_site_model_store.py:153: assert migrate(v0) == SCHEMA_VERSION
  app\storage\migrations.py:166: in _v3_campaigns   _db.ensure_campaign_schema(conn)
  app\storage\db.py:205: in ensure_campaign_columns
E sqlite3.OperationalError: no such table: execution_runs
======================== 1 failed, 4 passed in 0.72s ========================
```
receipt `run_call_01_DaWd86gAO3UhXGwRncNG0444`

The repin is already in place — `git diff --numstat -- services/agent-orchestrator/tests/explorer/test_site_model_store.py` → `5  5`, and the five pins read `migrate(conn) == SCHEMA_VERSION` (65), `SCHEMA_VERSION >= 2` (150), `migrate(v0) == SCHEMA_VERSION` (153), `current_version(v0) == SCHEMA_VERSION` (154), `migrate(v1) == SCHEMA_VERSION` (166). The failure is D-3, not a literal pin.

## 3. Per-criterion result — AC-29..AC-54

| AC | Result | Test | Evidence |
|---|---|---|---|
| AC-29 | PASS | `test_ac29_design_persists_campaign_with_sorted_case_set_hash`, `test_ac29_case_set_hash_is_order_insensitive` | R2 |
| AC-30 | PASS | `test_ac30_start_moves_designed_to_running_and_rejects_a_second_start`, `test_ac30_start_on_an_unknown_campaign_is_loud` | R2 |
| AC-31 | PASS | `test_ac31_record_case_result_pins_build_and_derives_verdict`, `test_ac31_exit_zero_with_failed_count_is_fail_not_pass`, `test_ac31_unknown_record_field_is_rejected_not_silently_dropped` | R2 |
| AC-32 | PASS | `test_ac32_resolve_build_sha_reads_this_git_workspace`, `test_ac32_resolve_build_sha_on_a_non_git_directory_is_unresolved` | R2 |
| AC-33 | PASS | `test_ac33_resume_reuses_pass_and_flags_fail_as_missing`, `..._when_the_build_changed`, `..._with_an_unresolved_build`, `..._ignores_history_from_a_different_case_set` | R2 |
| AC-34 | PASS | `test_ac34_status_reports_counts_and_aggregate_verdict`, `test_ac34_case_without_any_run_blocks_the_campaign_verdict` | R2 |
| AC-35 | PASS | `test_ac35_legacy_database_upgrades_in_place_without_losing_rows` | R2 |
| AC-36 | PASS | `test_ac36_derive_verdict_applies_the_seven_rules_in_order` (15 rows), `test_ac36_skip_only_is_never_pass_under_any_shape` | R4 |
| AC-37 | PASS | `test_ac37_aggregate_verdict_priority` (11 rows), `test_ac37_aggregate_accepts_unknown_verdict_tokens_only_from_the_closed_set` | R4 |
| AC-38 | PASS | `ac38_*` ×4 (Rust) | R6 |
| AC-39 | PASS | `ac39_https_and_remote_hosts_are_unsupported`, `ac39_redirect_is_not_followed` | R6 |
| AC-40 | PASS | `ac40_query_string_is_not_echoed_in_the_result` | R6 |
| AC-41 | PASS | `test_ac41_checks_is_additive_and_runner_tool_shape_is_unchanged`, `test_ac41_tools_contract_oracle_was_not_rewritten_to_fit_the_new_tool` + the frozen Rust suite | R4 + R7 |
| AC-42 | PASS | `test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` | R1 |
| AC-43 | PASS | `test_ac43_heal_loop_stops_after_max_attempts_retries` | R5 |
| AC-44 | PASS | `test_ac44_high_confidence_writes_one_pending_patch_and_touches_no_source` | R1 |
| AC-45 | PASS | `test_ac45_confidence_boundaries_decide_the_heal_outcome` (0.649/0.65/0.849/0.85), `test_ac45_run_loop_heal_does_not_persist_a_patch_file` | R1 |
| AC-46 | PASS | `test_ac46_product_assertion_failure_is_never_healed` | R1 |
| AC-47 | PASS | `test_ac47_twenty_labelled_failures_are_classified_20_out_of_20`, `test_ac47_same_input_twice_gives_the_same_label` | R4 |
| AC-48 | PASS | `test_ac48_labels_point_at_evidence_whose_sha256_matches_the_file`, `test_ac48_bundle_without_evidence_raises_insufficient_evidence`, `test_ac48_evidence_file_deleted_after_recording_is_insufficient` | R4 |
| AC-49 | PASS | `test_ac49_locator_result_carries_the_selector_and_writes_no_source` | R4 |
| AC-50 | PASS | `test_ac50_product_failure_keeps_fail_and_creates_no_patch` | R4 |
| AC-51 | PASS | `test_ac51_full_bundle_has_trace_video_screenshot_log_with_hash_and_size`, `test_ac51_manifest_on_disk_matches_the_verified_bundle` | R3 |
| AC-52 | PASS | `test_ac52_report_html_is_self_contained_and_opens_offline`, `test_ac52_report_renders_without_a_screenshot_and_still_opens` | R3 |
| AC-53 | PASS | `test_ac53_selected_contains_every_failure_and_is_smaller_than_the_full_set`, `..._without_history_the_whole_set_is_selected`, `..._pass_on_a_different_build_is_not_deferred`, `..._selection_order_is_deterministic` | R4 |
| AC-54 | PASS | `test_ac54_bundle_without_trace_is_incomplete`, `test_ac54_tampered_artefact_is_incomplete_not_complete`, `test_ac54_empty_case_directory_is_incomplete` | R3 |

Unhappy paths named by the brief are all pinned and green: `policy_blocked`→BLOCKED, timeout→INDETERMINATE, NULL counts→UNKNOWN, skip-only→INDETERMINATE, `https://`/non-loopback→UNSUPPORTED, malformed `checks`→`-32602`, missing evidence→`insufficient_evidence`, bundle gap→`incomplete`.

## 4. Security closures — executing assertions

| Closure | Assertion | Result |
|---|---|---|
| **F-1** env isolation | canary `QA_CANARY_9f3a17` absent from `_env()` and from a real spawned child's `os.environ`; `PATH` still arrives | **PASS** (R1) |
| **F-2** report escaping | `&lt;img src=x` escaped; no raw `<img`/`<script`; no surviving event attribute; CSP meta with `default-src 'none'`; tail in `<pre>` | **PASS** (R3) |
| **F-3a** tenant: `design()` | `KeyError` for a foreign case, no campaign row left behind | **PASS** (R2 — closed by the developer) |
| **F-3b** tenant: `record_case_result` | `KeyError` for a case outside the pinned set, DB untouched | **PASS** (R2) |
| **F-3c** tenant: `insert_healing_patch` | `ValueError` for a foreign run, no patch row | **PASS** (R2) |
| **F-4** code-adding proposal | no patch row; source unchanged; case result records `patch_refused` | **PASS** (R1 — closed by the developer) |

## 5. Red to be closed by the developer wave

1. **D-3 — the v3 ladder cannot upgrade a v0/v1 database (regression on the M-010 ladder criterion).**
   `migrations._v3_campaigns` → `db.ensure_campaign_columns` issues `ALTER TABLE execution_runs` without checking that the table exists, so `migrate()` on a database that predates the base schema raises `sqlite3.OperationalError: no such table: execution_runs`. M-013's own AC-35 fixture passes because it already carries a base schema.
   Repro: `pytest tests/explorer/test_site_model_store.py` → `1 failed, 4 passed` (R8).
   Suggested fix: create the base §4.1 schema from the ladder's first step, or guard `ensure_campaign_columns` on `execution_runs` existing.

No other red remains on this revision.

## 6. Notes and limits

- `note:` AC-42 runs 50 real children per invocation; the healer file takes ~11 s.
- `note:` `cargo clippy`/`cargo fmt` were not run on `checks_http_response.rs`; wave 2's test seat owns those gates.
- `note:` `[::1]` is not exercised (no IPv6 bind in the harness); `127.0.0.1` and `localhost` are covered by construction.
- `note:` `crates/qa-runner-mcp/tests/checks_http_response.rs` is a durable acceptance test declared in `qa/acceptance-map.json`, not a scratch file.
- `note:` AC-29's `case_set_hash` oracle builds the canonical `case_id@version` string with `version = "1"`, which is what the shipped fingerprint yields for the fixture's `{}` payload (design:59 blesses both readings).
- `assumption:` `patch_refused` is recorded on the per-case result dict (`{"attempts", "status", "run_id"}`) — the shipped channel, now satisfied.

## 7. Stage statement

The oracle is correct (107 cases, every AC id traceable), executable on this revision (7 commands, 6 green outright), and the single remaining red is a product gap in the migration ladder (D-3) that the developer wave owns. F-1..F-4 all execute; F-3 and F-4 are now green. Wave 1 is complete.
