# M-013 Execution & Healing — QA wave 2 validation report

- **Stage:** `engineering-qa-engineer-wave-2`
- **Stage verdict:** **PASS** — 94 Python cases across 9 files and 16 Rust cases across 2 targets execute green on this revision; AC-29..AC-54 all PASS; D-3 is **CLOSED**.
- **Revision under test:** `dd0c043c12f5589f534a14d578fa5594f61c03ff` plus this seat's uncommitted test-surface edits (2 files, all under `tests/`).
- **Production source modified by this seat:** **none**. `git status --porcelain -- services/agent-orchestrator/app crates` is empty; the working tree carries only the two test files below (+152/−29) and this report (untracked).
- **Risk:** L. **Contract of record:** `design/00-design-plan.md` rev 4 + BA rulings SCR-1/SCR-2 + security SEC-M13-02/SEC-M13-07.

## 0. What changed since wave 1

### 0.1 Baseline reproduced before any edit

The six campaign-lifecycle reds the dispatch note predicted were reproduced first, on the handed-over tree, so the fix is evidenced against a real failure:

```
pytest tests/test/test_f052_campaign_lifecycle.py -q
13 passed, 6 failed in 1.22s
FAILED ...::test_ac31_record_case_result_pins_build_and_derives_verdict
FAILED ...::test_ac33_resume_reuses_pass_and_flags_fail_as_missing
FAILED ...::test_ac33_resume_marks_every_pass_stale_when_the_build_changed
FAILED ...::test_ac33_resume_with_an_unresolved_build_reuses_nothing
FAILED ...::test_ac33_resume_ignores_history_from_a_different_case_set
FAILED ...::test_ac34_status_reports_counts_and_aggregate_verdict
```
receipt `run_call_00_9kyEivGBGMFbShGMTL2l8846`.

`tests/test/test_f047_optimizer.py` was **not** re-run pre-edit in this pass; its `:117`/`:118` red is the same root cause (a PASS recorded without a bundle derives UNKNOWN, so nothing defers and `len(selected) < 50` fails) and is corroborated by the archived attempt-4 receipt. After the fixture re-seed it is 5/5 green (R2) — recorded here as a stated gap, not as a reproduced baseline.

### 0.2 Carry-over items from wave 1 (unchanged this pass, still green)

| Item | Status this revision |
|---|---|
| SCR-1 oracle flip at `test_f045_runner_healer.py:170` (`UNKNOWN == 45`, `PASS == 0`) | green (R1) |
| Optimizer fixture rebuilt on a real git work tree + F-8 negative case | green (R2) |
| Rust lints (`checks_http_response.rs`), `rustfmt` | clippy exit 0 (R12), fmt clean (R13) |
| WO-11 schema pin (AC-35) | **No edit needed** — no literal `== 2`; pins compare to `SCHEMA_VERSION` (R8b) |

### 0.3 Fixture re-seed for the unconditional PASS gate (SEC-M13-02)

The backend developer closed SEC-M13-02 in `app/campaigns/service.py`: `_gate_pass` is now **unconditional** — a PASS with no `evidence_dir`, no `run_id`, or an incomplete/tampered bundle records **UNKNOWN**, and `_current_case_set_hash` re-derives the pinned hash at record time (SEC-M13-07). That is the correct hardening; **this seat did not weaken it and did not touch `app/`**.

The legacy fixtures seeded PASS rows with no bundle, so seven sites went red. They are re-seeded with a **real `EvidenceStore` bundle** — `record_text` over the case's required kinds (`V2_KINDS`, because a fixture case carries an empty payload and therefore has the browser profile) — passing both `run_id=` and `evidence_dir=store.case_dir(...)`:

| File | Sites re-seeded |
|---|---|
| `tests/test/test_f052_campaign_lifecycle.py` | new `evidence` fixture + `_bundle()` helper; `_history()` (covers AC-33/AC-34), `test_ac31_record_case_result_pins_build_and_derives_verdict`, `test_ac34_status_reports_counts_and_aggregate_verdict` (re-run at `:291`), `test_ac34_case_without_any_run_blocks_the_campaign_verdict` |
| `tests/test/test_f047_optimizer.py` | new `evidence` fixture + `_bundle()` helper; `_history()` and the caller-supplied-sha loop at `:168` |

The re-seed changes no assertion. It restores the fixtures' intent ("this run is a PASS") under the stricter gate.

