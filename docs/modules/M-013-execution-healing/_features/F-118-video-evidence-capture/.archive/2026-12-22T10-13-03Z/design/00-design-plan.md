---
stage: engineering-solution-designer
feature: F-118
module: M-013
spec: ba/00-lean-spec.md
---
# F-118 Video Evidence Capture — Design Plan
## Decision record
**DR-118-1 — opt-in Playwright video via pytest-playwright CLI flags into the existing evidence bundle.**
Forces: `qa-runner-mcp run_tests` spawns literal argv (`crates/qa-runner-mcp/src/main.rs:547,668`) with env cleared to TEMP/TMP + a short allow-list (`main.rs:674-690`) and an `args` array (`playwright_binding.py:334`); the Rust contract is frozen. Generated browser tests use pytest-playwright's `page` fixture (`pom_codegen.py:199-204`). PASS requires a verified bundle (`campaigns/service.py:330-359,395-399`). `_evidence_profile` treats any `command` payload as process (`service.py:519-546`), yet a runnable browser case must carry `command` (`runner_healer.py:312-320,544`) — browser detection moves ahead of that legacy rule.
Chosen: `app/evidence/video.py` declares `EVIDENCE_VIDEO_KEY="evidence.video.enabled"` (bool, default `False`, `project` scope, non-secret) in `EVIDENCE_SETTING_KEYS`, merged into `SHIPPED_SETTING_KEYS` (`api/server.py:128-151`); `read_video_enabled(store, project_id)` mirrors `read_vision_settings` (`vision/settings.py:86-99`): `store.resolve(key=..., scope="project", scope_id=project_id).value`, literal `True` only, `None`/missing/non-bool/exception → `False`. `is_browser_case(payload, target_kind)`: `target_kind=="web"` (target_bindings, `migrations.py:440`) OR `payload.automation_ref.framework=="playwright-python"` (`browser_coder.py:298-313`) OR non-empty `payload.generated.test_file`; desktop/mobile binding rows still decide first (`service.py:516-541`). With the flag on, `RunnerHealer._run_case` adds `--video=on` and `--output=<abs mkdtemp("qa-video-")>` to pytest args (when absent), copies the single produced `*.webm` via `EvidenceStore.record(kind="video", filename="video.webm", ...)` (`store.py:178-220`), and removes the temp dir in `finally`. `_evidence_profile` returns `V2_KINDS + ("video",)` for browser cases when on, else `V2_KINDS`.
Rejected: (a) injected `conftest.py` in the target workspace — dirties the target repo, collides with user conftest; (b) `record_video_dir` inside generated tests — couples codegen to a runtime flag, needs regenerated bound tests; (c) changing the Rust `run_tests` contract — frozen; `args` is already literal argv.
Reversal trigger: pytest-playwright drops `--video`/`--output` (symptom: browser runs FAIL with `unrecognized arguments: --video`) → inject a conftest fixture kept outside the target repo. `Method`: pytest-playwright plugin CLI `--video=on` + `--output=<dir>` (established plugin contract; dev verifies with one generated test emitting `<output>/<test>/video.webm`; `pytest --help` in the target env is the source of truth); no new numeric threshold — NFR targets are the spec's 0/100%.
## Quality-attribute scenarios
| NFR | Scenario | Target |
|---|---|---|
| NFR-1 | Flag off/absent, browser run | args, files, manifest, verdict byte-identical to pre-feature |
| NFR-2 | Flag on, browser PASS, missing/tampered `video` | `verify_bundle_dir` incomplete → `UNKNOWN`, never PASS |
| NFR-3 | Capture/record raises (no `.webm`, write error) | run completes, verdict unchanged, temp dir removed, no crash |
| NFR-4 | Hostile test name or symlink in temp dir | fixed `video.webm` leaf via `EvidenceStore.record`; escape/symlink rejected; video never sent to an LLM |
## Seams and contracts
- **S1** `app/evidence/video.py` (NEW): `EVIDENCE_VIDEO_KEY`, `EVIDENCE_SETTING_KEYS`, `VIDEO_KIND="video"`, `VIDEO_FILENAME="video.webm"`, `read_video_enabled(store, project_id) -> bool`, `is_browser_case(payload, target_kind) -> bool`, `video_args(existing_args, output_dir) -> list[str]` (appends `--video=on --output=<dir>` only when absent).
- **S2** `api/server.py:128-151`: add `+ EVIDENCE_SETTING_KEYS` to `SHIPPED_SETTING_KEYS`; the settings router then exposes `evidence.video.enabled` at project scope.
- **S3** `campaigns/service.py`: `_evidence_profile(self, conn, case_id, *, project_id=None, settings=None)` (2-arg call stays valid); browser branch runs before the legacy `command` rule: `V2_KINDS + ("video",)` when `read_video_enabled(settings or self._settings, project_id)` else `V2_KINDS`; desktop/mobile/process branches untouched; `_gate_pass` passes `campaign["project_id"]`.
- **S4** `agents/runner_healer.py`: `RunnerHealer(..., settings=None)` forwards `settings` to `CampaignService`; `_run_case` leaves payload args immutable, wraps the video run in `try/finally` (`shutil.rmtree(tmp, ignore_errors=True)`), `_record_video(...)` swallows `Exception` into a masked log line only (NFR-3).
- **S5** `cli/campaign_run.py:_run`: build `SettingsStore(repo, RegistryCatalog(EVIDENCE_SETTING_KEYS))`, pass as `settings` to `RunnerHealer` and `CampaignService`.
- Evidence entry: `kind="video"`, `filename="video.webm"`, `relative_path=<project_id>/<run_id>/<case_id>/video.webm`, `sha256` of stored bytes, `size>0`; binary bytes bypass the UTF-8 zero-leak text gate (`store.py:200-205`); models never read video.
## Compatibility and rollback
Additive only: no DB migration, no column, no Rust/MCP contract change; the key defaults false and resolves false on any store lacking it (fail closed). Rollback: delete `app/evidence/video.py`, the catalog merge and the three call-site hunks; existing `video` entries stay valid because verification checks only required kinds.
## Work orders
| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-video-evidence | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/evidence/video.py` (NEW), `services/agent-orchestrator/app/api/server.py`, `services/agent-orchestrator/app/campaigns/service.py`, `services/agent-orchestrator/app/agents/runner_healer.py`, `services/agent-orchestrator/app/cli/campaign_run.py` | S1–S5; `evidence.video.enabled` bool default false, project scope | AC-55..AC-60 | `python -m ruff check app` (service dir) + QA wave-1 F-118 tests | S1–S5 implemented; flag off keeps F-052/F-045/F-079 green; flag on + browser PASS without `video.webm` records `UNKNOWN` |
## Acceptance mapping
| AC | Design element | Oracle (QA wave 1) |
|---|---|---|
| AC-55 | S1/S2 key + fail-closed resolver | catalog default false; project-scope write true reads true; non-bool/store error → false |
| AC-56 | S4 args + `store.record` | manifest entry kind `video`, path ends `video.webm`, matching `sha256`, `size>0`, `verify_bundle_dir` ok |
| AC-57 | S3 profile | on: browser profile has `video` + `screenshot`/`trace`/`log`; off: exactly `V2_KINDS`; desktop/mobile/process unchanged |
| AC-58 | S3 + gate | flag on, browser PASS, bundle lacking video → verdict `UNKNOWN`, not PASS |
| AC-59 | S3 PASS-only gate + S4 | flag on browser FAIL without video stays `FAIL`; flag off PASS/FAIL unchanged |
| AC-60 | store segment/symlink/hash rules | traversal filename or symlink leaf rejected; tampered video fails hash; fixed `video.webm` leaf |
## Risks and open decisions
- **R1** pytest-playwright absent in a target env with the flag on → browser runs fail with unknown `--video` (fail-closed, loud). Owner: operator enabling the flag; mitigation: one probe run.
- **R2** `video.webm` size unbounded; `storage.retention.*` prune removes whole bundles. Owner: designer if a cap is requested.
- **OD-1** one fixed `video.webm` per case run; one case = one generated test function, so no collision.
- **OD-2** enabling the flag does not invalidate reusable PASS bundles on resume (`case_set_hash` untouched; SCR-2).
- **OD-3** browser case = `target_kind=="web"` binding row, or `automation_ref.framework=="playwright-python"`, or `generated.test_file`.
- **Security self-check**: no new network boundary; the only credential-like surface is the project-scope settings row, written through the existing authenticated, audited settings path; gate and runner each re-resolve the flag instead of trusting a caller boolean; key non-secret → no rotation; video bytes stay in the evidence root and never reach an LLM (ADR-006).
