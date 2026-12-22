# F-118 video evidence capture — dev wave 1
## Work orders delivered
- WO-video-evidence → implemented (S1–S5).
## Files changed (all under `services/agent-orchestrator/`)
- `app/evidence/video.py` (NEW): `EVIDENCE_SETTING_KEYS`, `read_video_enabled`, `is_browser_case`, `video_args`, `video_entry_valid`.
- `app/api/server.py`: `EVIDENCE_SETTING_KEYS` merged into `SHIPPED_SETTING_KEYS`.
- `app/campaigns/service.py`: `_evidence_profile(..., *, project_id=None, settings=None)` adds `"video"` only when flag ON + browser case; `_gate_pass` passes `campaign["project_id"]` and demotes missing/zero-byte video to `incomplete` (→ UNKNOWN).
- `app/agents/runner_healer.py`: `RunnerHealer(..., settings=None)`; `_run_case` appends `--video=on --output=<mkdtemp>` for ON+browser only, `_record_video` + log note, `finally` rmtree; `_target_kind` reads `target_bindings`.
- `app/cli/campaign_run.py`: `SettingsStore(repo, RegistryCatalog(EVIDENCE_SETTING_KEYS))` passed to `RunnerHealer` and `CampaignService`.
## Tests owed
- `tests/test/test_f118_video_evidence.py` — AC-55..AC-60; `cd services/agent-orchestrator && pytest tests/test/test_f118_video_evidence.py -q`. Receipt `run_call_01_MhqLY79NY3f8epimcrkT3030`: 19 passed (red baseline `run_call_00_6bxxYxXmrzCm1DgryAzI6212`: 19 failed).
- Flag-off regression (F-052/F-045/F-079): `test_f052_campaign_lifecycle.py`, `test_f045_runner_healer.py`, `test_target_desktop_evidence.py`, `test_target_mobile_evidence.py`, `test_campaign_evidence_root_binding.py` — `run_call_01_LrO1cUz7ZMqxKe0eExEp4276`: 50 passed.
- Adjacent: `test_runner_parallel.py`, `test_runner_healer_vision_hook.py`, `test_campaign_report.py`, `test/api/test_runs_api.py` — `run_call_01_PcD76rNoE0mWmmlK9Hhn7582`: 28 passed; `test_settings_api.py`, `test_settings_registry.py`, `test_settings_resolve.py`, `test/api/test_catalog_api.py` — `run_call_00_3DnvRgOkclT26LE0ceht4125`: 39 passed.
## Build, lint and typecheck
- `python -m ruff check app tests` (workdir `services/agent-orchestrator`): All checks passed (exit 0). `python scripts/check_layers.py`: OK — 207 files imports clean.
- Python typecheck: NONE (no separate step). Module acceptance run owned by QA on combined handoff.
## Data and contract changes
- None persisted (no DDL; setting only registered in catalog). Rollback: revert the five file edits and delete `app/evidence/video.py`; no stored state to undo.
## Method
- Design plan D-1: project-scoped bool flag + shared helpers; runner capture best-effort never raises; gate requires video `size > 0` (design R3); fail-closed literal-`True` read. Rejected: payload-only browser detection, gate-side-only capture.
## Open risks with an owner
- F-119 peer edit coexists in `runner_healer.py`; their slice remains 18/19 with pre-existing `KeyError: 'signature'` — owner `agent-1859`.
- QA owns combined handoff suite; no UI/live evidence required for this backend slice.