**Closure oracle added** (selectable with `-k pass_without_evidence`): `test_sec_m13_02_pass_without_evidence_records_unknown_and_is_not_reused` in `test_f052_campaign_lifecycle.py`. It records a PASS with `passed=2, failed=0, exit_code=0` and **no bundle**, then asserts (a) the returned verdict is `UNKNOWN`, (b) the **stored row** is `UNKNOWN` and its `summary_text` names the missing evidence, and (c) `resume()` on a fresh campaign over the same build lists the case as `missing`, never `reused`. That is a two-sided oracle: the re-seeded AC-33 tests prove a complete bundle still yields a reusable PASS, so the gate cannot pass this oracle by rejecting everything.

`test_f3_foreign_run_is_refused_by_insert_healing_patch` (`:497`) still records a bundle-less run. Deliberate: its oracle is the typed refusal of a **foreign** `run_id` (`ValueError`) plus zero `healing_patches` rows, and it asserts nothing about the verdict, so the run's status is irrelevant to it.

## 1. Oracle inventory

| File | Feature | AC coverage | Cases |
|---|---|---|---|
| `services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py` | F-052 | AC-29..AC-35, F-3 ×3, **SEC-M13-02 closure** | 20 |
| `services/agent-orchestrator/tests/test/test_f053_verdict_rules.py` | F-053 | AC-36, AC-37 | 28 |
| `services/agent-orchestrator/tests/test/test_f053_frozen_oracle.py` | F-053 | AC-41 | 2 |
| `crates/qa-runner-mcp/tests/checks_http_response.rs` | F-053 | AC-38, AC-39, AC-40 | 7 |
| `crates/qa-runner-mcp/tests/tools_contract.rs` | F-053 | AC-41 (frozen tool shape) | 9 |
| `services/agent-orchestrator/tests/test/test_f045_runner_healer.py` | F-045 | AC-42..AC-46, F-1, F-4, SCR-1 guard | 12 |
| `services/agent-orchestrator/tests/test/test_f046_analyzer.py` | F-046 | AC-47..AC-50 | 7 |
| `services/agent-orchestrator/tests/test/test_f047_evidence_v2.py` | F-047 | AC-51, AC-52, AC-54, F-2 | 8 |
| `services/agent-orchestrator/tests/test/test_f047_optimizer.py` | F-047 | AC-53, F-8 negative case | 5 |
| `services/agent-orchestrator/tests/explorer/test_site_model_store.py` | M-010 ladder / WO-11 | AC-35, D-3 | 5 |
| `services/agent-orchestrator/tests/test/test_storage.py` | baseline schema | storage regression guard | 7 |

BR-12 is unmocked: AC-42 spawns **50 real child processes** through the real `qa-runner-mcp` binary.

## 2. Receipts — exact commands and summaries

Python: workdir `services/agent-orchestrator`, direct runner `pytest <file> -q`, Python 3.12.3 / pytest 9.2.0.
Rust: workdir repo root, cargo 1.96.0.

### R1 — healer (AC-42..AC-46, F-1, F-4, SCR-1 guard) → **exit 0**
```
pytest tests/test/test_f045_runner_healer.py -q
............                                                             [100%]
12 passed in 5.35s
```
receipt `run_call_00_RdMM30gC9izY6Ami6ChU1002`

### R2 — optimizer (AC-53, F-8) → **exit 0**
```
pytest tests/test/test_f047_optimizer.py -q
.....                                                                    [100%]
5 passed in 3.70s
```
receipt `run_call_00_M2YJgtHumIdOiR95HnLg4555`

### R3 — analyzer (AC-47..AC-50) → **exit 0**
```
pytest tests/test/test_f046_analyzer.py -q
.......                                                                  [100%]
7 passed in 0.33s
```
receipt `run_call_01_WRgrBEJNWOlUKOyYCJBj0539`

### R4 — evidence v2 (AC-51, AC-52, AC-54, F-2) → **exit 0**
```
pytest tests/test/test_f047_evidence_v2.py -q
........                                                                 [100%]
8 passed in 0.70s
```
receipt `run_call_02_8tD84yUzJOSMpvAVpLQo8173`

### R5 — campaign lifecycle (AC-29..AC-35, F-3, SEC-M13-02) → **exit 0**
```
pytest tests/test/test_f052_campaign_lifecycle.py -q
....................                                                     [100%]
20 passed in 1.24s
```
receipt `run_call_00_ET_0HNtYwmCrOuj3ay5nTV8658`

### R6 — frozen oracle (AC-41) → **exit 0**
```
pytest tests/test/test_f053_frozen_oracle.py -q
..                                                                       [100%]
2 passed in 0.04s
```
receipt `run_call_04_Zj87zEZuFPREZE5bsGC77936`

