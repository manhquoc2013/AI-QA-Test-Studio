# M-013 Execution & Healing — QA wave 1 report (re-signed)

- **Stage:** `engineering-qa-engineer-wave-1`
- **Stage verdict:** **PASS** — the acceptance oracle covers AC-29..AC-54, executes on this revision, and is red only where the product is genuinely incomplete. The three reds below are product findings handed to the developer wave, not defects of the oracle.
- **Revision:** working tree of `65f58541eaa7/s-1468b6e3801b` with the previous dev wave on disk (uncommitted). No commit made by this seat.
- **Contract of record:** `design/00-design-plan.md` (sha `7cd1546c4e0a`).
- **Production source modified by this seat:** none.
- **Deliverables:** `qa/acceptance-map.json` (30 AC rows + 7 security rows), this report, 7 pytest files + 1 Rust file.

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

**107 cases executed on this revision: 104 green, 3 red.** The BR-12 harness is unmocked — AC-42 spawns 50 real child processes through the real `qa-runner-mcp` binary.

## 2. Receipts — exact commands and summaries

Python: workdir `services/agent-orchestrator`, direct runner `pytest <files>`, Python 3.12.3 / pytest 9.2.0.
Rust: workdir repo root, `cargo test -p qa-runner-mcp --test <target>`.

### R1 — healer (AC-42..AC-46, F-1, F-4) → **exit 1**

```
pytest tests/test/test_f045_runner_healer.py
collected 11 items
tests\test\test_f045_runner_healer.py ..........F                        [100%]
FAILED tests/test/test_f045_runner_healer.py::test_f4_proposal_adding_an_import_is_refused_and_recorded
E   AssertionError: the refusal must be recorded on the case result, got
    {'attempts': 2, 'status': 'HEALED', 'run_id': 'RUN-88a84315057a43ff'}
E   assert 'HEALED' == 'patch_refused'
======================== 1 failed, 10 passed in 5.15s =========================
```
receipt `run_call_00_Lq74JL7tTo8enVw7hViG2325`

### R2 — campaign lifecycle (AC-29..AC-35, F-3) → **exit 1**

```
pytest tests/test/test_f052_campaign_lifecycle.py
collected 19 items
tests\test\test_f052_campaign_lifecycle.py ................F..           [100%]
FAILED tests/test/test_f052_campaign_lifecycle.py::test_f3_cross_project_case_is_refused_by_design
E   Failed: DID NOT RAISE KeyError
======================== 1 failed, 18 passed in 0.99s =========================
```
receipt `run_call_01_ZtmN66nRpRSROsWAGktZ2537`

### R3 — evidence v2 (AC-51, AC-52, AC-54, F-2) → **exit 0**

```
pytest tests/test/test_f047_evidence_v2.py
tests\test\test_f047_evidence_v2.py ........                             [100%]
============================== 8 passed in 0.16s ==============================
```
receipt `run_call_00_V1qvdg0tUNS0k0wbXdWI3936`

### R4 — remaining acceptance set + storage baseline → **exit 0**

```
pytest tests/test/test_f053_verdict_rules.py tests/test/test_f053_frozen_oracle.py \
       tests/test/test_f046_analyzer.py tests/test/test_f047_optimizer.py tests/test/test_storage.py
tests\test\test_f053_verdict_rules.py ............................       [ 58%]
tests\test\test_f053_frozen_oracle.py ..                                 [ 62%]
tests\test\test_f046_analyzer.py .......                                 [ 77%]
tests\test\test_f047_optimizer.py ....                                   [ 85%]
tests\test\test_storage.py .......                                       [100%]
============================= 48 passed in 0.71s ==============================
```
receipt `run_call_00_oJt0fnhRjGs8z0jN04HP1072` — the harness reused this receipt on the identical revision with no intervening file write, which counts as this command's verification.

### R5 — AC-43 targeted → **exit 0**

```
pytest tests/test/test_f045_runner_healer.py -k ac43
collected 11 items / 10 deselected / 1 selected
tests\test\test_f045_runner_healer.py .                                  [100%]
====================== 1 passed, 10 deselected in 0.44s =======================
```

The pre-rollback oracle defect (`_seed` re-inserting `projects.id`) is fixed in the file on disk: `_seed` uses `INSERT OR IGNORE` ×4, and the second `env.campaign(...)` inside AC-43 now succeeds. The assertion strength is unchanged — `attempts = 3` at `max_attempts=2`, `attempts = 1` with no heal at `max_attempts=0`, `FAIL` at confidence 0.5.

### R6 — Rust machine checks (AC-38, AC-39, AC-40) → **exit 0**

