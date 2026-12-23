---
module: M-013
feature: F-118
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
validation_revision: c6161bca2e25fc90786872d2560dd110b44a76f6
verdict: Pass
depends-on: design/00-design-plan.md; qa/acceptance-map.json; qa/07-qa-report-w1.md; dev/05-dev-w1-F-118-video-evidence-capture.md
---

# F-118 Video Evidence Capture — QA wave 2 report

- Stage: `engineering-qa-engineer-wave-2` (revalidation round on the moved commit; AC-56 R4 oracle edit already committed in `ebb1180b0`).
- Validation revision: `c6161bca2e25fc90786872d2560dd110b44a76f6` (current HEAD of the shared worktree that every command below ran on). The dispatch named `68df2f10eb4629b04367592f7d6945c3b44ec5b2`; HEAD moved two docs-only commits (`2287e6841` M-016 report, `c6161bca2` M-032 archive) before execution. `git diff --stat 68df2f10e c6161bca2 -- services/agent-orchestrator` is empty, so the receipts cover the dispatched revision and the current HEAD alike for the Python service tree.
- F-118 drift check: `git diff --stat ebb1180b0 HEAD -- app/evidence/video.py app/campaigns/service.py app/agents/runner_healer.py app/cli/campaign_run.py tests/test/test_f118_video_evidence.py` is empty — delivered source and the AC-56 oracle are byte-identical to the reviewed/committed state. No source, test, design or `_state.md` file was edited by this seat this round.
- Environment: Windows, Python 3.12, workdir `services/agent-orchestrator`, real `target/debug/qa-runner-mcp.exe`.
- Scope: AC-55..AC-60 against `design/00-design-plan.md` (incl. `WO-video-evidence-ac56-oracle`, R4) and `qa/acceptance-map.json` (16 mapped test functions / 19 collected tests); regression files named by the developer (F-052/F-045/F-079); lint.

## AC-56 deterministic oracle (WO-video-evidence-ac56-oracle, R4) — present in the committed tree

File: `services/agent-orchestrator/tests/test/test_f118_video_evidence.py`, function
`test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict`
(parametrized over `flag_state` = `missing`, `false`, `wrong_type`, `read_error`), committed in `ebb1180b0`:

- direct flag-off profile assertion: `CampaignService(Repository(conn), settings=settings)._evidence_profile(conn, case_id, project_id=PROJECT_ID) == PROCESS_EVIDENCE_KINDS` (lines 531–535);
- observed argv `["ORIGINAL-MARKER"]` (lines 518–519);
- payload byte-identical (line 520);
- no `video` manifest entry (line 523);
- verdict assertion kept but tolerant of the documented pre-existing `qa-runner-mcp` summary-count capture flake only: a single retry when `verdict == "UNKNOWN"` and `exit_code == 0` (never on FAIL), lines 536–539.

Function name and the other 15 oracle functions are unchanged; `qa/acceptance-map.json` is unchanged.

## Executed results on `c6161bca2`

### 1. Acceptance oracle (16 mapped functions / 19 collected tests)

Command (workdir `services/agent-orchestrator`): `python -m pytest tests/test/test_f118_video_evidence.py -q`
(invoked through `test_runner` as `pytest tests/test/test_f118_video_evidence.py -q`)

| Run | Receipt | Result | Exit |
|---|---|---|---|
| R1 (fresh on moved HEAD) | `run_call_00_dU5Rot2d4da2BJhgSpZ00497` | 19 passed, 19 total (15.52 s) | 0 |
| R2 (fresh, determinism check) | `run_call_00_84ocL2MTfGngxoBZqOfk6456` | 19 passed, 19 total (8.75 s) | 0 |

### 2. Regression files named by the developer (F-052/F-045/F-079)

Command (workdir `services/agent-orchestrator`):
`pytest tests/test/test_f052_campaign_lifecycle.py tests/test/test_f045_runner_healer.py tests/test/test_target_desktop_evidence.py tests/test/test_target_mobile_evidence.py tests/test/test_campaign_evidence_root_binding.py -q`

- Receipt `run_call_01_aE7Zgq78QrI9CODE9eIs0990`: **50 passed, 50 total, exit 0** (19.63 s).

