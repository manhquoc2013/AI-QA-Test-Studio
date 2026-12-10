# M-013 Execution & Healing — QA wave 2 validation report

- **Stage:** `engineering-qa-engineer-wave-2`
- **Stage verdict:** **PASS.** 98 Python cases across 10 files and 16 Rust cases across 2 targets execute green on this revision; the declared white-box gate is green (`✅ OK`, 12/12 commands, `failed: []`); AC-29..AC-54 all PASS with a named test and a receipt each; the four security oracles are real assertions and pass; and **D-3 is CLOSED**. The gate blocker recorded in the previous revision of this report (a stale schema pin in the duplicated M-010 oracle) is **fixed and re-verified** — see §0.3 and §6.
- **Revision under test:** `285b407d71414a9af1f322e0e917bc108b697359`. Every receipt in §2 was executed by this seat at that revision, with the §0.3 re-pin applied on the working tree (that file is the only source or test file this seat modified).
- **Production source modified by this seat:** **none.** `git status --porcelain` lists one test file (`services/agent-orchestrator/tests/test/test_explorer_site_model_store.py`) and this report; nothing under `app/` or `crates/*/src/`.
- **Risk:** L. **Contract of record:** `design/00-design-plan.md` rev 4 + BA rulings SCR-1/SCR-2.

## 0. What this wave changed

The developer wave returned `Blocked` on exactly two red oracle lines that encoded the pre-ruling contract, plus two Rust lints. All four were test-surface work, closed earlier in this wave. The final blocker — a second, un-repinned copy of the F-035 oracle — is closed in §0.3.

| Item | Owner per dispatch note | Action taken | Result |
|---|---|---|---|
| SCR-1 superseded assertion | this seat | `test_f045_runner_healer.py:170` flipped from `PASS == 45` to `UNKNOWN == 45` (+ `PASS == 0`), `FAIL == 5` kept; guard test `test_null_counts_and_skip_only_are_never_pass` added | green (R1) |
| Optimizer fixture (`design:25`/`:50`) | this seat | `_history`/`env` rebuilt on a **real git work tree** (`build_path`) so positive deferral is covered; negative case `test_ac53_caller_supplied_sha_defers_nothing` added | green (R2) |
| Rust lints | this seat | `needless_lifetimes` elided at `checks_http_response.rs:222`; `clone_on_copy` dropped at `:293`; `rustfmt` applied | clippy exit 0 (R11), fmt clean (R12) |
| WO-11 schema pin (AC-35) | this seat | `tests/explorer/test_site_model_store.py` needed no edit (pins at 65/150/153/154/166 already compare to `SCHEMA_VERSION`); the **duplicate** `tests/test/test_explorer_site_model_store.py` was re-pinned — §0.3 | green at v3 (R8b, R13) |

**No assertion was weakened.**

- The SCR-1 flip makes the oracle *stricter*: it now forbids the exact behaviour (`exit_code == 0` ⇒ `PASS`) that the ruling bans, and adds `PASS == 0` as a second, independent check on the same 45 rows. Verified against the diff `f5e692e65..285b407d7`: `test_f045_runner_healer.py` is `43 insertions, 1 deletion` — the single deleted line is the `assert … == 45` itself, replaced by the UNKNOWN assertion plus the `PASS == 0` guard and a new test. No assertion is removed without a stronger one taking its place.
- The optimizer change adds a two-sided F-8 oracle (caller_supplied build ⇒ nothing deferred, for both a `caller_supplied` and a `git` consumer), it does not relax one.
- The §0.3 re-pin replaces a hard-coded version literal with the build's `SCHEMA_VERSION`; the ladder, table-set and negative-control assertions are untouched, so it cannot pass vacuously (line 291 keeps a `>= 2` floor, and §5's squatter control still forces `migrate` to raise).

### 0.1 Baseline — the two reds reproduced before any edit

Both were executed first, on the handed-over tree, so the fix is evidenced against a real failure and not merely asserted:

