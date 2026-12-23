# F-118 video evidence capture — dev wave 1 (QA wave-2 rework)
## Work orders delivered
- WO-video-evidence → implemented (S1–S5). QA wave-2 finding answered: no F-118 source change is needed; the flake reproduces flag-off in F-045.
## Files changed
- `services/agent-orchestrator/app/evidence/video.py` (NEW): `EVIDENCE_SETTING_KEYS`, `read_video_enabled`, `is_browser_case`, `video_args`, `video_entry_valid`.
- `services/agent-orchestrator/app/api/server.py`: `EVIDENCE_SETTING_KEYS` merged into `SHIPPED_SETTING_KEYS`.
- `services/agent-orchestrator/app/campaigns/service.py`: `_evidence_profile(..., *, project_id=None, settings=None)` adds `"video"` only for flag ON + browser case; `_gate_pass` demotes missing/zero-byte video to `incomplete` (→ UNKNOWN).
- `services/agent-orchestrator/app/agents/runner_healer.py`: `RunnerHealer(..., settings=None)`; ON+browser-only `--video=on --output=<mkdtemp>`, `_record_video`, `finally` rmtree; `_target_kind` reads `target_bindings`.
- `services/agent-orchestrator/app/cli/campaign_run.py`: `SettingsStore(repo, RegistryCatalog(EVIDENCE_SETTING_KEYS))` → `RunnerHealer` + `CampaignService`.
## Tests owed
- `tests/test/test_f118_video_evidence.py` — AC-55..AC-60; `cd services/agent-orchestrator && pytest tests/test/test_f118_video_evidence.py -q`. Receipts `run_call_01_QmXzNHDJAEse6IY3VJnc4618` and `run_call_01_MhqLY79NY3f8epimcrkT3030`: 19 passed each (red baseline `run_call_00_6bxxYxXmrzCm1DgryAzI6212`: 19 failed).
- Combined oracle + flag-off regression (F-052/F-045/F-079/F-080, 7 files): `run_call_00_npX8yeUYHV97ZNYeNwru5943` → 97 passed, exit 0.
- Rework evidence: 40-iteration direct `McpRunnerClient` stress vs real `qa-runner-mcp.exe` → 0 missing counts; combined run `run_call_01_OY7WvdDINONyeIv7Rp3l6483` failed only `test_f045_runner_healer.py::test_ac42_...` (`TC-03 has no exit_code`), then passed alone (`run_call_00_forxsMhEOVK7peiEoMXo6715`, 1 passed) — same content, flag off.
## Build, lint and typecheck
- `python -m ruff check app tests` (workdir `services/agent-orchestrator`): All checks passed, exit 0. Python typecheck: NONE. `scripts/check_layers.py`: OK, 207 files.
## Data and contract changes
- None persisted (no DDL; setting only registered in catalog). Rollback: revert the five file edits and delete `app/evidence/video.py`.
## Method
- Design plan D-1: project-scoped bool flag + shared helpers; capture best-effort never raises; gate requires video `size > 0` (design R3); fail-closed literal-`True` read.
## Open risks with an owner
- Pre-existing runner/MCP flake under load (missing summary counts → UNKNOWN with exit 0; missing `exit_code` in F-045 ac42): owner runner/backend runtime; follow-up defect on `qa-runner-mcp` capture/spawn race, outside F-118 diff.
- F-119 peer slice had pre-existing `KeyError: 'signature'` (later fixed by QA); not touched here.
