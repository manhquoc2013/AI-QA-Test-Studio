---
module: M-013
feature: F-118
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
validation_revision: 2af5907b01812b12ccd9f0d98ed3b9dd0050011f
verdict: Pass
depends-on: design/00-design-plan.md; qa/acceptance-map.json; qa/07-qa-report-w1.md; dev/05-dev-w1-F-118-video-evidence-capture.md
---

# F-118 Video Evidence Capture — QA wave 2 report

- Stage: `engineering-qa-engineer-wave-2` (round 3; re-dispatch after the worktree-cleanliness stop)
- Validation revision: `2af5907b01812b12ccd9f0d98ed3b9dd0050011f` = current HEAD of the shared worktree. Handed-over F-118 delivery commits `7a5dd9e4d` + `fe12e9198`; `git diff --stat fe12e9198 HEAD -- <the 6 F-118 files>` is empty, and `git log --oneline -- services/agent-orchestrator/tests/test/test_f118_video_evidence.py` shows only `7a5dd9e4d`, so the bytes exercised match the delivered change.
- Environment: Windows, Python 3.12, workdir `services/agent-orchestrator`, real `target/debug/qa-runner-mcp.exe`.
- Scope: AC-55..AC-60 against `design/00-design-plan.md` and `qa/acceptance-map.json` (16 mapped test functions / 19 collected tests); regression files named by the developer (F-052/F-045/F-079); lint.
- Round context: previous round (on `0d3ca18b1`) observed 19 passed twice; round 1 had one intermittent `UNKNOWN` on the AC-56 `wrong_type` param classified `flaky-suspected` in the pre-existing `qa-runner-mcp` summary-capture seam (design R4). This round re-ran the exact oracle twice, the regression set and lint on `2af5907b0`.

## Executed results

### 1. Acceptance oracle (16 mapped functions / 19 collected tests)

Command (workdir `services/agent-orchestrator`): `python -m pytest tests/test/test_f118_video_evidence.py -q`
(invoked through `test_runner` as `pytest tests/test/test_f118_video_evidence.py -q`)

| Run | Receipt | Result | Exit |
|---|---|---|---|
| R1 | `run_call_00_o2qLYhsSP2722Iqpz5eF8134` | 19 passed, 19 total (4.77 s) | 0 |
| R2 (fresh, determinism check) | `run_call_00_UXVKUkAC5Hy8mbymGrYt6647` | 19 passed, 19 total (4.99 s) | 0 |

Both runs are green on identical content on the current HEAD; the AC-56 `wrong_type` intermittent `UNKNOWN` seen in round 1 (prior revision `d68d261e9`, 1/5 runs) did not reproduce here. Classification remains `flaky-suspected` in the pre-existing `qa-runner-mcp` summary-count capture seam (`app/campaigns/verdict.py:55` maps missing counts with `exit_code == 0` to `UNKNOWN`), not an F-118 defect; the developer reproduced the same family flag-OFF in `test_f045_runner_healer.py::test_ac42_...`.

### 2. Regression files named by the developer

Command (workdir `services/agent-orchestrator`): `pytest tests/test/test_f052_campaign_lifecycle.py tests/test/test_f045_runner_healer.py tests/test/test_target_desktop_evidence.py tests/test/test_target_mobile_evidence.py tests/test/test_campaign_evidence_root_binding.py -q`

- Receipt `run_call_00_NuFCXW9BpOT7iAKAvvu12660`: **50 passed, 0 failed, exit 0** (8.47 s).

### 3. Lint

Command (workdir `services/agent-orchestrator`): `python -m ruff check app tests` → `All checks passed!`, exit 0.

## Acceptance verdict (AC-55..AC-60)