### R7 — verdict rules (AC-36, AC-37) → **exit 0**
```
pytest tests/test/test_f053_verdict_rules.py -q
............................                                             [100%]
28 passed in 0.08s
```
receipt `run_call_03_qjntwh5WVX8Rf2NQvnzn0429`

### R8 — storage baseline → **exit 0**
```
pytest tests/test/test_storage.py -q
.......                                                                  [100%]
7 passed in 0.72s
```
receipt `run_call_01_JqHwcA31UZGrrylJjyEV0985`

### R8b — M-010 ladder / WO-11 (AC-35, D-3) → **exit 0**
```
pytest tests/explorer/test_site_model_store.py -q
.....                                                                    [100%]
5 passed in 0.19s
```
receipt `run_call_00_J7jSzB9hVjpZZkmG1jvL9457`

### R9 — the seven acceptance files together (dispatch item 1) → **exit 0**
```
pytest tests/test/test_f045_runner_healer.py tests/test/test_f046_analyzer.py \
       tests/test/test_f047_optimizer.py tests/test/test_f047_evidence_v2.py \
       tests/test/test_f052_campaign_lifecycle.py tests/test/test_f053_verdict_rules.py \
       tests/test/test_f053_frozen_oracle.py -q
........................................................................ [ 87%]
..........                                                               [100%]
82 passed in 10.02s
```
receipt `run_call_00_q6CQvDBdseFgqDSsos2J9092`; re-confirmed with `-v` (`collected 82 items` → `82 passed in 10.10s`, receipt `run_call_00_QeXaw9Qh6YvDJguZmLyK3833`). Per-file arithmetic: 12 + 7 + 5 + 8 + 20 + 28 + 2 = 82.

### R10 — Rust machine checks (AC-38, AC-39, AC-40) → **exit 0**
```
cargo test -p qa-runner-mcp --test checks_http_response
running 7 tests
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.32s
```

### R11 — frozen tool shape (AC-41) → **exit 0**
```
cargo test -p qa-runner-mcp --test tools_contract --release
running 9 tests
test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 2.79s
```
`--release` is required: the shared debug artefact for this target can carry a `CARGO_MANIFEST_DIR` from another worktree and then cannot find the schema without a rebuild.

### R12 — clippy on the Rust test file → **exit 0**
```
cargo clippy -p qa-runner-mcp --all-targets -- -D warnings
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.18s
```
exit 0 with no `error:` or `warning:` line.

### R13 — rustfmt → **clean**
```
cargo fmt -p qa-runner-mcp -- --check
FMT_CLEAN
```

### R14 — project white-box gate (dispatch item 3) → **OK**
```
ai-kit-gate --scope white_box --module M-013
<returncode>0</returncode>
✅ OK
{"gated": true, "measured": true, "white_box": true, "black_box": false,
 "subjects": 6, "gateFindings": [], "results": {"white_box": [ ... 12 commands ... ]}}
diagnostics.white_box: { "ran": true, "pass": true, "commands": 12, "failed": [], "stale_expected_red": [] }
```
All 12 declared commands `"ok": true` — `cargo check --workspace --all-targets`, `cargo test -p qa-supervisor --test supervisor_lifecycle`, and ten pytest groups (13, 19, 14, 105, 41, 69, 41, 7, 5 and 27 cases).

### R15 — SEC-M13-02 closure oracle → **exit 0**
```
pytest tests/test/test_f052_campaign_lifecycle.py -q -k pass_without_evidence
.                                                                        [100%]
1 passed, 19 deselected in 0.79s
```
receipt `run_call_01_YiqUvkj6B9RKv2I4sMLX5586`

### R16 — four security oracles, targeted → **exit 0**
```
pytest tests/test/test_f045_runner_healer.py tests/test/test_f047_evidence_v2.py \
       tests/test/test_f052_campaign_lifecycle.py -q -k "f1_canary or f2_injected or f3_ or f4_proposal"
......                                                                   [100%]
6 passed, 34 deselected in 0.54s
```
receipt `run_call_02_M7MKFHZaE1I4faD9IRBm9540`

## 3. Per-criterion result — AC-29..AC-54

Every row is green on this revision. "Receipt" names the command above whose output contains the case.