```
pytest tests/test/test_f045_runner_healer.py -q     →  1 failed, 10 passed in 6.14s
  test_f045_runner_healer.py:170: AssertionError   assert 0 == 45
pytest tests/test/test_f047_optimizer.py -q         →  1 failed, 3 passed in 0.54s
  test_f047_optimizer.py:89: AssertionError        the minimal suite must be smaller than the full set
                                                   assert 50 < 50
```

receipts `run_call_00_5ocoqPUUVsf0GnVBO1yO5312`, `run_call_01_c96pkXfun07RWyFxE2xY3040`. Both are the same lines the developer reported, so the failure was reproduced independently rather than taken on trust.

### 0.2 One fixture defect found and fixed while rebuilding

The first rebuild of `test_ac53_pass_on_a_different_build_is_not_deferred` failed (`deferred` = all 50) because two `git init` + commit fixtures produced the **same commit sha** — identical tree, author, committer second and message. The marker file now carries the directory name, so the two repos are genuinely different builds. Without that fix the "different build" case would have silently asserted nothing.

### 0.3 Wave-2b — the duplicated F-035 oracle re-pinned (was THE gate blocker)

`services/agent-orchestrator/tests/test/test_explorer_site_model_store.py` is a second copy of the F-035 oracle (268 lines differ from the `tests/explorer/` copy; both are declared in the white-box gate). It still pinned `SCHEMA_VERSION` at the literal `2`. Reproduced RED on the handed-over tree before editing:

```
pytest tests/test/test_explorer_site_model_store.py -q      (workdir services/agent-orchestrator)
...F.                                                                    [100%]
1 failed, 4 passed in 0.56s
```
```
def test_f035_ac4_ladder_reaches_two_from_v0_and_v1_and_v2_step_is_not_if_not_exists(tmp_path):
>       assert _schema_version() == 2
E       assert 3 == 2
E        +  where 3 = _schema_version()
tests\test\test_explorer_site_model_store.py:291: AssertionError
```

The re-pin, exactly as authorized by the dispatch note — five version literals, compared to `SCHEMA_VERSION` through the file's own `_schema_version()` accessor (which already resolves `app.storage.migrations.SCHEMA_VERSION` at line 80-81, so no new import was needed):

| Line | Before | After |
|---|---|---|
| 291 | `assert _schema_version() == 2` | `assert _schema_version() >= 2` |
| 295 | `assert _migrate()(v0) == 2` | `assert _migrate()(v0) == _schema_version()` |
| 296 | `…fetchone()[0] == 2` | `…fetchone()[0] == _schema_version()` |
| 305 | `assert _migrate()(v1) == 2` | `assert _migrate()(v1) == _schema_version()` |
| 306 | `…fetchone()[0] == 2` | `…fetchone()[0] == _schema_version()` |

Two further non-executable version mentions in the **same oracle description** were stale for the same reason and were updated so the file does not document a false pin — module docstring lines 5-6 (`SCHEMA_VERSION == 2` → `SCHEMA_VERSION (build current version; >= 2)`; `(v0 -> 2, v1 -> 2)` → `(v0 -> SCHEMA_VERSION, v1 -> SCHEMA_VERSION)`), plus the inline comments on lines 293 (`# v0 -> current`) and 300 (`# v1 (M-002 data) -> current, data intact`). Nothing else in the file changed: the `set(TABLES) <= names` assertions, the `projects` row-survival check and the squatter negative control are byte-identical. No other M-010 file was touched.

Green after the edit (R13) and green inside the gate (R14). The test **function name** still says `…reaches_two…`; renaming it would break the node id that `qa/acceptance-map.json` and this report reference, so the name is left alone deliberately — see §7.

## 1. Oracle inventory

