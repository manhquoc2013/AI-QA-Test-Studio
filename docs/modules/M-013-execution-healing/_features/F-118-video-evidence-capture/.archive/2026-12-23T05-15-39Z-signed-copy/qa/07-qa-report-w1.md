---
module: M-013
feature: F-118
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
depends-on: ba/00-lean-spec.md; design/00-design-plan.md; docs/intel/_intake/TRI-1797929801218-4563.json
---
# QA Wave 1 — F-118 Video Evidence Capture

## Scope and status
- Mapped AC-55..AC-60 in `qa/acceptance-map.json` to 16 test functions (19 collected) in `services/agent-orchestrator/tests/test/test_f118_video_evidence.py`.
- SPEC_CONTRADICTION resolved by BA ruling (option a) and re-authored as design/00-design-plan.md: AC-56 flag OFF keeps legacy profiles (`payload.command` → `PROCESS_EVIDENCE_KINDS` = `log`; no command → `V2_KINDS`); AC-58 flag ON browser profile = `V2_KINDS + ("video",)`; zero-byte `.webm` rejected at the PASS gate via `video_entry_valid(verified)`; `verify_bundle_dir` unchanged; `_record_video` refuses empty `.webm`.
- Lazy imports keep the module collectable before development; every oracle stays RED for the expected pre-dev seam.

## Coverage
| AC | Oracles | Notes |
|---|---|---|
| AC-55 | 2 | schema (registry + HTTP), project write true, persisted row, fail-closed missing/wrong-type/read-error/non-bool |
| AC-56 | 3 (6 collected) | classifier truth table; flag OFF/missing/false/wrong-type/read-error run: argv/payload/verdict unchanged, no video entry; legacy profile matrix |
| AC-57 | 3 | flag ON browser run: original args first, one `--video=on`/`--output`, manifest `kind=video` relative path, sha256/size, `verify_bundle_dir` complete, temp removed, payload untouched; FAIL run records video; `video_args` idempotence |
| AC-58 | 4 | profile `V2_KINDS+("video",)`, 2-arg call legacy; missing/zero-byte/tampered → UNKNOWN; zero-byte `verify_bundle_dir` still complete (gate-side `video_entry_valid`); complete bundle PASS |
| AC-59 | 1 | flag ON: desktop/android/ios/process profiles unchanged; process run no video flags/entry and PASS; desktop complete bundle PASS |
| AC-60 | 3 | no `.webm`, empty `.webm`, refusing store: no crash, FAIL stays FAIL, reason in log/bundle, PASS → UNKNOWN; traversal/name rejected by store |

## Executed evidence
- `cd services/agent-orchestrator && python -m ruff check app tests` → exit 0, `All checks passed!` (includes the new test file).
- `cd services/agent-orchestrator && python -m pytest tests/test/test_f118_video_evidence.py -q` → exit 1, `19 failed in 1.32s`; every failure is the expected pre-dev seam (`No module named 'app.evidence.video'`); no collection errors (19 collected).
- `target/debug/qa-runner-mcp.exe` present; tests resolve it via `QA_RUNNER_MCP_BIN`, `CARGO_TARGET_DIR`, then checkout `target/`.
- No production source, existing test, design plan or feature brief modified. The prior draft's latent `_fresh_db` missing-parent-dir and env-token HTTP issues are fixed.

## Handoff
- Backend wave owns S1–S5; expected red until `app.evidence.video`, `SHIPPED_SETTING_KEYS` merge, `CampaignService._evidence_profile(project_id=, settings=)`, gate-side `video_entry_valid`, `RunnerHealer(..., settings=)` and `_record_video` land.
- After implementation, the test seat re-runs the exact file above and expects 19 passed.

## Assumptions
- assumption: `_evidence_profile(conn, case_id)` without `project_id` falls back to the legacy payload rule (S3: missing project/settings/read error → legacy); overturnable by solution-designer.