### 3. Lint

Command (workdir `services/agent-orchestrator`): `python -m ruff check app tests` → `All checks passed!`, exit 0 (workspace lint tool, fresh on `c6161bca2`).

## Acceptance verdict (AC-55..AC-60)

| AC | Design seam | Oracle test(s) in `acceptance-map.json` | Result |
|---|---|---|---|
| AC-55 | S1/S2 — `evidence.video.enabled` bool, default false, non-secret, project scope; fail-closed reads | `test_ac55_catalog_declares_video_flag_bool_default_false_non_secret_project_scoped`, `test_ac55_project_scope_write_true_reads_true_and_fail_closed_on_bad_values` | PASS (R1, R2) |
| AC-56 | S1/S3/S4 — flag off/missing/wrong-type/read-error: argv unchanged, payload untouched, no video entry, legacy profile (`command` ⇒ `PROCESS_EVIDENCE_KINDS`), classifier truth table; R4 direct-observable oracle | `test_ac56_browser_case_recognition_truth_table`, `test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict`, `test_ac56_flag_off_profile_mapping_preserves_legacy_profiles` | PASS (R1, R2; all four flag states green; deterministic observables asserted) |
| AC-57 | S4 — `--video=on` + one `--output=<tmp>` after original args; `video.webm` recorded via `EvidenceStore`, sha256/size match, `verify_bundle_dir` complete, temp dir removed; FAIL run also records video; `video_args` idempotent | `test_ac57_flag_on_browser_run_passes_video_flags_records_webm_and_cleans_temp`, `test_ac57_fail_run_with_flag_on_still_records_video_evidence`, `test_ac57_video_args_appends_once_and_keeps_existing_flags` | PASS (R1, R2) |
| AC-58 | S3 — flag-on browser profile `V2_KINDS + ("video",)`; missing/zero-byte/tampered video ⇒ incomplete ⇒ `UNKNOWN`; complete bundle ⇒ PASS; `verify_bundle_dir` zero-byte rule kept at gate side (R3) | `test_ac58_flag_on_browser_profile_is_v2_kinds_plus_video`, `test_ac58_flag_on_browser_pass_without_video_is_unknown_and_with_video_passes`, `test_ac58_flag_on_zero_byte_video_pass_is_demoted_to_unknown`, `test_ac58_flag_on_tampered_video_is_incomplete_and_unknown` | PASS (R1, R2) |
| AC-59 | S3/S4 — desktop/android/ios/process profiles unchanged with flag ON; no video args, no `video` entry | `test_ac59_flag_on_non_browser_targets_keep_profiles_and_never_record_video` | PASS (R1, R2) |
| AC-60 | S4 — capture failure (absent/empty `.webm`, store refusal): no crash, FAIL stays FAIL, reason logged in `runner_log.txt`, PASS demoted to `UNKNOWN`, store rejects traversal/symlink leaf | `test_ac60_flag_on_capture_failure_keeps_fail_logs_reason_and_demotes_pass`, `test_ac60_flag_on_empty_webm_capture_failure_keeps_fail_and_demotes_pass`, `test_ac60_unsafe_store_write_does_not_crash_and_verdict_is_not_inverted` | PASS (R1, R2) |

Design consistency: every one of the 16 mapped oracle functions is green; design seams S1–S5, R3 gate-side zero-byte rule, the AC-56 flag-off fall-through and the R4 deterministic oracle match the observed test behavior.

## Observations and gaps

- `note:` R4 root cause is unchanged and outside F-118 scope: the intermittent `UNKNOWN` with `exit_code == 0` comes from the pre-existing `qa-runner-mcp` summary-count capture seam (`app/campaigns/verdict.py:55`); fix owner is the runner/backend runtime (`crates/qa-runner-mcp`). Neither R1 nor R2 hit it on `c6161bca2`.
- `note:` Working tree at execution was clean except three unrelated untracked `docs/intel/_intake/outcomes/*.json` files, which this seat left untouched. No production source, test file, design plan, feature brief, acceptance map or `_state.md` was modified by this seat this round; only this report was rewritten.
- No browser/live UI evidence required for this backend slice; all claims rest on the executed pytest/ruff receipts above.