| File | Feature | AC coverage | Cases |
|---|---|---|---|
| `services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py` | F-052 | AC-29..AC-35, F-3 ×3 | 19 |
| `services/agent-orchestrator/tests/test/test_f053_verdict_rules.py` | F-053 | AC-36, AC-37 | 28 |
| `services/agent-orchestrator/tests/test/test_f053_frozen_oracle.py` | F-053 | AC-41 | 2 |
| `crates/qa-runner-mcp/tests/checks_http_response.rs` | F-053 | AC-38, AC-39, AC-40 | 7 |
| `crates/qa-runner-mcp/tests/tools_contract.rs` | F-053 | AC-41 (frozen tool shape) | 9 |
| `services/agent-orchestrator/tests/test/test_f045_runner_healer.py` | F-045 | AC-42..AC-46, F-1, F-4, **SCR-1 guard** | 12 |
| `services/agent-orchestrator/tests/test/test_f046_analyzer.py` | F-046 | AC-47..AC-50 | 7 |
| `services/agent-orchestrator/tests/test/test_f047_evidence_v2.py` | F-047 | AC-51, AC-52, AC-54, F-2 | 8 |
| `services/agent-orchestrator/tests/test/test_f047_optimizer.py` | F-047 | AC-53, **F-8 negative case** | 5 |
| `services/agent-orchestrator/tests/explorer/test_site_model_store.py` | M-010 ladder / WO-11 | AC-35, D-3 | 5 |
| `services/agent-orchestrator/tests/test/test_explorer_site_model_store.py` | M-010 duplicate / WO-11 blast radius | AC-35 (gap pin), D-3 | 5 |
| `services/agent-orchestrator/tests/test/test_storage.py` | baseline schema | storage regression guard | 7 |

Totals: **98 Python cases / 10 commands**, **16 Rust cases / 2 targets**.

BR-12 is unmocked: AC-42 spawns **50 real child processes** through the real `qa-runner-mcp` binary.

## 2. Receipts — exact commands and summaries

Python: workdir `services/agent-orchestrator`, direct runner `pytest <file> -q`, Python 3.12.3, pytest 9.2.0.
Rust: workdir repo root; the shell runs `cargo` and the summary lines are quoted verbatim.

**Every number below was re-executed by this seat at `285b407d7` in this turn** (the wave-2b re-pin is on the working tree, which is the only delta from the commit).

### R1 — healer (AC-42..AC-46, F-1, F-4, SCR-1 guard) → **exit 0**

```
pytest tests/test/test_f045_runner_healer.py -q
............                                                             [100%]
12 passed in 6.87s
```

receipt `run_call_00_t5rbMoXUCK2b1LpdSVBW1604`

### R2 — optimizer (AC-53, F-8) → **exit 0**

```
pytest tests/test/test_f047_optimizer.py -q
.....                                                                    [100%]
5 passed in 2.18s
```

receipt `run_call_03_bBZixULZZEyO77e480zj6493`

### R3 — analyzer (AC-47..AC-50) → **exit 0**

```
pytest tests/test/test_f046_analyzer.py -q
.......                                                                  [100%]
7 passed in 0.39s
```

receipt `run_call_01_0or3VoUhx3CIg96oWct98589`

### R4 — evidence v2 (AC-51, AC-52, AC-54, F-2) → **exit 0**

```
pytest tests/test/test_f047_evidence_v2.py -q
........                                                                 [100%]
8 passed in 0.25s
```

receipt `run_call_02_BULJ0byDGCsnc486QzkK5928`

### R5 — campaign lifecycle (AC-29..AC-35, F-3) → **exit 0**

```
pytest tests/test/test_f052_campaign_lifecycle.py -q
...................                                                      [100%]
19 passed in 1.00s
```

receipt `run_call_04_DbWkfFRcMZwEh6I1eiYt0252`

### R6 — frozen oracle (AC-41) → **exit 0**

```
pytest tests/test/test_f053_frozen_oracle.py -q
..                                                                       [100%]
2 passed in 0.03s
```

receipt `run_call_01_AN8MflcEDLwK2S5VXmhe5693`

### R7 — verdict rules (AC-36, AC-37) → **exit 0**

```
pytest tests/test/test_f053_verdict_rules.py -q
............................                                             [100%]
28 passed in 0.08s
```

receipt `run_call_00_DzVbCvz0OQr6M8skR9HM8081`

### R8 — storage baseline + M-010 ladder / WO-11 → **exit 0**

