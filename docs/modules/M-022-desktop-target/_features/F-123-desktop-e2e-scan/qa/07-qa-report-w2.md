---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
generated-at: 2026-12-23
validation-revision: 2d61771abd1f58bd562fafd458ae85aa46cf4bfd
work-order: WO-f123-verify
inputs: [feature-brief.md, design/00-design-plan.md, qa/acceptance-map.json, qa/07-qa-report-w1.md, reviewer/08-review-report.md, dev/05-dev-w1-f-123-desktop-e2e-scan.md]
---

# QA Wave 2 Report — F-123 Desktop Accessibility Scan & Suite

## Scope
Independent verification on committed candidate `HEAD = 2d61771abd1f58bd562fafd458ae85aa46cf4bfd` (matches validation revision). `app/targets/desktop.py` bytes at HEAD are identical to the reviewed candidate `6cf281fcb` (`git diff 6cf281fcb HEAD -- app/targets/desktop.py` empty) and were not edited by this stage; no app source (`desktop.py`, `test_architect.py`, `api_test.py`, `test_artifact.py`) touched. Only delta this stage authored: `tests/test/test_target_desktop_scan.py` +4 assertions (AC-16 fatal partial `truncated_reason == "navigation_error"`, 3 sites + AC-18 failed-rescan loop), all existing assertions kept. `qa/acceptance-map.json` unchanged (10 entries; all 10 oracle `def`s resolved in their declared files: 7 in `test_target_desktop_scan.py` at :389,:447,:505,:536,:645,:676,:733 and 3 reused in `test_target_desktop.py` at :123,:337,:755).

## Verification battery (executed on candidate)
| # | Command (cwd) | Exit | Deciding output |
|---|---|---|---|
| 1 | `pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` (`services/agent-orchestrator`) — test_runner receipt `run_call_00_AWOls6tKO6PM3Xc306Qi9943` | 0 | `25 passed, 25 total` (`25 passed in 5.22s`) |
| 1b | Same command — run A (`bash`) | 0 | `25 passed in 4.14s` |
| 1c | Same command — run B (`bash`, repeatability) | 0 | `25 passed in 4.25s` |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |

25-test count matches dispatch baseline receipt `run_call_00_hugWJIvIUQsuTr8r7Pm85500` (25 passed) and is reproduced three times on the candidate (typed run + two bash runs).

## AC-16 oracle delta (this stage)
`services/agent-orchestrator/tests/test/test_target_desktop_scan.py` (committed working-tree delta, +4 lines):
- AC-16 mid-scan snapshot failure `TARGET_ERROR` (`:607`) → `truncated_reason == "navigation_error"` beside typed `error_code`.
- AC-16 mid-scan `TOOL_UNAVAILABLE` (`:625`) → `truncated_reason == "navigation_error"` beside typed `error_code`.
- AC-16 relocation snapshot failure (`:638`) → `truncated_reason == "navigation_error"`, `error_code in ERROR_CODES`.
- AC-18 failed-rescan loop over main-loop/relocation/relocation-tool (`:720`) → `truncated_reason == "navigation_error"` per label.
These pin `app/targets/desktop.py:1269-1281` (fatal `truncated_reason="navigation_error"` inside closed `_TRUNCATION` at `:641-650`, typed cause in `error_code`), closing the reviewer's low-impact suggestion (`08-review-report.md`:19).

## Per-AC verification summary (AC-13..AC-19)
- **AC-13** green — opt-in gate before side effects, `TARGET_DISABLED` 403 / `NOT_FOUND` / `INVALID_ARGS` / `TOOL_UNAVAILABLE` 503, 0 spawn/rows/artifacts; `TARGET_SETTING_KEYS == ("targets.enabled",)` default `False` (oracle `:389-444`, `:772-773`).
- **AC-14** green — 3-screen SiteModel, titles/depths/parents, cycle not re-expanded, repeat `site_hash` stable (`:447-501`).
- **AC-15** green — BFS edges, trigger `{page_url,role,name}`, `TAP_ROLES` filtering, textbox never tapped (`:505-533`).
- **AC-16** green — budget boundaries `max_states`/`max_depth`/`max_errors`, overrides, `tree_truncated`, `no_app_ref`; mid-scan fatal partial unsaved with typed `error_code` and now `truncated_reason == "navigation_error"` (`:536-641`).
- **AC-17** green — 0-flow scan creates no empty suite (`suite_id=None`, `case_count=0`), SiteModel still saved; suite name/description/`criteria_json`/ordered membership on the 3-screen scan (`:645-670`, `:389-501`).
- **AC-18** green — rescan idempotent (same `site_hash`/suite/cases, 1 `site_models` row, 1 suite, ordered membership unchanged) and failed rescan keeps prior SiteModel/suite/cases intact with `truncated_reason == "navigation_error"` (`:676-728`); also serves as repeat-scan idempotency check.
- **AC-19** green — 10-field `DesktopScanResult` present (`error_count==0`, `error_code is None`, `:738-741`), envelope keys, closed `ERROR_CODES`/`HTTP_STATUS`, no new runtime deps, no LLM runtime in `desktop.py`, sockets-blocked offline run, secret masking; relaxed behavioural vision-off oracle (`:793-853`): `vision_assist` `KEYWORD_ONLY` default `None`, `VisionPolicy.evaluate` → `allowed False`/`refusal "VISION_DISABLED"`, `VisionCapturePipeline.capture_redacted` forbidden, scan `page_count==2`, `error_count==0`, 0 `vision_traces`. F-078/F-079 tests green in the 25-test battery.

## Residual recommendations (non-blocking)
1. `services/agent-orchestrator/app/targets/desktop.py:641-650` — `_TRUNCATION` is now enforced at `:1275-1277` and the fatal path uses member `"navigation_error"`; design S3c (`design/00-design-plan.md:28`) wording still says `truncated_reason=code` on fatal stop. Owner: solution-designer / business-analyst — reconcile design/BR-4 wording with AC-16 enum + typed `error_code` (design wording only; runtime oracle is AC-16).
2. `test_target_desktop_scan.py:844-847` depends on F-124 refusal string `VISION_DISABLED` and `VisionCapturePipeline.capture_redacted`; an F-124 rename needs oracle sync. Owner: QA with M-025/F-124.
3. Pre-existing Pyright editor diagnostics in `test_target_desktop_scan.py` (optional `None` subscript/arg warnings on dict-typed model values, e.g. `:457-458,:512,:531,:684,:699`); not a declared gate for this service (ruff is clean) and not introduced by this delta.

## Notes
- `assumption`: whole-project `scripts/test-all.ps1` is the orchestrator's project gate; per dispatch battery this seat ran the bounded F-123 three-file pytest (three runs), service ruff and `check_layers.py` on the candidate rather than the full-project script (shared worktree carries unrelated in-flight changes from other modules).
- `note`: no app source diff, so no journal entry for this stage.
- `note`: this stage's test-oracle delta is in the working tree for the engine's lane delivery commit; if the validator claim requires a clean committed candidate, the delivery commit must include `tests/test/test_target_desktop_scan.py`.