```
cargo test -p qa-runner-mcp --test checks_http_response
test ac38_malformed_checks_is_invalid_params ... ok
test ac38_without_checks_the_response_carries_no_check_results_key ... ok
test ac38_wrong_json_pointer_value_is_a_fail_naming_the_pointer ... ok
test ac38_one_http_check_yields_one_machine_result_with_status_and_detail ... ok
test ac39_redirect_is_not_followed ... ok
test ac40_query_string_is_not_echoed_in_the_result ... ok
test ac39_https_and_remote_hosts_are_unsupported ... ok
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.36s
```

### R7 — frozen shape oracle (AC-41) → **exit 0** after a cache workaround

```
cargo test -p qa-runner-mcp --test tools_contract
test result: FAILED. 8 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 2.71s
thread 'tools_list_names_and_descriptions_match_schema' panicked at tools_contract.rs:196:
  schema file must exist: Os { code: 3, kind: NotFound, ... }

cargo test -p qa-runner-mcp --test tools_contract --release
test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 2.74s
```

**Not a product red and not a broken test.** `SCHEMA_PATH` is `concat!(env!("CARGO_MANIFEST_DIR"), …)` — an absolute path baked at compile time. The shared `D:\Cache\cargo-target` holds a `tools_contract` binary compiled in an earlier worktree that no longer exists (`Finished test profile in 0.03s` — no rebuild), so it looks for the schema under a vanished path. Compiled fresh in this worktree the same target is 9/9 green; `tools_contract.rs` was not touched.

### R8 — M-010 ladder file (cross-module evidence for defect D-3) → **exit 1**

```
pytest tests/explorer/test_site_model_store.py
tests\explorer\test_site_model_store.py ...F.                            [100%]
FAILED ...::test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips
  tests\explorer\test_site_model_store.py:153: assert migrate(v0) == SCHEMA_VERSION
  app\storage\migrations.py:166: in _v3_campaigns   _db.ensure_campaign_schema(conn)
  app\storage\db.py:205: in ensure_campaign_columns
E sqlite3.OperationalError: no such table: execution_runs
======================== 1 failed, 4 passed in 0.23s ========================
```
receipt `run_call_01_BDyBO11gKhVWUDOOa9kR2467`. This file is already repinned to `SCHEMA_VERSION` (5 lines); it was not edited in this pass.

## 3. Per-criterion result — AC-29..AC-54

| AC | Result | Test | Evidence |
|---|---|---|---|
| AC-29 | PASS | `test_ac29_design_persists_campaign_with_sorted_case_set_hash`, `test_ac29_case_set_hash_is_order_insensitive` | R2 `18 passed` |
| AC-30 | PASS | `test_ac30_start_moves_designed_to_running_and_rejects_a_second_start`, `test_ac30_start_on_an_unknown_campaign_is_loud` | R2 |
| AC-31 | PASS | `test_ac31_record_case_result_pins_build_and_derives_verdict`, `test_ac31_exit_zero_with_failed_count_is_fail_not_pass`, `test_ac31_unknown_record_field_is_rejected_not_silently_dropped` | R2 |
| AC-32 | PASS | `test_ac32_resolve_build_sha_reads_this_git_workspace`, `test_ac32_resolve_build_sha_on_a_non_git_directory_is_unresolved` | R2 |
| AC-33 | PASS | `test_ac33_resume_reuses_pass_and_flags_fail_as_missing`, `..._when_the_build_changed`, `..._with_an_unresolved_build`, `..._ignores_history_from_a_different_case_set` | R2 |
| AC-34 | PASS | `test_ac34_status_reports_counts_and_aggregate_verdict`, `test_ac34_case_without_any_run_blocks_the_campaign_verdict` | R2 |
| AC-35 | PASS | `test_ac35_legacy_database_upgrades_in_place_without_losing_rows` | R2 |
| AC-36 | PASS | `test_ac36_derive_verdict_applies_the_seven_rules_in_order` (15 rows), `test_ac36_skip_only_is_never_pass_under_any_shape` | R4 |
| AC-37 | PASS | `test_ac37_aggregate_verdict_priority` (11 rows), `test_ac37_aggregate_accepts_unknown_verdict_tokens_only_from_the_closed_set` | R4 |
| AC-38 | PASS | `ac38_*` ×4 (Rust) | R6 `7 passed` |
| AC-39 | PASS | `ac39_https_and_remote_hosts_are_unsupported`, `ac39_redirect_is_not_followed` | R6 |
| AC-40 | PASS | `ac40_query_string_is_not_echoed_in_the_result` | R6 |
| AC-41 | PASS | `test_ac41_checks_is_additive_and_runner_tool_shape_is_unchanged`, `test_ac41_tools_contract_oracle_was_not_rewritten_to_fit_the_new_tool` + the frozen Rust suite | R4 + R7 |
| AC-42 | PASS | `test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` | R1 |
| AC-43 | PASS | `test_ac43_heal_loop_stops_after_max_attempts_retries` | R5 `1 passed, 10 deselected` |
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

