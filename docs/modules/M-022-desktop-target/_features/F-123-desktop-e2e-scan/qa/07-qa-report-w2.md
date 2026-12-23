---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
generated-at: 2026-12-23
validation-revision: 3ff9069b7bbb08af6cec2f3c257a80342561ba76
work-order: WO-f123-verify
inputs: [feature-brief.md, design/00-design-plan.md, qa/acceptance-map.json, qa/07-qa-report-w1.md, dev/05-dev-w1-f-123-desktop-e2e-scan.md]
---
# QA Wave 2 Report — F-123 Desktop Accessibility Scan & Suite

## Scope
Fresh verification on HEAD `3ff9069b7bbb08af6cec2f3c257a80342561ba76` after rollback (bounded `white_box_scopes.F-123` row added to `docs/intel/_gates.json`; prior report/reviewer archived to `.archive/2026-12-23T11-25-09Z/`). Code/oracle blob-identical to verified candidate: `app/targets/desktop.py` = `32b6a4dae400` (delivery `87bdfdf56`), `tests/test/test_target_desktop_scan.py` = `0dd26d45670d`; worktree clean for app/tests; no app source edited. `qa/acceptance-map.json` unchanged (10 entries: 7 AC-13..AC-19 oracles at `test_target_desktop_scan.py` :389,:447,:505,:536,:645,:676,:733; 3 reused F-078 at `test_target_desktop.py` :123,:337,:755). Design aligned: `design/00-design-plan.md:28` (S3c) and `:47` (AC-16) state `truncated_reason="navigation_error"` in `_TRUNCATION` + typed `error_code`, matching `desktop.py:1269-1281`.

## Verification battery (executed on HEAD 3ff9069b7)
| # | Command (cwd) | Exit | Deciding output |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` (`services/agent-orchestrator`) — test_runner receipt `run_call_02_NdfUVY7zylOCDHHjhiMa7021` | 0 | `25 passed, 25 total` (`25 passed in 3.88s`) |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |

The 25-test battery includes AC-18 repeat-scan idempotency (same `site_hash`/suite/cases, 1 `site_models` row, ordered membership unchanged, 0 membership writes) as the fresh-scan repeat check.

## AC-16 oracle delta
`test_target_desktop_scan.py` :607,:625,:638,:720 assert `truncated_reason == "navigation_error"` beside typed `error_code` (mid-scan TARGET_ERROR, TOOL_UNAVAILABLE, relocation snapshot, AC-18 failed-rescan loop), pinning `desktop.py:1269-1281` and closing the reviewer's round-4 suggestion.

## Per-AC verification summary (AC-13..AC-19)
- **AC-13** green — gate-first `TARGET_DISABLED` 403 / `NOT_FOUND` / `INVALID_ARGS` / `TOOL_UNAVAILABLE` 503, zero spawn/rows/artifacts; `TARGET_SETTING_KEYS == ("targets.enabled",)` default `False` (`:389-444`, `:772-773`).
- **AC-14** green — 3-screen SiteModel titles/depths/parents, cycle not re-expanded, repeat `site_hash` stable (`:447-501`).
- **AC-15** green — BFS edges, trigger `{page_url,role,name}`, `TAP_ROLES` filtering, textbox never tapped (`:505-533`).
- **AC-16** green — `max_states`/`max_depth`/`max_errors` bounds, overrides, `tree_truncated`, `no_app_ref`; fatal mid-scan unsaved partial (`case_count=0`, `suite_id=None`, 0 rows) with typed `error_code` and `truncated_reason=="navigation_error"` (`:536-641`).
- **AC-17** green — 0-flow scan creates no empty suite (`suite_id=None`), SiteModel saved; suite name/description/`criteria_json`/ordered membership on 3-screen scan (`:645-670`, `:389-501`).
- **AC-18** green — rescan idempotent; failed rescan keeps prior SiteModel/suite/cases intact with `truncated_reason=="navigation_error"` (`:676-728`).
- **AC-19** green — frozen 10-field `DesktopScanResult`, closed `ERROR_CODES`/`HTTP_STATUS`, no new deps, no LLM runtime, sockets-blocked offline, secret masking; behavioural vision-off oracle (`:793-853`): `vision_assist` kw-only default `None`, `VISION_DISABLED` refusal (`:850`), `capture_redacted` forbidden (`:824`), socket blocked (`:810`), 0 `vision_traces`. F-078/F-079 green in the 25-test battery.

## Residual recommendations (non-blocking)
1. `design/00-design-plan.md:20` NFR-3 still says "partial `SiteModel` persisted" vs settled S3c unsaved-partial — owner solution-designer.
2. `test_target_desktop_scan.py:844-851` pins F-124 `VISION_DISABLED`/`capture_redacted`; rename needs oracle sync — owner QA with M-025/F-124.
3. Pre-existing Pyright editor warnings in `test_target_desktop_scan.py`; not a declared gate (ruff clean).

## Notes
- `assumption`: bounded F-123 three-file pytest (matches declared `white_box_scopes.F-123`), service ruff and `check_layers.py` run on HEAD instead of whole-project `scripts/test-all.ps1` on the shared worktree.
- `note`: no app source diff, no journal entry; report rewritten after rollback.
