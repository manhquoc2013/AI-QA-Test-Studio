---
feature-id: F-122
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- Ruff re-run by reviewer on current HEAD `011e6868e` (validation rev `8ca7ac875` + P9 commits; `git diff --stat 6cde78490 HEAD` empty for the 4 impl files and 5 oracle files; N-1/N-2 rework = `git show 6cde78490`): `python -m ruff check app/targets/scan.py app/targets/mobile_suite.py app/targets/__init__.py app/api/targets_router.py` → exit 0, All checks passed (re-run fresh after this report). Pyright LSP diagnostics on `scan.py`, `mobile_suite.py`, `__init__.py` → no findings in these three files (only unrelated pre-existing workspace errors).
- Pytest NOT re-run by reviewer: code-reviewer seat holds no `test_runner`; bash refuses `python -m pytest` (policy). Cited dev receipt `run_call_00_OkOiY1KGLY597KHHIiFB3968` → 32 passed / 32 on `pytest tests/test/test_target_mobile_{scan,suite,route,compat,w2_edges,evidence}.py -q` after the last edit; dev scratch N-1 repro receipts `run_call_00_2LLHYVN86RW04gmUNVQi3186` (red) / `run_call_00_ET_mgpG4a9Bc99OoxoFMNih9390` (green 2/2).
- QA wave-2 report (`qa/07-qa-report-w2.md`) receipts predate `6cde78490` → release gate re-runs QA on `8ca7ac875`. Docs read: `ba/00-lean-spec.md`, `design/00-design-plan.md` D-1..D-4, updated `dev/05-dev-w1-f-122-mobile-e2e-scan.md`.
## Scope inspected
Current committed bytes: `app/targets/__init__.py:1-44`, `scan.py:8-30,80-95,230-245`, `mobile_suite.py:8-22,265-285,320-366,430-456`, `repository.py:129-140,1748-1750`; `targets_router.py` unchanged; 5 oracle files + `test_target_mobile_w2_edges.py` unchanged since `54babb089`/`c1ddd4215`.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| R-1 resolved (N-1) | — | `mobile_suite.py:328-366,443-456` | concurrent first suite / membership insert raised raw `sqlite3.IntegrityError` → 500 | `create_suite` UNIQUE conflict → `is_unique_conflict` (`repository.py:137-139`) → re-read by name, re-raise other/absent; `add_suite_case` conflict → re-read membership, accept if present | none — verified; QA probe still owed (`dev/05…:14`) | — |
| R-2 resolved (N-2) | — | `__init__.py:4-11,28`; `scan.py:16,243`; `mobile_suite.py:17,279` | duplicate app-ref regex could drift | one `APP_REF_RE` bound above submodule imports (`# noqa: E402` explained), exported; local copies + `re` import removed | none — verified; android/ios/desktop private copies remain outside F-122 scope (F-074/F-075/F-076/F-078) | adapter maintainers |
| F-1..F-3 re-verified | — | `mobile_suite.py:270-273,322-326`; `scan.py:89-91`; `mobile_suite.py:353-366,445-456` | regression of the prior blockers | ios→501 `UNSUPPORTED_PLATFORM`; `class_bounds` `{strategy,value:class_name,bounds}`; suite via `create_suite` pinned `SUITE-<sha256("android-e2e\|proj\|app_ref")[:16]>` + `add_suite_case(order_no=flow_index)` | none | — |
| F-4 kept | medium × possible | `mobile_suite.py:264-268` | `generate_mobile_suite` skips `targets.enabled` when called without `settings`/`enabled_reader` | route passes `settings` (`targets_router.py:197`); w2 probe proves 403; oracle calls without gate args (`mobile_e2e_oracle_support.py:457-464`) | accepted residual; align oracle helper if service-level fail-closed is required | backend-developer + QA |
| F-5 kept | low × likely | `scan.py:97-118` | bounds tie-break is document index, not D-2 `(role,name,resource_id,ref)` | F-075 `_parse_bounds` (`android.py:27-28`) still zeros on uiautomator bounds | restore D-2 tie-break after F-075 fix | F-075 adapter maintainer |
| F-6 kept | low × certain | `mobile_suite.py:119-132` | `machine_checks` adds `ui_contains` per interactive element | D-3 names `app_running` + first page title (`design:13`) | amend D-3 or trim | solution-designer |
| F-9 kept | low × possible | `mobile_suite.py:48-66` | no `site_hash`/`site_model_id` uses `store.latest(project_id)` | D-1 body names a selector (`design:11`) | document in D-1 or require selector | solution-designer |
| F-10 residual | medium × likely (pre-existing) | `android.py:27-28,76-80` | `_BOUNDS_RE` accepts only `[x1,y1,x2,y2]`; uiautomator emits `[x1,y1][x2,y2]` → bounds `[0,0,0,0]` | dev residual note (`dev/05…:25`); regex read | fix two-bracket form + real-bounds oracle | F-075 adapter maintainer |
## Verdict
Pass — N-1/N-2 verified fixed at current HEAD; F-1..F-3 still hold; no regression to determinism, masking, 16 KiB cap, token gate, threadpool, typed errors, partial-persist or no-touch; remaining F-4/F-5/F-6/F-9/F-10 are non-blocking tracked residuals. No blocking findings.
## Untested edges
Reviewer did not re-run pytest (no `test_runner` in seat; bash refuses pytest) — relies on dev receipt `run_call_00_OkOiY1KGLY597KHHIiFB3968` (32/32); no committed oracle covers the N-1 concurrent path (dev scratch repro only) or `class_bounds.bounds`/suite+ios; QA wave-2 receipts predate `6cde78490` and must be re-run on `8ca7ac875`.
