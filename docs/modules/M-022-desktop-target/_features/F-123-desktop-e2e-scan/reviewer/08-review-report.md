---
feature-id: F-123
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23T12:10:00Z
---
## Gates cited
- Reviewer lint on validation revision `3ff9069b7` (HEAD; `git status --porcelain` empty for F-123 app/test paths): `python -m ruff check app tests` (cwd `services/agent-orchestrator`, lint tool) → exit 0, `All checks passed!`.
- Oracle pytest: QA wave-2 fresh receipt `run_call_02_NdfUVY7zylOCDHHjhiMa7021` (`python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`, cwd `services/agent-orchestrator` → 25 passed, 25 total, exit 0) on validation revision `3ff9069b7`; QA also reports ruff exit 0 and `check_layers.py` exit 0 (235 files). Reviewer holds no pytest/`test_runner` grant.
- Reviewed blobs at HEAD: `app/targets/desktop.py` = `32b6a4dae40073e119be5d73761cf52c01b0ebdc` (delivery `87bdfdf56`), `tests/test/test_target_desktop_scan.py` = `0dd26d45670dd897e477e9d518095a15b316417f`.
- Delta since archived Pass (`13b709be8`): `git diff --stat 13b709be8 HEAD -- app/targets/desktop.py tests/test/test_target_desktop_scan.py` empty; docs only (`_gates.json` +3 white-box scope `F-123` three-file battery at `:184-186`, QA w2 rewritten, prior reviewer report archived at `.archive/2026-12-23T11-25-09Z/`).
## Scope inspected
- `desktop.py` blob `32b6a4dae400`: `:630-670` (`_TRUNCATION`/`DesktopScanResult`), `:760-910` (entry, opt-in gate, args, profile), `:943-1124` (relocation fatal, BFS, budgets), `:1117-1200` (F-124 additive hook, graph), `:1200-1409` (site_hash, `truncated_reason` mapping, fatal unsaved return, save/suite upsert); `tests/test/test_target_desktop_scan.py` blob `0dd26d45670d`: `:1-390` helpers/fake core, `:585-745` (AC-16/AC-18/AC-19 result shape), `:790-855` (AC-19 vision-off oracle); design S1/S2/S3c/AC-16 row, feature-brief AC-13..AC-19, QA w2, acceptance map, dev replan report. No sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| resolved | — | services/agent-orchestrator/app/targets/desktop.py:1269-1281,959-983,1012-1032 | fatal mid-scan stop keeps `truncated_reason="navigation_error"` (closed `_TRUNCATION` member) with typed `error_code`; relocation snapshot failure is fatal/unsaved partial; round-1 blockers remain closed | code read at cited lines; design `:28,:47`; oracle `:607,:625,:638,:720`; QA receipt 25/25 | none | — |
| resolved | — | services/agent-orchestrator/tests/test/test_target_desktop_scan.py:607,625,638,720 | oracle asserts `truncated_reason == "navigation_error"` beside typed `error_code` for main-loop snapshot failure, mid-scan `TOOL_UNAVAILABLE`, relocation snapshot failure and AC-18 failed-rescan loop (round-4 suggestion closed) | `git diff 87bdfdf56 HEAD` oracle +4 lines only; QA receipt 25/25 | none | — |
| suggestion | low × possible | docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/design/00-design-plan.md:20 | NFR-3 row says "partial `SiteModel` persisted" while S3c `:28` and AC-16 `:47` state unsaved-partial semantics (docs drift only) | QA w2 residual #1; design read | align NFR-3 wording | solution-designer |
| suggestion | low × possible | services/agent-orchestrator/tests/test/test_target_desktop_scan.py:848-851 | oracle pins F-124 refusal string `VISION_DISABLED` and `VisionCapturePipeline.capture_redacted`; an F-124 rename needs oracle sync | QA w2 residual #2; dev open risk | sync oracle if F-124 renames | qa-engineer (with M-025/F-124) |
| suggestion | low × possible | docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/feature-brief.md:28,63; design/00-design-plan.md:24 | brief/design state `scan_desktop_app(project_id, profile_id, *, core, repository, conn=None, ...)` while code `desktop.py:774-788` is `(conn=None, project_id="", profile_id="", *, ...)`; a caller using the brief's positional order fails `INVALID_ARGS`; no production caller exists and both oracles call by keyword (`test_target_desktop_scan.py:304-311`, `test_vision_scan_assist.py:17`) | code read; brief/design read; grep of all `scan_desktop_app` refs | reconcile signature text with code | business-analyst / solution-designer |
## Verdict
Pass — re-issued on validation revision `3ff9069b7` against reviewed blobs `desktop.py 32b6a4dae400` / `test_target_desktop_scan.py 0dd26d45670d`: prior blockers closed, AC-16 mapping/relocation fatal/oracle assertions verified, no code delta since archived Pass, lint green, QA wave-2 25/25 fresh on this revision; 3 non-blocking suggestions.
## Untested edges
- Reviewer executed no pytest (no `test_runner`/pytest grant); oracle green cited from QA wave-2 receipt `run_call_02_NdfUVY7zylOCDHHjhiMa7021` over byte-identical blobs on this revision.
- Vision-enabled path (`vision.enabled=true`) is F-124 acceptance scope, not re-executed here.
- Reviewer did not re-run `scripts/test-all.ps1` or `scripts/check_layers.py`; QA w2 reports `check_layers.py` OK (235 files) and ruff clean on this HEAD.
- Pre-existing Pyright editor diagnostics in the oracle are not a declared gate; ruff is clean.
