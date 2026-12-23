---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
generated-at: 2026-12-23
validation-revision: 9863126ba3fdfd49cd5d0e186ee0ef85bafa3f5e
work-order: WO-f123-verify
inputs: [feature-brief.md, design/00-design-plan.md, qa/acceptance-map.json, qa/07-qa-report-w1.md, reviewer/08-review-report.md, dev/05-dev-w1-f-123-desktop-e2e-scan.md]
---

# QA Wave 2 Report — F-123 Desktop Accessibility Scan & Suite

## Scope
Independent verification on committed candidate `HEAD = 9863126ba3fdfd49cd5d0e186ee0ef85bafa3f5e` (matches validation revision). No app source edited (`desktop.py`, `test_architect.py`, `api_test.py`, `test_artifact.py` untouched by this stage). `qa/acceptance-map.json` unchanged — 10 entries, every `test_name` resolves to a `def` in its declared oracle file (7 in `test_target_desktop_scan.py`, 3 reused in `test_target_desktop.py`). `git status --porcelain` clean on `app/targets/desktop.py`, `tests/test/test_target_desktop*.py`, `pyproject.toml`, F-123 docs.

## Verification battery (executed on candidate)
| # | Command (cwd) | Exit | Deciding output |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` (`services/agent-orchestrator`) — run A; test_runner receipt `run_call_00_Wq8flSMe5eclBX50EsRO2678` → 25/25 passed | 0 | `25 passed in 3.48s` |
| 1b | Same command — run B (repeatability) | 0 | `25 passed in 4.51s` |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (root) | 0 | `check_layers: OK — 228 file(s) scanned, imports clean` |

25-test count equals baseline receipt `run_call_00_h1Rj0NH6FpcG20jOBV6X5287` (QA wave-1 rework 6), reproduced twice on the committed candidate.

## Per-AC verification summary (AC-13..AC-19)
- **AC-13** green — opt-in gate, profile errors, missing tool, 0 side effects; `TARGET_SETTING_KEYS == ("targets.enabled",)` default `False`, `TARGET_DISABLED` 403, `TOOL_UNAVAILABLE` 503 (oracle :770-773).
- **AC-14** green — 3-screen SiteModel, titles/depths/parents, cycle not re-expanded, repeat `site_hash` stable.
- **AC-15** green — BFS edges, trigger shape, `TAP_ROLES` filtering, textbox never tapped.
- **AC-16** green — budget boundaries `max_states`/`max_depth`/`max_errors`, `tree_truncated`, mid-scan fatal partial unsaved with typed `error_code`.
- **AC-17** green — 0-flow scan creates no empty suite, SiteModel still saved.
- **AC-18** green — rescan idempotent (same `site_hash`/suite/cases) and failed rescan keeps prior SiteModel/suite/cases; also serves as repeat-scan idempotency check.
- **AC-19** green — 10-field `DesktopScanResult` (`error_count==0`, `error_code is None`), envelope keys, closed `ERROR_CODES`/`HTTP_STATUS`, no new runtime deps, no LLM runtime in `desktop.py`, sockets-blocked offline run, secret masking; **relaxed behavioural vision-off oracle** read at `test_target_desktop_scan.py:789-850`: `vision_assist` is `KEYWORD_ONLY` default `None`; `VisionPolicy.evaluate` → `allowed False` / `refusal "VISION_DISABLED"`; `VisionCapturePipeline.capture_redacted` forbidden; `socket.socket.connect` blocked; scan completes `page_count==2`, `error_count==0`, `vision_traces==0`, `vision_assist.calls==0`. F-078/F-079 tests green in the 25-test battery.

## Residual recommendations (non-blocking)
1. `services/agent-orchestrator/app/targets/desktop.py:641-650` — `_TRUNCATION` unreferenced; `:1270` sets `truncated_reason = fatal_code`, a code outside the closed AC-16 enum (design S3c documents `truncated_reason=code`). Owner: solution-designer / business-analyst — reconcile brief with design S3c or map to an enum member and drop/use `_TRUNCATION`. Standing reviewer round-2 suggestion; not a blocker.
2. `test_target_desktop_scan.py:844-846` depends on F-124 refusal string `VISION_DISABLED` and `VisionCapturePipeline.capture_redacted`; an F-124 rename needs oracle sync. Owner: QA with M-025/F-124.

## Notes
- `assumption`: whole-project `scripts/test-all.ps1` is the orchestrator's project gate; per dispatch battery this seat ran the bounded F-123 three-file pytest (twice), service ruff and `check_layers.py` on the candidate rather than the full-project script (shared worktree has unrelated in-flight changes).
- `note`: no source diff, so no journal entry for this stage.