```
pytest tests/test/test_storage.py -q
.......                                                                  [100%]
7 passed in 0.39s
```
receipt `run_call_02_gZ0PpcJwQQGNjA6NlBIW9850`

```
pytest tests/explorer/test_site_model_store.py -q
.....                                                                    [100%]
5 passed in 0.17s
```
receipt `run_call_03_PK4W3LFkhsH74wAEdPx93520`

### R9 — Rust machine checks (AC-38, AC-39, AC-40) → **exit 0**

```
cargo test -p qa-runner-mcp --test checks_http_response
running 7 tests
test ac38_without_checks_the_response_carries_no_check_results_key ... ok
test ac38_malformed_checks_is_invalid_params ... ok
test ac38_one_http_check_yields_one_machine_result_with_status_and_detail ... ok
test ac38_wrong_json_pointer_value_is_a_fail_naming_the_pointer ... ok
test ac39_redirect_is_not_followed ... ok
test ac40_query_string_is_not_echoed_in_the_result ... ok
test ac39_https_and_remote_hosts_are_unsupported ... ok
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.33s
```

### R10 — frozen tool shape (AC-41) → **exit 0**

```
cargo test -p qa-runner-mcp --test tools_contract --release
running 9 tests
test initialize_and_tools_list_match_schema ... ok
test run_tests_invalid_params_return_32602_and_server_stays_alive ... ok
test run_tests_unspawnable_command_reports_failure_and_stays_alive ... ok
test tools_list_names_and_descriptions_match_schema ... ok
test collect_evidence_returns_artifact_paths_and_errors_on_unknown_run_id ... ok
test run_tests_reports_exit_code_counts_tails_and_evidence_dir ... ok
test unknown_method_and_unknown_tool_return_32601_and_server_stays_alive ... ok
test run_tests_without_count_pattern_omits_counts ... ok
test run_tests_timeout_kills_process_tree_with_zero_orphans ... ok
test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 2.81s
```

`--release` is required: the shared debug artefact for this target was compiled in an earlier worktree and bakes that worktree's `CARGO_MANIFEST_DIR`, so it cannot find the schema without a rebuild.

### R11 — clippy on the new/altered Rust test file → **exit 0**

```
cargo clippy -p qa-runner-mcp --all-targets -- -D warnings
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.25s
```
exit status 0 — no `error:` or `warning:` lines. (Cargo freshness: the inputs are unchanged since the compile, so the cached unit is valid.)

### R12 — rustfmt → **clean on this package**

```
cargo fmt -p qa-runner-mcp -- --check
(no output, exit 0)
```

Repo-wide `cargo fmt --all -- --check` exits 1 (see §7, last bullet): every diff is pre-existing drift in M-005/M-007 crates, and no `qa-runner-mcp` file appears in it.

### R13 — duplicated F-035 oracle, after the §0.3 re-pin → **exit 0** (was RED before the edit)

```
pytest tests/test/test_explorer_site_model_store.py -q
.....                                                                    [100%]
5 passed in 0.23s
```
receipt `run_call_04_0XW1DlmEpKBm8Dyyy2ZQ4356`

### R14 — declared white-box gate → **green, 12/12**

```
ai-kit-gate --scope white_box --module M-013
```
```
<returncode>0</returncode>
✅ OK
{
  "gated": true,
  "measured": true,
  "white_box": true,
  "black_box": false,
  "gates": {},
  "gateFindings": [],
  "subjects": 6,
```

and the twelve command receipts it recorded (`"failed": []`):

```
cargo check --workspace --all-targets                                              exit 0
cargo test -p qa-supervisor --test supervisor_lifecycle                            exit 0
pytest …/test/test_storage.py …/test/test_sop_models.py                            exit 0   pass 13  fail 0
pytest …/acceptance/test_f005… test_f006… test_f007…                               exit 0   pass 19  fail 0
pytest …/test/test_secret_masker.py                                                exit 0   pass 14  fail 0
pytest …/test_secret_masker.py …/test_ingestion.py                                 exit 0   pass 105 fail 0
pytest …/tests/test_test_architect.py                                              exit 0   pass 41  fail 0
pytest …/test_browser_coder.py …/test_self_healing.py …/test_agent_runtime_contracts.py  exit 0  pass 69  fail 0
pytest …/test_mcp_binding.py …/test_explorer_site_model_store.py …/browser/test_mcp_binding_adapter.py  exit 0  pass 41  fail 0
pytest …/test/test_storage.py                                                      exit 0   pass 7   fail 0
pytest …/acceptance/test_f027_project_lifecycle.py                                 exit 0   pass 5   fail 0
pytest …/explorer/test_api_capture_har.py …/explorer/test_site_model_store.py      exit 0   pass 27  fail 0
```

