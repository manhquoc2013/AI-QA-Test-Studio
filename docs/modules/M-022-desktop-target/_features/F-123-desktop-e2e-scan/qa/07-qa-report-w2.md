---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
generated-at: 2026-12-23
validation-revision: 96290c96b4d0c18b2e68cc7a68fdbb7b3faab513
work-order: WO-f123-verify
inputs: [feature-brief.md, design/00-design-plan.md, qa/acceptance-map.json, qa/07-qa-report-w1.md, reviewer/08-review-report.md, dev/05-dev-w1-f-123-desktop-e2e-scan.md]
---

# QA Wave 2 Report — F-123 Desktop Accessibility Scan & Suite

## Scope
Independent verification on committed candidate `96290c96b4d0c18b2e68cc7a68fdbb7b3faab513` (assigned validation revision). HEAD advanced once to `1913314b8` by a P9 docs/outcomes cleanup commit; `git diff --stat 96290c96b 1913314b8 -- services/agent-orchestrator .../qa/acceptance-map.json` is empty, so code and tests are identical on both revisions. `app/targets/desktop.py` is byte-identical to reviewed candidate `6cf281fcb` (fix `87bdfdf56`) and was not edited by this stage; no app source (`desktop.py`, `test_architect.py`, `api_test.py`, `test_artifact.py`) touched. This stage's delta (already committed in `fc6586fe4`): `tests/test/test_target_desktop_scan.py` +4 assertions for AC-16 fatal `truncated_reason == "navigation_error"` at :607, :625, :638 and :720, all existing assertions kept. `qa/acceptance-map.json` unchanged (10 entries; all 10 oracle `def`s resolved in declared files: 7 in `test_target_desktop_scan.py` at :389,:447,:505,:536,:645,:676,:733; 3 reused F-078 in `test_target_desktop.py` at :123,:337,:755). Design plan reconciled before this run: `design/00-design-plan.md:28` (S3c) and `:47` (AC-16 row) now state `truncated_reason="navigation_error"` + typed `error_code`, matching the landed runtime (`desktop.py:1269-1281`) and oracle.

## Verification battery (executed on candidate)
| # | Command (cwd) | Exit | Deciding output |
|---|---|---|---|
| 1 | `pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` (`services/agent-orchestrator`) — test_runner receipt `run_call_00_Bz0jZt61oUclAtYt2iZL9429` | 0 | `25 passed, 25 total` (`25 passed in 3.91s`) |
| 1b | Same command — bash repeat | 0 | `25 passed in 4.98s` |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |

25-test count matches the dispatch baseline `run_call_00_HeCx6Omm99G6YYF8OTv93477` (25 passed) and is reproduced by the current typed receipt plus the bash repeat.

## AC-16 oracle delta (verified on candidate)
`services/agent-orchestrator/tests/test/test_target_desktop_scan.py` (4 assertions; kept through HEAD):
- :607 — AC-16 mid-scan snapshot failure `TARGET_ERROR` → `truncated_reason == "navigation_error"` beside typed `error_code`.
- :625 — AC-16 mid-scan `TOOL_UNAVAILABLE` → `truncated_reason == "navigation_error"` beside typed `error_code`.
- :638 — AC-16 relocation snapshot failure → `truncated_reason == "navigation_error"`, `error_code in ERROR_CODES`.
- :720 — AC-18 failed-rescan loop (main-loop/relocation/relocation-tool) → `truncated_reason == "navigation_error"` per label.
These pin `app/targets/desktop.py:1269-1281` (fatal `truncated_reason="navigation_error"` inside closed `_TRUNCATION` at `:641-650`, typed cause in `error_code`), closing the reviewer's low-impact suggestion (`reviewer/08-review-report.md:19`).

## Per-AC verification summary (AC-13..AC-19)
- **AC-13** green — opt-in gate before side effects, `TARGET_DISABLED` 403 / `NOT_FOUND` / `INVALID_ARGS` / `TOOL_UNAVAILABLE` 503, 0 spawn/rows/artifacts; `TARGET_SETTING_KEYS == ("targets.enabled",)` default `False` (oracle `:389-444`, `:772-773`).
- **AC-14** green — 3-screen SiteModel, titles/depths/parents, cycle not re-expanded, repeat `site_hash` stable (`:447-501`).
- **AC-15** green — BFS edges, trigger `{page_url,role,name}`, `TAP_ROLES` filtering, textbox never tapped (`:505-533`).
- **AC-16** green — budget boundaries `max_states`/`max_depth`/`max_errors`, overrides, `tree_truncated`, `no_app_ref`; mid-scan fatal partial unsaved (`case_count=0`, `suite_id=None`, 0 rows) with typed `error_code` and `truncated_reason == "navigation_error"` (`:536-641`).
- **AC-17** green — 0-flow scan creates no empty suite (`suite_id=None`, `case_count=0`), SiteModel still saved; suite name/description/`criteria_json`/ordered membership on the 3-screen scan (`:645-670`, `:389-501`).
- **AC-18** green — rescan idempotent (same `site_hash`/suite/cases, 1 `site_models` row, 1 suite, ordered membership unchanged) and failed rescan keeps prior SiteModel/suite/cases intact with `truncated_reason == "navigation_error"` (`:676-728`); also serves as repeat-scan idempotency check.
- **AC-19** green — frozen 10-field `DesktopScanResult` (`error_count==0`, `error_code is None`), envelope keys, closed `ERROR_CODES`/`HTTP_STATUS`, no new runtime deps, no LLM runtime in `desktop.py`, sockets-blocked offline run, secret masking; relaxed behavioural vision-off oracle (`:793-853`): `vision_assist` `KEYWORD_ONLY` default `None`, `VisionPolicy.evaluate` → `allowed False`/`refusal "VISION_DISABLED"`, `VisionCapturePipeline.capture_redacted` forbidden, scan completes `page_count==2`, `error_count==0`, 0 `vision_traces`. F-078/F-079 tests green in the 25-test battery.

## Residual recommendations (non-blocking)
1. `design/00-design-plan.md:20` (NFR-3 row) still carries the phrase "partial `SiteModel` persisted" while S3c (`:28`) and AC-16 row (`:47`) state the settled unsaved-partial semantics; left untouched by the designer's replan scope. Owner: solution-designer — align NFR-3 wording in a docs touch if desired.
2. `test_target_desktop_scan.py:844-847` depends on F-124 refusal string `VISION_DISABLED` and `VisionCapturePipeline.capture_redacted`; an F-124 rename needs oracle sync. Owner: QA with M-025/F-124.
3. Pre-existing Pyright editor diagnostics in `test_target_desktop_scan.py` (optional `None` subscript/arg warnings on dict-typed model values, e.g. `:457-458,:512,:531,:684,:699`); not a declared gate for this service (ruff is clean) and not introduced by the AC-16 delta.

## Notes
- `assumption`: whole-project `scripts/test-all.ps1` is the orchestrator's project gate; per dispatch battery this seat ran the bounded F-123 three-file pytest (typed receipt + bash repeat), service ruff and `check_layers.py` on the candidate rather than the full-project script (shared worktree carries unrelated in-flight changes from other modules).
- `note`: no app source diff, so no journal entry for this stage.
- `note`: the AC-16 oracle assertions and this report are already committed (`fc6586fe4`); working tree for F-123 code/tests is clean on `1913314b8`.
