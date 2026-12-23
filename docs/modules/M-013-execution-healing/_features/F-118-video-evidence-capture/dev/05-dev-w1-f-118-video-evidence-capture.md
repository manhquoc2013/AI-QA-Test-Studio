# F-118 video evidence capture — dev wave 1 (R4 replan, validation refresh)
## Work orders delivered
- WO-video-evidence → implemented: S1–S5 committed and intact at HEAD `92c17c396`; the AC-56 deterministic-oracle test file was moved off this work order by the amended design (line 34) into WO-video-evidence-ac56-oracle (line 35), owned by `engineering-qa-engineer-wave-2` (declared QA oracle, C-020/INC-006 denies every producer seat) — not a developer blocker.
- R4 replan (design lines 34–35, 40, 49): AC-56 `wrong_type` asserts direct flag-off observables (profile `PROCESS_EVIDENCE_KINDS`, argv `["ORIGINAL-MARKER"]`, payload unchanged, no `video` manifest entry), not the runner-derived `row["verdict"] == "PASS"` that exposes the pre-existing `qa-runner-mcp` summary-count flake (`UNKNOWN` with `exit_code == 0`, `app/campaigns/verdict.py:55`).
## Files changed
- Only this report. At HEAD `92c17c396`: `app/evidence/video.py`, `app/campaigns/service.py`, `app/agents/runner_healer.py`, `app/cli/campaign_run.py`, `tests/test/test_f118_video_evidence.py` are byte-identical to `fe12e9198` (`git diff --stat` empty); `app/api/server.py` differs only by additive unrelated routers/keys (F-114, F-112/F-113, F-108) with the F-118 `from app.evidence.video import EVIDENCE_SETTING_KEYS` + `+ EVIDENCE_SETTING_KEYS` merge intact. No uncommitted drift on any of the six files.
## Tests owed
- WO-video-evidence-ac56-oracle RESOLVED (applied by qa-engineer, not this seat): `test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict` in `tests/test/test_f118_video_evidence.py` now asserts the direct flag-off observables — `_evidence_profile(conn, case_id, project_id=PROJECT_ID) == PROCESS_EVIDENCE_KINDS` (lines 531–535), observed argv `["ORIGINAL-MARKER"]`, payload byte-identical, no `video` manifest entry — and keeps the verdict assert with a single retry only when `verdict == "UNKNOWN"` and `exit_code == 0` (never on FAIL; lines 536–539); committed in `ebb1180b0`. QA wave-2 (`qa/07-qa-report-w2.md`) records **Pass** on all AC-55..AC-60 with 19 passed twice (`run_call_00_IEvVuyi85xCr57TMLkaD3690`, `run_call_00_3sTUh6z0k1p2oeSKd2fc8033`); no test remains owed.
- Executed on the unchanged file at HEAD `92c17c396`, cwd `services/agent-orchestrator`: `pytest tests/test/test_f118_video_evidence.py -q` → `run_call_01_fJTbNR6vIJycWMrRPPWZ3530` (19 passed, 6.15s, exit 0); prior revision receipts `run_call_00_z3NBYqdUsOxfcSlryoaJ9402` and `run_call_00_PHKE8BYyNZVGE5A5pHqz7056` (19 passed each).
## Build, lint and typecheck
- `python -m ruff check app tests` (re-run on this doc-only rework, cwd `services/agent-orchestrator`) → All checks passed, exit 0; `python -m ruff check tests/test/test_f118_video_evidence.py` → All checks passed, exit 0. Python typecheck: NONE. No production source changed.
## Data and contract changes
- None; rollback unchanged: revert the five wave-1 file edits and delete `app/evidence/video.py`.
## Method
- Design plan DR-118-1 + R4: the intermittent `UNKNOWN` is the pre-existing `qa-runner-mcp` summary-count flake, so the AC-56 oracle asserts direct flag-off observables only.
## Open risks with an owner
- Resolved: AC-56 oracle edit applied by qa-engineer under WO-video-evidence-ac56-oracle (committed `ebb1180b0`); QA wave-2 records Pass (19 passed twice).
- Pre-existing runner/MCP flake under load (missing summary counts → UNKNOWN with exit 0): owner runner/backend runtime; fix lives in `crates/qa-runner-mcp`, outside F-118 scope.