| AC | Result | Test(s) executed | Receipt |
|---|---|---|---|
| AC-29 | **PASS** | `test_ac29_design_persists_campaign_with_sorted_case_set_hash`, `test_ac29_case_set_hash_is_order_insensitive` | R5 |
| AC-30 | **PASS** | `test_ac30_start_moves_designed_to_running_and_rejects_a_second_start`, `test_ac30_start_on_an_unknown_campaign_is_loud` | R5 |
| AC-31 | **PASS** | `test_ac31_record_case_result_pins_build_and_derives_verdict`, `test_ac31_exit_zero_with_failed_count_is_fail_not_pass`, `test_ac31_unknown_record_field_is_rejected_not_silently_dropped` | R5 |
| AC-32 | **PASS** | `test_ac32_resolve_build_sha_reads_this_git_workspace`, `test_ac32_resolve_build_sha_on_a_non_git_directory_is_unresolved` | R5 |
| AC-33 | **PASS** | `test_ac33_resume_reuses_pass_and_flags_fail_as_missing`, `..._when_the_build_changed`, `..._with_an_unresolved_build`, `..._ignores_history_from_a_different_case_set` | R5 |
| AC-34 | **PASS** | `test_ac34_status_reports_counts_and_aggregate_verdict` (all seven counts), `test_ac34_case_without_any_run_blocks_the_campaign_verdict`, plus the **SEC-M13-02** oracle (`UNKNOWN` not reusable) | R5 + R15 |
| AC-35 | **PASS** | `test_ac35_legacy_database_upgrades_in_place_without_losing_rows`; WO-11 pins in `test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips` | R5 + R8b |
| AC-36 | **PASS** | `test_ac36_derive_verdict_applies_the_seven_rules_in_order` (15 rows), `test_ac36_skip_only_is_never_pass_under_any_shape`, `test_null_counts_and_skip_only_are_never_pass` | R7 + R1 |
| AC-37 | **PASS** | `test_ac37_aggregate_verdict_priority` (11 rows), `test_ac37_aggregate_accepts_unknown_verdict_tokens_only_from_the_closed_set` | R7 |
| AC-38 | **PASS** | `ac38_without_checks_the_response_carries_no_check_results_key`, `ac38_malformed_checks_is_invalid_params`, `ac38_one_http_check_yields_one_machine_result_with_status_and_detail`, `ac38_wrong_json_pointer_value_is_a_fail_naming_the_pointer` | R10 |
| AC-39 | **PASS** | `ac39_https_and_remote_hosts_are_unsupported`, `ac39_redirect_is_not_followed` | R10 |
| AC-40 | **PASS** | `ac40_query_string_is_not_echoed_in_the_result` | R10 |
| AC-41 | **PASS** | `test_ac41_checks_is_additive_and_runner_tool_shape_is_unchanged`, `test_ac41_tools_contract_oracle_was_not_rewritten_to_fit_the_new_tool`; frozen Rust suite unchanged | R6 + R11 |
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
| AC-53 | **PASS** | `test_ac53_selected_contains_every_failure_and_is_smaller_than_the_full_set` (now a real git build: selected 20 of 50 cases; the 30 reusable PASS cases were not re-run), `..._without_history_the_whole_set_is_selected`, `..._pass_on_a_different_build_is_not_deferred` (two distinct git shas), `..._selection_order_is_deterministic`, `test_ac53_caller_supplied_sha_defers_nothing` | R2 |
| AC-54 | **PASS** | `test_ac54_bundle_without_trace_is_incomplete`, `test_ac54_tampered_artefact_is_incomplete_not_complete`, `test_ac54_empty_case_directory_is_incomplete`; now also enforceable end-to-end at the campaign seam (SEC-M13-02, R15) | R4 + R15 |

Unhappy paths named by the brief are all pinned and green: `policy_blocked`→BLOCKED, timeout→INDETERMINATE, NULL counts→UNKNOWN, skip-only→INDETERMINATE, `https://`/non-loopback→UNSUPPORTED, malformed `checks`→`-32602`, missing evidence→`insufficient_evidence`, bundle gap→`incomplete`, foreign case→`KeyError`, foreign run→`ValueError`, bundle-less PASS→UNKNOWN (not reusable).

## 4. Security oracles — audited as real assertions, all green

Each was read at source and judged on whether it could fail for the reason it names. All four are genuine, and each carries a second, independent observation beyond the primary one.

