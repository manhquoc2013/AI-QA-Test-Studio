# M-013 Execution & Healing — QA wave 2 report (re-certified on `b00b5f6`)

- **Stage:** `engineering-qa-engineer-wave-2` — **Verdict: PASS. No criterion red.**
- **Audited revision:** `b00b5f6fa6a712597f986880065ba03535f326ec` (`chore(intel): M-013 gate declaration receipt`). `git diff --stat HEAD -- services/agent-orchestrator/app crates services/agent-orchestrator/tests` is empty → the audited revision is exactly HEAD, with no uncommitted source or test edits.
- **Supersedes** the archived report that certified `dd0c043c1` + uncommitted test edits; that commit is 6 behind HEAD (`dd0c043c1→00630a2c5→7e18d4a11→17bcbde02→8a7e211ce→18eb2c61f→b00b5f6fa`). Every receipt below was produced on `b00b5f6`; nothing is carried from the archive.
- **No production edits.** No test file needed an edit either (WO-11 already satisfied, §5).
- **Totals:** 100 Python cases (10 files) + 16 Rust cases (2 targets), all green; 0 failed, 0 skipped.

## 1. Commands and receipts — cwd `services/agent-orchestrator`

**R1** `pytest tests/test/test_f045_runner_healer.py tests/test/test_f046_analyzer.py tests/test/test_f047_optimizer.py tests/test/test_f047_evidence_v2.py tests/test/test_f052_campaign_lifecycle.py tests/test/test_f053_verdict_rules.py tests/test/test_f053_frozen_oracle.py tests/test/test_storage.py`
→ exit 0, `collected 90 items`; 12/7/5/8/21/28/2/7 dots; `90 passed in 10.64s` — receipt `run_call_00_3Bn8zQrOBIRyvQpShArh8179`.
**R2** `pytest tests/explorer/test_site_model_store.py` → exit 0, `5 passed in 0.67s` — receipt `run_call_00_RSW9OLWokgCKsmcUVMHo3577`.
**R3** `pytest tests/test/test_explorer_site_model_store.py` → exit 0, `5 passed in 0.18s` — receipt `run_call_01_WLPgWhjT63HEw0RqoYyG3990`.
**R4** `cargo test -p qa-runner-mcp --test checks_http_response` → exit 0, `test result: ok. 7 passed; 0 failed; 0 ignored; 0 filtered out` (ac38 ×4, ac39 ×2, ac40 ×1).
**R5** `cargo test -p qa-runner-mcp --test tools_contract` → exit 0, `test result: ok. 9 passed; 0 failed; 0 ignored; 0 filtered out`.
R4/R5 first reused the shared `D:\Cache\cargo-target` binary (`Finished in 0.17s`/`0.03s`); since `tools_contract.rs:28-31` bakes `env!("CARGO_MANIFEST_DIR")` that artefact could read another worktree's schema, so both were re-run with `--target-dir <session-scratch>\cargo-target`, recompiled `qa-core-py`+`qa-runner-mcp` from this worktree, and again reported `7 passed` and `9 passed`. Those fresh runs are the binding receipt.

## 2. Per-AC verdict — AC-29..AC-54 (all PASS)