`diagnostics.white_box`: `"ran": true, "pass": true, "commands": 12, "failed": []`, `stale_expected_red: []`.

Note that the gate command carrying `test_mcp_binding.py … test_explorer_site_model_store.py …` now reports `41 passed, 0 failed`, and the one carrying `tests/explorer/test_site_model_store.py` reports `27 passed, 0 failed` — the gate itself is the independent confirmation that the §0.3 re-pin holds under its own invocation, not only under mine.

## 3. Per-criterion result — AC-29..AC-54

**26/26 PASS** on this revision. "Receipt" names the command above whose output contains the case.

| AC | Result | Test(s) executed | Receipt |
|---|---|---|---|
| AC-29 | **PASS** | `test_ac29_design_persists_campaign_with_sorted_case_set_hash`, `test_ac29_case_set_hash_is_order_insensitive` | R5 |
| AC-30 | **PASS** | `test_ac30_start_moves_designed_to_running_and_rejects_a_second_start`, `test_ac30_start_on_an_unknown_campaign_is_loud` | R5 |
| AC-31 | **PASS** | `test_ac31_record_case_result_pins_build_and_derives_verdict`, `test_ac31_exit_zero_with_failed_count_is_fail_not_pass`, `test_ac31_unknown_record_field_is_rejected_not_silently_dropped` | R5 |
| AC-32 | **PASS** | `test_ac32_resolve_build_sha_reads_this_git_workspace`, `test_ac32_resolve_build_sha_on_a_non_git_directory_is_unresolved` | R5 |
| AC-33 | **PASS** | `test_ac33_resume_reuses_pass_and_flags_fail_as_missing`, `..._when_the_build_changed`, `..._with_an_unresolved_build`, `..._ignores_history_from_a_different_case_set` | R5 |
| AC-34 | **PASS** | `test_ac34_status_reports_counts_and_aggregate_verdict` (all seven counts), `test_ac34_case_without_any_run_blocks_the_campaign_verdict` | R5 |
| AC-35 | **PASS** | `test_ac35_legacy_database_upgrades_in_place_without_losing_rows`; WO-11 pins in `test_f035_ac4_ladder_reaches_two_from_v0_and_v1_and_v2_step_is_not_if_not_exists` (**both** copies, now green at v3) | R5 + R8 + R13 |
| AC-36 | **PASS** | `test_ac36_derive_verdict_applies_the_seven_rules_in_order` (15 rows), `test_ac36_skip_only_is_never_pass_under_any_shape`; **new** `test_null_counts_and_skip_only_are_never_pass` re-pins the SCR-1 rule at the healer seam | R7 + R1 |
| AC-37 | **PASS** | `test_ac37_aggregate_verdict_priority` (11 rows), `test_ac37_aggregate_accepts_unknown_verdict_tokens_only_from_the_closed_set` | R7 |
| AC-38 | **PASS** | `ac38_without_checks_the_response_carries_no_check_results_key`, `ac38_malformed_checks_is_invalid_params`, `ac38_one_http_check_yields_one_machine_result_with_status_and_detail`, `ac38_wrong_json_pointer_value_is_a_fail_naming_the_pointer` | R9 |
| AC-39 | **PASS** | `ac39_https_and_remote_hosts_are_unsupported`, `ac39_redirect_is_not_followed` | R9 |
| AC-40 | **PASS** | `ac40_query_string_is_not_echoed_in_the_result` | R9 |
| AC-41 | **PASS** | `test_ac41_checks_is_additive_and_runner_tool_shape_is_unchanged`, `test_ac41_tools_contract_oracle_was_not_rewritten_to_fit_the_new_tool`; frozen Rust suite unchanged | R6 + R10 |
| AC-42 | **PASS** | `test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row` — 50 real children, one row each, `FAIL == 5`, `UNKNOWN == 45`, `PASS == 0` (SCR-1) | R1 |
| AC-43 | **PASS** | `test_ac43_heal_loop_stops_after_max_attempts_retries` | R1 |
| AC-44 | **PASS** | `test_ac44_high_confidence_writes_one_pending_patch_and_touches_no_source` | R1 |
| AC-45 | **PASS** | `test_ac45_confidence_boundaries_decide_the_heal_outcome` (0.649/0.65/0.849/0.85), `test_ac45_run_loop_heal_does_not_persist_a_patch_file` | R1 |
| AC-46 | **PASS** | `test_ac46_product_assertion_failure_is_never_healed` | R1 |
| AC-47 | **PASS** | `test_ac47_twenty_labelled_failures_are_classified_20_out_of_20`, `test_ac47_same_input_twice_gives_the_same_label` | R3 |
| AC-48 | **PASS** | `test_ac48_labels_point_at_evidence_whose_sha256_matches_the_file`, `test_ac48_bundle_without_evidence_raises_insufficient_evidence`, `test_ac48_evidence_file_deleted_after_recording_is_insufficient` | R3 |
| AC-49 | **PASS** | `test_ac49_locator_result_carries_the_selector_and_writes_no_source` | R3 |
| AC-50 | **PASS** | `test_ac50_product_failure_keeps_fail_and_creates_no_patch` | R3 |
| AC-51 | **PASS** | `test_ac51_full_bundle_has_trace_video_screenshot_log_with_hash_and_size`, `test_ac51_manifest_on_disk_matches_the_verified_bundle` | R4 |
| AC-52 | **PASS** | `test_ac52_report_html_is_self_contained_and_opens_offline`, `test_ac52_report_renders_without_a_screenshot_and_still_opens` | R4 |
| AC-53 | **PASS** | `test_ac53_selected_contains_every_failure_and_is_smaller_than_the_full_set` (real git build: selected 20 of 50; the 30 reusable PASS cases were not re-run), `..._without_history_the_whole_set_is_selected`, `..._pass_on_a_different_build_is_not_deferred` (two distinct git shas), `..._selection_order_is_deterministic`, **new** `test_ac53_caller_supplied_sha_defers_nothing` | R2 |
| AC-54 | **PASS** | `test_ac54_bundle_without_trace_is_incomplete`, `test_ac54_tampered_artefact_is_incomplete_not_complete`, `test_ac54_empty_case_directory_is_incomplete` | R4 |

