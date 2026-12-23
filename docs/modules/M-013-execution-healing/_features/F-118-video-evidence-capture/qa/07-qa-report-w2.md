# F-118 Video Evidence Capture — QA wave 2 report

- Stage: `engineering-qa-engineer-wave-2` (round 2)
- Validation revision: `0d3ca18b13035311438067a0308494c47bae3f61` (executed at HEAD; HEAD later moved to `de724efc3`, which touches docs/state only — `git diff 0d3ca18b1 de724efc3 -- services/agent-orchestrator/app services/agent-orchestrator/tests` is empty). F-118 delivery commits `7a5dd9e4d` + `fe12e9198`; `git diff fe12e9198 0d3ca18b1 -- <F-118 source + oracle>` is empty, so the bytes exercised match the delivered change.
- Environment: Windows, Python 3.12, cwd `services/agent-orchestrator`, real `target/debug/qa-runner-mcp.exe`
- Scope: AC-55..AC-60 against `design/00-design-plan.md` and `qa/acceptance-map.json`; oracle file `tests/test/test_f118_video_evidence.py` plus the F-052/F-045/F-079 regression files named by the developer.
- Round-2 context: round 1 observed one intermittent `UNKNOWN` in `test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict[wrong_type]` (1 of 5 full-file runs, same content). The backend developer answered with a flag-OFF reproduction of the same runner/MCP capture flake in `test_f045_runner_healer.py::test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row`, a 40-call `McpRunnerClient` stress (0 missing counts), and an oracle re-run (`run_call_01_QmXzNHDJAEse6IY3VJnc4618`: 19 passed); no F-118 source change. This round re-ran the oracle, the regression set and lint on the new validation revision.

## Executed results

### 1. Acceptance oracle (16 mapped functions / 19 collected tests)

Command: `pytest tests/test/test_f118_video_evidence.py -q` (workdir `services/agent-orchestrator`)

Fresh runs at validation revision `0d3ca18b1`:

| Run | Receipt | Result | Exit |
|---|---|---|---|
| R1 | `run_call_00_1qWz1dnVAD2b8D8QtB2w1599` | 19 passed, 19 total (8.02 s) | 0 |
| R2 | `run_call_00_omGwp5RohGFwqXL324hm6433` | 19 passed, 19 total (6.58 s) | 0 |

Round-1 history on the prior revision `d68d261e9` (kept for the record): run 1 `run_call_00_jH94MvtmEZtbdgA3Ffyg9979` = 18 passed / 1 failed, exit 1 (`test_ac56_...` `[wrong_type]` saw `UNKNOWN`); isolated `-k wrong_type` passed (`run_call_00_IUsRmdhI6oQm3z9Lbbrd5722`); full re-runs 3–5 green (`run_call_00_2ExpUdnvvlPggCOVtTN80997`, `run_call_00_ik9vaPyOl55BHT6zBoGr6412`; direct pytest 19/19 ×2) → 4/5 green on identical content.

**Classification of the round-1 red: `flaky-suspected`** (identical build/data/target/environment produced both outcomes; not reproducible in isolation; the only failing assertion was the verdict). With `exit_code == 0`, `RunnerHealer._verdict` (`app/agents/runner_healer.py:776`) calls `derive_verdict(passed=run.passed, failed=run.failed)`, and `passed is None or failed is None` ⇒ `UNKNOWN` (`app/campaigns/verdict.py:55`): the runner occasionally returned without parseable summary counts, and the design correctly refuses to PASS on missing counts. The flag-off path itself is verified green in every fresh run this round (2/2) and in the deterministic fail-closed oracles. The intermittent summary capture lives in the pre-existing `qa-runner-mcp` seam, not in the F-118 diff; follow-up owner is the runner/backend runtime owner.

### 2. Flag-off regression

Command: `pytest tests/test/test_f052_campaign_lifecycle.py tests/test/test_f045_runner_healer.py tests/test/test_target_desktop_evidence.py tests/test/test_target_mobile_evidence.py tests/test/test_campaign_evidence_root_binding.py -q` (workdir `services/agent-orchestrator`)

- Receipt `run_call_00_81ly5EtU46DXWyR5Cqja1275`: **50 passed, 0 failed, exit 0** (7.52 s).

Extended batch including the F-080 context-compression files (their shipped-catalog oracle was aligned with the F-118 `evidence.video.*` keys in commits `afcf0ddf0` / `c31403ea5`):

Command: `pytest tests/test/test_f052_campaign_lifecycle.py tests/test/test_f045_runner_healer.py tests/test/test_target_desktop_evidence.py tests/test/test_target_mobile_evidence.py tests/test/test_campaign_evidence_root_binding.py tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q`

