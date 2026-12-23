# F-118 video evidence capture — dev wave 1 (R4 replan)
## Work orders delivered
- WO-video-evidence → partial: S1–S5 implemented; the R4 AC-56 deterministic-oracle rework could not be applied by this seat because `test_f118_video_evidence.py` is a declared acceptance oracle (C-020/INC-006 denies every producer seat).
- R4 replan: revised design (line 34, 39, 48) fixes AC-56 `wrong_type` to assert direct flag-off observables, removing the runner-derived `row["verdict"] == "PASS"` that exposed the pre-existing `qa-runner-mcp` summary-count capture flake (`UNKNOWN` with `exit_code == 0`, `app/campaigns/verdict.py:55`).
## Files changed
- None this replan round; edit to `services/agent-orchestrator/tests/test/test_f118_video_evidence.py` was denied at the permission boundary (declared acceptance oracle) before any write.
- Wave-1 changes remain in place: `app/evidence/video.py` (NEW), `app/api/server.py`, `app/campaigns/service.py`, `app/agents/runner_healer.py`, `app/cli/campaign_run.py`.
## Tests owed
- Owed to qa-engineer (owner of the oracle): in `test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict` (lines 496–529) drop `assert row["verdict"] == "PASS"` and assert the direct flag-off observables — `CampaignService._evidence_profile(conn, case_id, project_id=PROJECT_ID) == PROCESS_EVIDENCE_KINDS`, observed argv `["ORIGINAL-MARKER"]`, payload byte-identical, no `video` manifest entry; if a verdict assertion is kept, allow one retry only on `verdict == "UNKNOWN"` and `exit_code == 0` (never on FAIL).
- `cd services/agent-orchestrator && pytest tests/test/test_f118_video_evidence.py -q` — two fresh receipts on the current file content: `run_call_00_GJiWGj1em00ninI27MCZ3236` (19 passed) and `run_call_00_5mAd7kMWsJIm0fYubRuP0795` (fresh, 19 passed).
- Prior wave-1 receipts keep 19 passed each: `run_call_01_QmXzNHDJAEse6IY3VJnc4618`, `run_call_01_MhqLY79NY3f8epimcrkT3030`; combined flag-off set `run_call_00_npX8yeUYHV97ZNYeNwru5943` (97 passed).
## Build, lint and typecheck
- `python -m ruff check tests/test/test_f118_video_evidence.py` (workdir `services/agent-orchestrator`): All checks passed, exit 0. Python typecheck: NONE. No production source changed this round.
## Data and contract changes
- None this round; rollback unchanged: revert the five wave-1 file edits and delete `app/evidence/video.py`.
## Method
- Design plan D-1 + R4: the intermittent `UNKNOWN` is attributed to the pre-existing `qa-runner-mcp` summary-count flake, so the AC-56 oracle must assert direct flag-off profile/argv/payload/manifest observables only.
## Open risks with an owner
- AC-56 oracle edit not applied: `services/agent-orchestrator/tests/test/test_f118_video_evidence.py` lines 496–529 still asserts `row["verdict"] == "PASS"` and keeps the flake risk on the `wrong_type` param; owner qa-engineer — apply the direct-observable assertion above on its own dispatch, then QA wave-2 re-runs the file.
- Pre-existing runner/MCP flake under load (missing summary counts → UNKNOWN with exit 0; missing `exit_code` in F-045 ac42): owner runner/backend runtime; follow-up defect on `qa-runner-mcp` capture/spawn race, outside F-118 diff.
- F-119 peer slice had pre-existing `KeyError: 'signature'` (later fixed by QA); not touched here.