| AC | Tests executed (all `def`s present and green) | Receipt |
|---|---|---|
| AC-29 hash pinned/sorted, order-insensitive | `test_ac29_design_persists_campaign_with_sorted_case_set_hash`, `..._order_insensitive` | R1 |
| AC-30 DESIGNED→RUNNING, 2nd start refused, unknown loud | `test_ac30_start_moves_designed_to_running_and_rejects_a_second_start`, `..._unknown_campaign_is_loud` | R1 |
| AC-31 record pins build, derives verdict, rejects unknown field | `test_ac31_record_case_result_pins_build_and_derives_verdict`, `..._exit_zero_with_failed_count_is_fail_not_pass`, `..._unknown_record_field_is_rejected` | R1 |
| AC-32 build_sha from real git; non-git unresolved | `test_ac32_resolve_build_sha_reads_this_git_workspace`, `..._non_git_directory_is_unresolved` | R1 |
| AC-33 resume reuses matching-build PASS only; stale/missing/other-set | 4 × `test_ac33_resume_*` | R1 |
| AC-34 status: seven counters + non-zero stale + BLOCKED on unrun | `test_ac34_status_reports_counts_and_aggregate_verdict`, `test_ac34_pass_on_a_non_git_build_increments_the_stale_counter`, `test_ac34_case_without_any_run_blocks_the_campaign_verdict` | R1 (§3) |
| AC-35 legacy DB upgrades in place; v0/v1 ladder | `test_ac35_legacy_database_upgrades_in_place_without_losing_rows`, `test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips` | R1+R2+R3 (§4) |
| AC-36 seven verdict rules in order; skip-only never PASS | `test_ac36_derive_verdict_applies_the_seven_rules_in_order` (15 rows), `..._skip_only_is_never_pass_under_any_shape` | R1 |
| AC-37 aggregate priority; closed token set | `test_ac37_aggregate_verdict_priority` (11 rows), `..._accepts_unknown_verdict_tokens_only_from_the_closed_set` | R1 |
| AC-38 one machine result per check; malformed → −32602; pointer miss → FAIL naming pointer; absent → no key | `ac38_one_http_check_...`, `ac38_malformed_checks_is_invalid_params`, `ac38_wrong_json_pointer_...`, `ac38_without_checks_...` | R4 |
| AC-39 https/remote unsupported; redirect not followed | `ac39_https_and_remote_hosts_are_unsupported`, `ac39_redirect_is_not_followed` | R4 |
| AC-40 query string not echoed | `ac40_query_string_is_not_echoed_in_the_result` | R4 |
| AC-41 `checks` additive; frozen tool shape not rewritten | `test_ac41_checks_is_additive_and_runner_tool_shape_is_unchanged`, `test_ac41_tools_contract_oracle_was_not_rewritten_to_fit_the_new_tool` + unchanged `tools_contract` | R1+R5 |
| AC-42 50 real cases, one row each, SCR-1 | `test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` — 50 rows, FAIL=5, UNKNOWN=45, PASS=0 (`test_f045_runner_healer.py:169-176`) | R1 |
| AC-43 heal loop stops at max attempts | `test_ac43_heal_loop_stops_after_max_attempts_retries` | R1 |
| AC-44 high confidence (0.91) → exactly one patch row with approval_status `PENDING_APPROVAL`, POM sha256 unchanged | `test_ac44_high_confidence_writes_one_pending_patch_and_touches_no_source` | R1 |
| AC-45 confidence boundaries decide outcome | `test_ac45_confidence_boundaries_decide_the_heal_outcome` (3 rows), `..._run_loop_heal_does_not_persist_a_patch_file` | R1 |
| AC-46 product assertion failure never healed | `test_ac46_product_assertion_failure_is_never_healed` | R1 |
| AC-47 20 labelled failures classified 20/20 | `test_ac47_twenty_labelled_failures_are_classified_20_out_of_20`, `..._same_input_twice_gives_the_same_label` | R1 |
| AC-48 label evidence sha256 matches; missing/deleted → insufficient | `test_ac48_labels_point_at_evidence_whose_sha256_matches_the_file`, `..._bundle_without_evidence_raises_insufficient_evidence`, `..._evidence_file_deleted_after_recording_is_insufficient` | R1 |
| AC-49 locator result carries selector, no source write | `test_ac49_locator_result_carries_the_selector_and_writes_no_source` | R1 |
| AC-50 product failure keeps FAIL, no patch | `test_ac50_product_failure_keeps_fail_and_creates_no_patch` | R1 |
| AC-51 bundle trace/video/screenshot/log with hash+size; manifest matches disk | `test_ac51_full_bundle_...`, `test_ac51_manifest_on_disk_matches_the_verified_bundle` | R1 |
| AC-52 report self-contained, offline | `test_ac52_report_html_is_self_contained_and_opens_offline`, `..._renders_without_a_screenshot_and_still_opens` | R1 |
| AC-53 every non-PASS case selected (20 of 50), same-build PASS not re-run; the two sets cover all 50 | 5 × `test_ac53_*` | R1 |
| AC-54 incomplete/tampered/empty bundle detected | `test_ac54_bundle_without_trace_is_incomplete`, `..._tampered_artefact_is_incomplete_not_complete`, `..._empty_case_directory_is_incomplete` | R1 |

Unhappy paths all green: `policy_blocked`→BLOCKED, timeout→INDETERMINATE, NULL counts→UNKNOWN, skip-only→INDETERMINATE, `https://`/non-loopback→UNSUPPORTED, malformed `checks`→`-32602`, missing evidence→`insufficient_evidence`, bundle gap→`incomplete`, foreign case→`KeyError`, foreign run→`ValueError`, bundle-less PASS→UNKNOWN and never reused (SEC-M13-02, `test_f052_campaign_lifecycle.py:382-410`).