- Receipt `run_call_00_Qziw8KHt02XdyEWgHTXn7597`: **83 passed, 0 failed, exit 0** (36.08 s).

### 3. Lint

Command: `python -m ruff check app tests` (workdir `services/agent-orchestrator`) → `All checks passed!`, exit 0.

## Acceptance verdict (AC-55..AC-60)

| AC | Design seam | Oracle test(s) in `acceptance-map.json` | Result |
|---|---|---|---|
| AC-55 | S1/S2 — `evidence.video.enabled` bool, default false, non-secret, project scope; fail-closed reads | `test_ac55_catalog_declares_video_flag_bool_default_false_non_secret_project_scoped`, `test_ac55_project_scope_write_true_reads_true_and_fail_closed_on_bad_values` | PASS (green in R1, R2) |
| AC-56 | S1/S3/S4 — flag off/missing/wrong-type/read-error: no video args, payload untouched, no video entry, legacy profile (`command` ⇒ `PROCESS_EVIDENCE_KINDS`), classifier truth table | `test_ac56_browser_case_recognition_truth_table`, `test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict`, `test_ac56_flag_off_profile_mapping_preserves_legacy_profiles` | PASS (green in R1 and R2; round-1 intermittent `UNKNOWN` on the `wrong_type` param classified `flaky-suspected` in the `qa-runner-mcp` seam, not reproducible in R1/R2) |
| AC-57 | S4 — `--video=on` + one `--output=<tmp>` after original args; `video.webm` recorded via `EvidenceStore`, sha256 matches, temp dir removed; FAIL run also records video | `test_ac57_flag_on_browser_run_passes_video_flags_records_webm_and_cleans_temp`, `test_ac57_fail_run_with_flag_on_still_records_video_evidence`, `test_ac57_video_args_appends_once_and_keeps_existing_flags` | PASS (green in R1, R2) |
| AC-58 | S3 — flag-on browser profile `V2_KINDS + ("video",)`; missing/zero-byte/tampered video ⇒ incomplete ⇒ `UNKNOWN`; complete bundle ⇒ PASS | `test_ac58_flag_on_browser_profile_is_v2_kinds_plus_video`, `test_ac58_flag_on_browser_pass_without_video_is_unknown_and_with_video_passes`, `test_ac58_flag_on_zero_byte_video_pass_is_demoted_to_unknown`, `test_ac58_flag_on_tampered_video_is_incomplete_and_unknown` | PASS (green in R1, R2) |
| AC-59 | S3/S4 — desktop/android/ios/process cases keep profiles and never get video args/entries with flag ON | `test_ac59_flag_on_non_browser_targets_keep_profiles_and_never_record_video` | PASS (green in R1, R2) |
| AC-60 | S4 — capture failure (absent/empty `.webm`, store refusal): no crash, FAIL stays FAIL, reason logged, PASS demoted to `UNKNOWN`, store rejects traversal/symlink | `test_ac60_flag_on_capture_failure_keeps_fail_logs_reason_and_demotes_pass`, `test_ac60_flag_on_empty_webm_capture_failure_keeps_fail_and_demotes_pass`, `test_ac60_unsafe_store_write_does_not_crash_and_verdict_is_not_inverted` | PASS (green in R1, R2) |

Design consistency checks: the AC-56/NFR-1 ruling (flag off/missing/wrong-type/read-error ⇒ legacy fall-through, no browser branch) matches the tested behavior; AC-58 uses gate-side `size > 0` enforcement with `verify_bundle_dir` unchanged (design R3), exercised by the zero-byte and tampered-video oracles. F-080 regression stays green with the added `evidence.video.*` shipped keys (`run_call_00_Qziw8KHt02XdyEWgHTXn7597`).

## Observations and gaps

- `risk:` Intermittent oracle failure seen once in round 1 (1/5 full runs on `d68d261e9`): `qa-runner-mcp` occasionally returns without parseable counts so `derive_verdict` yields `UNKNOWN` on a successful probe. Not reproduced in the 2 fresh full-file runs on `0d3ca18b1`; same family reproduced flag-OFF by the developer in `test_f045_runner_healer.py::test_ac42_...` (40-call stress 0 missing counts). Follow-up owner: runner/backend runtime owner; outside the F-118 source diff.
- No browser/live UI evidence required for this backend slice; all claims rest on executed pytest receipts above.
- F-119 peer work sharing `runner_healer.py` is out of scope (`test_f119_recurrent_failure_healing.py` not part of this oracle/regression set).
- No production source, test file, design plan, or feature brief was modified by this seat; only this report was written.
