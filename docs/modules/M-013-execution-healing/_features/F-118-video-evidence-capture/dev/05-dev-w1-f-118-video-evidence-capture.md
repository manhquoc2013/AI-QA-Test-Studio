# F-118 video evidence capture — dev wave 1 (R4 replan, validation refresh)
## Work orders delivered
- WO-video-evidence → partial: S1–S5 implemented and committed; the R4 AC-56 deterministic-oracle rework stays owed to qa-engineer — `test_f118_video_evidence.py` is a declared acceptance oracle (C-020/INC-006 denies every producer seat; the edit was refused before any write in attempt 1).
- R4 replan (design lines 34, 39, 48): AC-56 `wrong_type` must assert direct flag-off observables (profile `PROCESS_EVIDENCE_KINDS`, argv `["ORIGINAL-MARKER"]`, payload unchanged, no `video` manifest entry), not the runner-derived `row["verdict"] == "PASS"` that exposes the pre-existing `qa-runner-mcp` summary-count flake (`UNKNOWN` with `exit_code == 0`, `app/campaigns/verdict.py:55`).
## Files changed
- Only this report. At HEAD `70e161fbb` (shared worktree moved `2047cbdc6` → `70e161fbb` during the check): `app/evidence/video.py`, `app/campaigns/service.py`, `app/agents/runner_healer.py`, `app/cli/campaign_run.py`, `tests/test/test_f118_video_evidence.py` are byte-identical to `fe12e9198` (`git diff --stat` empty); `app/api/server.py` differs only by additive unrelated routers/keys (F-114, F-112/F-113, F-108) with the F-118 `+ EVIDENCE_SETTING_KEYS` merge intact. No uncommitted drift on any of the six files.
## Tests owed
- Owed to qa-engineer: in `test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict` (lines 496–529; line 526 still `assert row["verdict"] == "PASS"`) replace the verdict assert with the direct flag-off observables — `_evidence_profile(conn, case_id, project_id=PROJECT_ID) == PROCESS_EVIDENCE_KINDS`, observed argv `["ORIGINAL-MARKER"]`, payload byte-identical, no `video` manifest entry; if a verdict assert is kept, one retry only when `verdict == "UNKNOWN"` and `exit_code == 0` (never on FAIL).
- Executed on the unchanged file, cwd `services/agent-orchestrator`: `pytest tests/test/test_f118_video_evidence.py -q` → `run_call_00_z3NBYqdUsOxfcSlryoaJ9402` (19 passed, 9.58s) and fresh re-run `run_call_00_PHKE8BYyNZVGE5A5pHqz7056` (19 passed, 6.57s).
## Build, lint and typecheck
- `python -m ruff check tests/test/test_f118_video_evidence.py` → All checks passed, exit 0; `python -m ruff check app tests` → All checks passed, exit 0 (cwd `services/agent-orchestrator`). Python typecheck: NONE. No production source changed.
## Data and contract changes
- None; rollback unchanged: revert the five wave-1 file edits and delete `app/evidence/video.py`.
## Method
- Design plan DR-118-1 + R4: the intermittent `UNKNOWN` is the pre-existing `qa-runner-mcp` summary-count flake, so the AC-56 oracle asserts direct flag-off observables only.
## Open risks with an owner
- AC-56 oracle edit not applied (line 526 still asserts verdict PASS): owner qa-engineer — apply the direct-observable assertion on its own dispatch, then QA wave-2 re-runs the file.
- Pre-existing runner/MCP flake under load (missing summary counts → UNKNOWN with exit 0): owner runner/backend runtime; fix lives in `crates/qa-runner-mcp`, outside F-118 scope.