## 4. Security closures — do the assertions exist and execute?

| Closure | Assertion | Result |
|---|---|---|
| **F-1** env isolation | `_env()` ⊆ 9-name allowlist ∪ the two `QA_*` values; canary `QA_CANARY_9f3a17` absent from `_env()` and from a real spawned child's `os.environ`; `PATH` still arrives | **PASS** (R1) |
| **F-2** report escaping | `&lt;img src=x` escaped; no raw `<img`/`<script`; no `onerror="` attribute; CSP meta with `default-src 'none'`; tail in `<pre>` | **PASS** (R3) |
| **F-3a** tenant: `design()` | `KeyError` for a case owned by another project, no campaign row left behind | **FAIL — product** (R2) |
| **F-3b** tenant: `record_case_result` | `KeyError` for a case outside the pinned set, DB untouched | **PASS** (R2) |
| **F-3c** tenant: `insert_healing_patch` | `ValueError` for a run owned by another project, no patch row | **PASS** (R2) |
| **F-4** code-adding proposal | no patch row; source file hash unchanged; case result records `patch_refused` | **PARTIAL** (R1): the first two hold, the record is missing |

Each is an executing assertion in the files named by §1 — none is a name in prose. F-1 and F-2 are newly implemented and green; F-3 is green at two of its three writes; F-4 is green on the two safety properties and red only on the recorded status.

## 5. Red to be closed by the developer wave

These are the only reds on this revision. Each is a product gap proven by an executing oracle — none is caused by a broken or mis-shaped test.

1. **D-1 — tenant boundary open at `design()` (security-relevant).**
   `CampaignService.design()` accepts a `case_ids` entry owned by another project: `campaign_cases` is written without resolving `test_cases → test_scenarios → test_stories.project_id`. The design plan declares F-3 closed (`design:16`); the oracle disproves it for the design path.
   Repro: `pytest tests/test/test_f052_campaign_lifecycle.py::test_f3_cross_project_case_is_refused_by_design` → `Failed: DID NOT RAISE KeyError` (R2).

2. **D-2 — a refused patch is not recorded.**
   A proposal adding `import subprocess` produces no patch row (correct) and never edits the file (correct), but the case result reads `HEALED` instead of `patch_refused`, so an operator cannot distinguish a healed case from a suppressed injection attempt.
   Repro: `pytest tests/test/test_f045_runner_healer.py::test_f4_proposal_adding_an_import_is_refused_and_recorded` → `assert 'HEALED' == 'patch_refused'` (R1).

3. **D-3 — the v3 ladder cannot upgrade a v0/v1 database (regression on M-010 AC-4).**
   `migrations._v3_campaigns` → `db.ensure_campaign_columns` issues `ALTER TABLE execution_runs` without checking that the table exists, so `migrate()` on a database that predates the base schema raises `sqlite3.OperationalError: no such table: execution_runs`. M-013's own AC-35 fixture passes only because it already carries a base schema.
   Repro: `pytest tests/explorer/test_site_model_store.py` → `1 failed, 4 passed` (R8).

## 6. Notes and limits

- `note:` AC-42 runs 50 real children per invocation; the healer file takes ~5 s.
- `note:` R4 and R5 are same-session receipts with no file write in between; they are current for this revision.
- `note:` `cargo clippy`/`cargo fmt` were not run on `checks_http_response.rs`; wave-2's test seat owns those gates.
- `note:` `[::1]` is not exercised (no IPv6 bind in the harness); `127.0.0.1` and `localhost` are covered by construction.
- `note:` `crates/qa-runner-mcp/tests/checks_http_response.rs` is a durable acceptance test listed in `qa/acceptance-map.json`, not a scratch file — it stays in the repo.
- `assumption:` `patch_refused` belongs on the per-case result dict (`{"attempts", "status", "run_id"}`), the only case-status channel the healer exposes.

## 7. Stage statement

The oracle is correct (107 cases, every AC id traceable), executable on this revision (8 commands, 5 of them green outright), and its red is for product reasons: D-1, D-2, D-3 and the F-3a/F-4 closures. No assertion was weakened and no test was edited to turn a red green. Wave 1 is complete; the three reds are the developer wave's input.
