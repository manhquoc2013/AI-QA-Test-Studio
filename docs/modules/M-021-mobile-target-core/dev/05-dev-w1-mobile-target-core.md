# Dev Wave 1 — M-021 Mobile & Target Core (WO-F074..WO-F077)

Work orders delivered: WO-F074 `implemented` · WO-F075 `implemented` · WO-F076 `implemented` · WO-F077 `implemented`.

Code-review rework round 3 (08-review-report #22 on `f9aa6aacb`; BLOCK-1/2/3 and S-1/S-3/S-6 were already closed in `f9aa6aacb`):
- S-2: `app/targets/android.py::check_touch_target_48dp` now enforces `min(width, height) < floor_px` (was width-only, `200x20` passed) and emits `height_px` in the violation dict.
- S-4: `app/evidence/store.py::record_masked_text` no longer rewrites `manifest.json` to `{"entries":[...]}`; it delegates to `record_text`, keeping the single canonical array shape from `_append_manifest` (tolerant dict readers retained for legacy bundles). Removed duplicate `V2_KINDS`/`PROCESS_EVIDENCE_KINDS` definitions.
- S-5: removed the non-streaming `subprocess.run` fallback branch from `_run_allowlisted` in `app/targets/android.py` and `app/targets/ios.py`; streaming-only (two daemon readers, one monotonic deadline, kill on expiry/`MAX_TOOL_OUTPUT_BYTES`).
- QA applied the matching oracle updates (streaming `_StreamProc` fakes in `test_target_android.py`/`test_target_ios.py`; 48dp bounds `[0,0,96,96]`/`[0,0,95,96]`/`[0,0,96,95]`; array manifest; AC-21 tampered hash via hash mismatch) and the solution-designer recorded round-3 semantics in `design/00-design-plan.md`.

Files changed: `services/agent-orchestrator/app/targets/{android,ios}.py`, `app/evidence/store.py` (round 3). Carried from rounds 1–2: new `app/targets/{__init__,errors,envelope,core,web,store,cli,android,ios,mobile_evidence}.py`, `app/api/targets_router.py`; edited `migrations.py` (v7), `server.py`, `settings/registry.py`, `campaigns/service.py`, `tests/test/test_migration_ladder_projects.py`, `tests/test/test_mcp_policy.py`, `tests/test/test_settings_registry.py`.

Tests (executed on current tree; QA owns the oracles): 4 target files + `test_migration_ladder_projects.py` + `test_mcp_policy.py` → receipt `run_call_00_IKYZFypnFqVPO5MapbNq4093`: **53 passed, 0 failed** in 23.76s (exit 0). Evidence/campaign regression set (`test_f047_evidence_v2`, `test_f053_verdict_rules`, `test_f053_frozen_oracle`, `test_evidence_store`, `test_campaign_report`, `test_f052_campaign_lifecycle`) → receipt `run_call_00_Ss8j3rqZzvMSb6djDZot1502`: **75 passed** in 1.94s (exit 0).

Build, lint, typecheck: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) exit 0 (`All checks passed!`); `python scripts/check_layers.py` exit 0 (`153 file(s) scanned, imports clean`). No Python typecheck gate declared; IPC schema unchanged.

Data and contract changes: none beyond rounds 1–2 (v7 ladder expand/rollback, `MOBILE_TARGET_KINDS`, error body `details`). S-4 removes the write-side dict-shape shim only; readers still accept legacy `{"entries":[...]}` bundles.

Method: design plan D-1..D-5 (incl. "Replan confirmation (round 3)"); two-dimension 48dp mirrors `check_touch_target_44pt`; array-only manifest matches every pre-existing evidence test; streaming-only runner per BLOCK-1 fix.

Open risks with an owner: live adb/axe/simctl paths, cross-process CLI act after snapshot, and positive `role_state enabled` end-to-end oracle stay untested (`qa-engineer`/`orchestrator`, accepted in the review report's Untested edges); `test_f045_runner_healer.py` has 9 pre-existing env failures (`McpToolError: schema unavailable` from the worktree path), unrelated to this diff.
Journal: "M-021 code-review rework round 3: Android 48dp check now covers width and height; evidence manifest keeps one array shape (record_masked_text rewrite removed); non-streaming subprocess.run fallback removed from android/ios _run_allowlisted; QA oracles updated to streaming fakes/array manifest. 53 target+migration tests and 75 evidence/campaign tests passed; ruff and check_layers green."