| AC | Design seam | Oracle test(s) in `acceptance-map.json` | Result |
|---|---|---|---|
| AC-55 | S1/S2 — `evidence.video.enabled` bool, default false, non-secret, project scope; fail-closed reads | `test_ac55_catalog_declares_video_flag_bool_default_false_non_secret_project_scoped`, `test_ac55_project_scope_write_true_reads_true_and_fail_closed_on_bad_values` | PASS (R1, R2) |
| AC-56 | S1/S3/S4 — flag off/missing/wrong-type/read-error: argv unchanged, payload untouched, no video entry, legacy profile (`command` ⇒ `PROCESS_EVIDENCE_KINDS`), classifier truth table | `test_ac56_browser_case_recognition_truth_table`, `test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict`, `test_ac56_flag_off_profile_mapping_preserves_legacy_profiles` | PASS (R1, R2; all four flag states green) |
| AC-57 | S4 — `--video=on` + one `--output=<tmp>` after original args; `video.webm` recorded via `EvidenceStore`, sha256/size match, `verify_bundle_dir` complete, temp dir removed; FAIL run also records video; `video_args` idempotent | `test_ac57_flag_on_browser_run_passes_video_flags_records_webm_and_cleans_temp`, `test_ac57_fail_run_with_flag_on_still_records_video_evidence`, `test_ac57_video_args_appends_once_and_keeps_existing_flags` | PASS (R1, R2) |
| AC-58 | S3 — flag-on browser profile `V2_KINDS + ("video",)`; missing/zero-byte/tampered video ⇒ incomplete ⇒ `UNKNOWN`; complete bundle ⇒ PASS; `verify_bundle_dir` zero-byte rule kept at gate side (R3) | `test_ac58_flag_on_browser_profile_is_v2_kinds_plus_video`, `test_ac58_flag_on_browser_pass_without_video_is_unknown_and_with_video_passes`, `test_ac58_flag_on_zero_byte_video_pass_is_demoted_to_unknown`, `test_ac58_flag_on_tampered_video_is_incomplete_and_unknown` | PASS (R1, R2) |
| AC-59 | S3/S4 — desktop/android/ios/process profiles unchanged with flag ON; no video args, no `video` entry | `test_ac59_flag_on_non_browser_targets_keep_profiles_and_never_record_video` | PASS (R1, R2) |
| AC-60 | S4 — capture failure (absent/empty `.webm`, store refusal): no crash, FAIL stays FAIL, reason logged in `runner_log.txt`, PASS demoted to `UNKNOWN`, store rejects traversal/symlink leaf | `test_ac60_flag_on_capture_failure_keeps_fail_logs_reason_and_demotes_pass`, `test_ac60_flag_on_empty_webm_capture_failure_keeps_fail_and_demotes_pass`, `test_ac60_unsafe_store_write_does_not_crash_and_verdict_is_not_inverted` | PASS (R1, R2) |

Design consistency: every one of the 16 mapped oracle functions is green on `2af5907b0`; design seams S1–S5, R3 gate-side zero-byte rule and the AC-56 flag-off fall-through match the observed test behavior.

## Observations and gaps

- `risk:` The R4 AC-56 oracle rework (design line 39, owed to qa-engineer) is still not applied in `services/agent-orchestrator/tests/test/test_f118_video_evidence.py`: line 526 keeps `assert row["verdict"] == "PASS"` without the documented single retry on `UNKNOWN` with `exit_code == 0`. Both fresh full-file runs on `2af5907b0` passed, so this is not a release blocker; if the pre-existing `qa-runner-mcp` summary-count flake recurs, the `wrong_type` param can flip to `UNKNOWN`. Owner: qa-engineer (oracle owner; the dev seat is denied edits to declared oracles) with the runner runtime owner for the root cause in `crates/qa-runner-mcp`.
- `note:` `git diff --stat 0d3ca18b1 HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests` shows only unrelated other-lane changes (`models/sop.py`, `repository/repository.py`, `targets/desktop.py`, new F-114/F-115/F-116/desktop-scan tests); none of the six F-118 files changed since the delivered commits.
- No browser/live UI evidence required for this backend slice; all claims rest on the executed pytest receipts above.
- No production source, test file, design plan or feature brief was modified by this seat; only this report was written.