| Closure | Assertion (file:line) | Why it can fail honestly | Result |
|---|---|---|---|
| **F-1** env canary | `test_f045_runner_healer.py:362` — parent-only `QA_CANARY_9f3a17` set with `monkeypatch`; `_env()` must stay inside `_ENV_ALLOWLIST`; then a **real spawned child** prints `sorted(os.environ)`; canary absent, `PATH` present | Two oracles: the client's built env **and** the child's actual environment. The `PATH` assertion is a positive control — an empty/cleared environment cannot pass it vacuously | **PASS** (R1, R16) |
| **F-2** report escaping + CSP | `test_f047_evidence_v2.py:150` — payload `<img src=x onerror=alert(1)><script>alert(2)</script>` recorded as a real log artefact, report rendered to disk and re-read | Escaped form present (`&lt;img src=x`), raw `<img`/`<script` absent, `onerror="` absent, `http-equiv="Content-Security-Policy"` + `default-src 'none'` present, tail inside `<pre>` | **PASS** (R4, R16) |
| **F-3** cross-project refusal | `test_f052_campaign_lifecycle.py:463/478/497` — design / record / patch each hit with a second tenant seeded in the same DB | Typed refusal (`KeyError`/`KeyError`/`ValueError`) **and** a row-count oracle on the table it would have written (`campaigns`=0, `execution_runs`=0, `healing_patches`=0) | **PASS** (R5, R16) |
| **F-4** code-adding proposal | `test_f045_runner_healer.py:393` — a 0.95-confidence proposal whose `new_source` adds `import subprocess` | Three oracles: zero `healing_patches` rows, the POM's sha256 unchanged, and the case result records `patch_refused` | **PASS** (R1, R16) |

## 5. D-3 — **CLOSED**

**Yes, D-3 is closed.** `migrate()` on a v0 and on a v1 database completes to `SCHEMA_VERSION` and no longer raises `no such table: execution_runs`.

Evidence, `tests/explorer/test_site_model_store.py`:

```
assert migrate(v0) == SCHEMA_VERSION          # :153
assert current_version(v0) == SCHEMA_VERSION  # :154
assert set(TABLES) <= v0_tables               # :156 — the base schema is really there
assert migrate(v1) == SCHEMA_VERSION          # :166
assert _count(v1, "projects") == 1            # :167 — rows survive the upgrade
```

Negative control at `:171-176`: a database squatting a bogus `site_models` table still raises `sqlite3.OperationalError`, so `migrate` did not become a no-op to make the ladder pass.

Receipt R8b: `5 passed`, exit 0. Wave 1 recorded this file as `1 failed, 4 passed`; the delta is the developer's `ensure_campaign_columns` early return when `execution_runs` is absent, and it holds under test.

## 6. WO-11 — schema pin (AC-35) — **satisfied, no edit**

`services/agent-orchestrator/tests/explorer/test_site_model_store.py` carries no literal `== 2`. Every ladder pin compares to `SCHEMA_VERSION` (`:65`, `:150`, `:153`, `:154`, `:166`), and the file is green at v3 (R8b). Editing it would have been churn against a satisfied work order.

## 7. Findings, notes and limits

- **No product defect found this round.** The seven reds were fixture sites written against the pre-SEC-M13-02 gate; the gate itself is correct and was not weakened. Nothing under `app/` was touched.
- `note:` `tests/test/test_f047_optimizer.py` baseline was not re-run pre-edit (§0.1); the fix is evidenced by 5/5 green after re-seed.
- `note:` AC-42 spawns 50 real child processes per invocation; the healer file takes ~5 s.
- `note:` `test_ac53_pass_on_a_different_build_is_not_deferred` depends on `git` being on `PATH`; the fixture passes `-c user.email`/`-c user.name`, so it does not depend on global git config.
- `note:` `[::1]` is still not exercised (no IPv6 bind in the harness); `127.0.0.1` and `localhost` are covered by construction.
- `note:` `test_f3_foreign_run_is_refused_by_insert_healing_patch` intentionally seeds a bundle-less run; its oracle is the foreign-run refusal, not the verdict (§0.3).
- `note:` `qa/acceptance-map.json` maps one representative test per AC and was not invalidated — every declared `test_name` still exists. The added SEC-M13-02 oracle is extra coverage, so the map needs no edit.
- `assumption:` the SCR-1 guard exercises the private `RunnerHealer._verdict` seam in addition to the public `derive_verdict`, because that is the exact line (`runner_healer.py` `if run.exit_code == 0: return PASS`) the ruling bans. Overturnable by the solution designer if the verdict should be observed only through `run_campaign`.
- `risk:` the `import subprocess` lint fixes are cosmetic; `checks_http_response.rs` semantics are unchanged, confirmed by the 7/7 green run and clippy/fmt after the edits.

## 8. Stage statement

The delivered build is verified independently of the developer's claims on `dd0c043c1` + this seat's test-surface edits: 94 Python cases across 9 files and 16 Rust cases across 2 targets execute green; the project white-box gate passes with 12/12 commands; clippy exits 0 and `cargo fmt --check` is clean; AC-29..AC-54 each have a named passing test and a receipt; the four security oracles are real assertions and pass; the SEC-M13-02 closure oracle proves a bundle-less PASS is UNKNOWN and never reused; and D-3 is closed with a negative control proving the migration did not become a no-op.