No AC is red. Unhappy paths named by the brief are all pinned and green: `policy_blocked`→BLOCKED, timeout→INDETERMINATE, NULL counts→UNKNOWN, skip-only→INDETERMINATE, `https://`/non-loopback→UNSUPPORTED, malformed `checks`→`-32602`, missing evidence→`insufficient_evidence`, bundle gap→`incomplete`, foreign case→`KeyError`, foreign run→`ValueError`.

## 4. Security oracles — audited as real assertions, all green

Each was read at source and judged on whether it could fail for the reason it names. All four are genuine, and each carries a second, independent observation beyond the primary one. They were also executed by node id this turn, so the receipt names the oracle and not just its file.

| Closure | Assertion (file:line) | Why it can fail honestly | Result |
|---|---|---|---|
| **F-1** env canary | `test_f045_runner_healer.py:362` — parent-only `QA_CANARY_9f3a17` set with `monkeypatch`; `_env()` must stay inside the allowlist; then a **real spawned child** prints `sorted(os.environ)`; canary absent, `PATH` present | Two oracles: the client's built env **and** the child's actual environment. The `PATH` assertion is a positive control — an empty/cleared environment cannot pass it vacuously | **PASS** (`run_call_01_azLOUB1Ycgvge2qQEQN47048`) |
| **F-2** report escaping + CSP | `test_f047_evidence_v2.py:150` — payload `<img src=x onerror=alert(1)><script>alert(2)</script>` recorded as a real log artefact, report rendered to disk and re-read | Escaped form present (`&lt;img src=x`), raw `<img`/`<script` absent, `onerror="` absent, `http-equiv="Content-Security-Policy"` + `default-src 'none'` present, tail inside `<pre>` | **PASS** (same receipt) |
| **F-3** cross-project refusal | `test_f052_campaign_lifecycle.py:380/395/414` — design / record / patch each hit with a second tenant seeded in the same DB | Typed refusal (`KeyError`/`KeyError`/`ValueError`) **and** a row-count oracle on the table it would have written (`campaigns`=0, `execution_runs`=0, `healing_patches`=0) | **PASS** (`run_call_00_Wyionm5pzhlzaftjE2Qp5247`, 3/3) |
| **F-4** code-adding proposal | `test_f045_runner_healer.py:393` — a 0.95-confidence proposal whose `new_source` adds `import subprocess` | Three oracles: zero `healing_patches` rows, the POM's sha256 unchanged, and the case result records `patch_refused` | **PASS** (`run_call_01_azLOUB1Ycgvge2qQEQN47048`) |