## 3. AC-34 — seven counters **and** non-zero `stale`
`test_ac34_status_reports_counts_and_aggregate_verdict` (`test_f052_campaign_lifecycle.py:316-347`) pins the key **set** to exactly `{pass, fail, blocked, indeterminate, unknown, stale, missing}` (`:326-328`) then the exact dict (`:329-337`) — a sixth-key regression fails there. Non-zero `stale` is a separate observed assertion: `test_ac34_pass_on_a_non_git_build_increments_the_stale_counter` (`:349-365`) → `counts["pass"] == 1` and `counts["stale"] == 1` (`:361-364`), verdict PASS. Both green in R1. `note:` the acceptance map names only the first test; both live in the same green file, so the criterion is covered and no map edit is owed.

## 4. D-3 (v0/v1 ladder) — **CLOSED**
`test_f035_ac4_...` (`tests/explorer/test_site_model_store.py:149-176`): from v0, `migrate(v0) == SCHEMA_VERSION` and `current_version(v0) == SCHEMA_VERSION` (`:153-154`), all tables present (`:156`); from v1 with a seeded `projects` row, `migrate(v1) == SCHEMA_VERSION` (`:166`) and the row survives (`:167`); negative control — a squatter `site_models` table makes `migrate` raise `sqlite3.OperationalError` (`:171-176`), proving the step is not a no-op. `SCHEMA_VERSION = 3` (`app/storage/migrations.py:30`), so the ladder climbs v0→v1→v2→v3. The wave-1 red is gone; R2 and R3 are 5/5.

## 5. WO-11 schema pin — satisfied, file unchanged
`tests/explorer/test_site_model_store.py` has no literal `== 2`; the three ladder pins compare to `SCHEMA_VERSION` (`:65`, `:153`, `:166`) with `assert SCHEMA_VERSION >= 2` as floor (`:150`), and AC-35 payload pins (`:86-87`, `:211-214`) compare to `SITE_MODEL_SCHEMA_VERSION` (payload version, independent of the DB ladder). Green at v3 (R2).

## 6. Security oracles — all four execute and pass (R1)
| Closure | Assertion | Two-sided oracle |
|---|---|---|
| **F-1** canary | `test_f045_runner_healer.py:362-384`: parent-only `QA_CANARY_9f3a17`, real spawned child prints `sorted(os.environ)` | canary absent **and** `PATH` present, so a cleared env cannot pass vacuously |
| **F-2** escaping+CSP | `test_f047_evidence_v2.py:150-165`: `<img onerror><script>` logged, report rendered to disk, re-read | `&lt;img src=x` present; raw `<img`/`<script`/`onerror="` absent; CSP meta `default-src 'none'` present; tail in `<pre>` |
| **F-3** tenant refusals | `test_f052_campaign_lifecycle.py:489-501` design, `:504-520` record, `:523-543` patch; second tenant seeded | typed refusal `KeyError`/`KeyError`/`ValueError` **and** row count 0 in `campaigns`/`execution_runs`/`healing_patches` |
| **F-4** `patch_refused` | `test_f045_runner_healer.py:393-416`: 0.95-confidence diff adding `import subprocess` | 0 patch rows **and** POM sha256 unchanged **and** case result `status == "patch_refused"` |

## 7. Notes and limits
`note:` the shared cargo target reused both Rust binaries without recompiling; the `--target-dir` re-runs bind the compile to this worktree (§1).
`note:` AC-42 spawns 50 real children and dominates R1's ~10 s.
`note:` carried from wave 1 and not re-checked: `[::1]` is still not exercised (127.0.0.1/localhost are covered by construction).
`assumption:` the `--target-dir` Rust re-run stands for the brief's plain command form; both were executed and agreed (7/7, 9/9). Overturnable by the orchestrator.
`risk:` low — tree under `app/`, `crates/`, `tests/` is identical to `b00b5f6`.

**Stage statement:** AC-29..AC-54 each have a named passing test and a current receipt on `b00b5f6fa6a712597f986880065ba03535f326ec`; the four security oracles execute with two-sided oracles and pass; AC-34 asserts all seven counters with a non-zero `stale`; D-3 is closed with a negative control; WO-11 needs no edit. No criterion is red.