All four are assertions, not smoke tests: each was checked for a way it could fail, and F-1/F-3/F-4 additionally leave persisted state (child environment, table row counts, file hash) that a stubbed implementation could not fake.

## 5. D-3 — **CLOSED**

**Yes, D-3 is closed.** `migrate()` on a v0 and on a v1 database completes to v3 and no longer raises `no such table: execution_runs`.

Evidence, `tests/explorer/test_site_model_store.py:149-176`:

```
migrate(v0) == SCHEMA_VERSION                 # :153
current_version(v0) == SCHEMA_VERSION         # :154
set(TABLES) <= v0_tables                      # :156 — the base schema is really there
migrate(v1) == SCHEMA_VERSION                 # :166
_count(v1, "projects") == 1                   # :167 — rows survive the upgrade
```

and a negative control at `:171-176`: a database squatting a bogus `site_models` table still raises `sqlite3.OperationalError`, so `migrate` did not become a no-op to make the ladder pass.

Source cause, read this turn: `app/storage/db.py:205-208` — `ensure_campaign_columns` returns early when `execution_runs` is absent ("A v0 database migrates straight to v3 before the §4.1 base exists; initialize_schema adds execution_runs (and these columns) later"), which is the exact defect that produced the `no such table` crash. The v3 step is delegated to `ensure_campaign_schema` (`db.py:215`), which is idempotent (`CREATE … IF NOT EXISTS` + a `PRAGMA table_info` guard), so re-running it on a legacy DB changes nothing.

Receipts: R8 (`5 passed`, exit 0) and R13 (`5 passed`, exit 0, on the duplicate ladder oracle, which exercises the same v0 and v1 ladders against the same `migrate`). Wave 1 recorded `1 failed, 4 passed`; the delta is the early return above, and it holds under test.

## 6. WO-11 — schema pin (AC-35) — **satisfied in both copies**

- **WO-11's named file**, `services/agent-orchestrator/tests/explorer/test_site_model_store.py`, carries no literal `== 2`. The ladder pins compare to `SCHEMA_VERSION` (lines 65, 150, 153, 154, 166) and the file is green at v3 (R8b).
- **The blast radius** named in `design/00-design-plan.md:30` — the duplicated oracle `services/agent-orchestrator/tests/test/test_explorer_site_model_store.py` — is now re-pinned at lines 291, 295, 296, 305, 306 (§0.3), certified green by this seat (R13) and independently by the declared gate (R14, 41 passed within that command).

The two files are not the same oracle (268 lines apart) and both are declared in the white-box gate, so both needed the pin. No literal version pin remains in either copy; the only numeric `2` left in the AC-35 case is the `>= 2` floor at line 291, which exists to stop the `== SCHEMA_VERSION` comparisons from passing vacuously at a 0/1-version build.

## 7. Findings, notes and limits

- **No product defect found under `app/` or `crates/*/src/`.** Every red this wave produced in the M-013 suite was in an oracle line the BA ruling superseded or a stale schema pin in a test; both classes are now correct. Nothing under `app/` was touched.
- **The gate blocker recorded in the previous revision of this report is CLOSED.** `ai-kit-gate --scope white_box --module M-013` returns `✅ OK`, `white_box: true`, 12 commands, `failed: []`, `stale_expected_red: []` (R14). Nothing red remains outside M-013's scope in that gate.
- `note:` the AC-35 case name in the duplicate oracle still reads `…reaches_two…` while it now asserts the current version. The name was deliberately not changed: the node id is referenced by `qa/acceptance-map.json`, this report and prior wave receipts, and renaming it is pure churn with a broken-reference risk. Recommendation for F-035's owner: rename in a wave that can update the map in the same change.
- `note:` AC-42 spawns 50 real child processes per invocation; the healer file takes ~5-7 s.
- `note:` `test_ac53-pass_on_a_different_build_is_not_deferred` depends on `git` being on `PATH` and able to commit in a temp directory. The fixture passes `-c user.email`/`-c user.name` explicitly, so it does not depend on the user's global config.
- `note:` `[::1]` is still not exercised (no IPv6 bind in the harness); `127.0.0.1` and `localhost` are covered by construction.
- `note:` `qa/acceptance-map.json` maps one representative test per AC and was not invalidated — every declared `test_name` still exists. The cases added in this wave are extra coverage, not replacements, so the map needs no edit.
- `note:` lint evidence on the altered Rust file: `cargo clippy -p qa-runner-mcp --all-targets -- -D warnings` exits 0, and `cargo fmt -p qa-runner-mcp -- --check` is clean (no output, exit 0). Repo-wide `cargo fmt --all -- --check` exits 1, but every diff is pre-existing drift in crates M-005/M-007 committed — `qa-core-py/src/{json.rs, lib.rs, sha256.rs}`, `qa-core-py/tests/{contract_shape.rs, workspace_contract.rs}`, `qa-supervisor/{src/bin/sup_helper.rs, src/lib.rs, tests/supervisor_lifecycle.rs}`, `qa-workspace-mcp/src/main.rs` — all clean in `git status` and untouched by this module. **No `qa-runner-mcp` file appears in that diff.** Reported, not fixed: it belongs to those modules, and `ai-kit-gate` does not include `cargo fmt` in its command set.
- `note:` `tests/test/test_explorer_site_model_store.py:246` carries a pre-existing Pyright `reportArgumentType` hint (`set(value)` where `value` may be `None`), untouched by this wave; Python's declared typecheck is `NONE` for this project, so it is not a gate.
- `assumption:` the SCR-1 guard exercises the private `RunnerHealer._verdict` seam in addition to the public `derive_verdict`, because that is the exact line the ruling bans. Overturnable by the solution designer if the verdict should be observed only through `run_campaign`.
- `risk:` the `import subprocess` lint fixes are cosmetic; `checks_http_response.rs` semantics are unchanged, confirmed by the 7/7 green run after `rustfmt`.

## 8. Stage statement

The delivered build is verified independently of the developer's claims. On `285b407d7` with the §0.3 re-pin: **98 Python cases across 10 files** and **16 Rust cases across 2 cargo targets** execute green; clippy exits 0 and rustfmt is clean on the altered Rust file; **the declared white-box gate is green (12/12 commands, `failed: []`)**; AC-29..AC-54 each have a named passing test and a receipt (26/26); the four security oracles are real assertions and pass, each executed by node id; and **D-3 is closed**, with a negative control proving the migration did not become a no-op and the source cause identified at `db.py:205-208`.

The one gate blocker from the previous revision of this report — the stale `SCHEMA_VERSION == 2` pin in the duplicated M-010 oracle — is fixed exactly as the dispatch note authorized (five literals at lines 291/295/296/305/306 plus two stale docstring mentions), certified by a red-before/green-after pair and by the gate's own invocation. **No M-013 criterion changed, and no production source was touched.** The stage is recordable as **Pass**.
