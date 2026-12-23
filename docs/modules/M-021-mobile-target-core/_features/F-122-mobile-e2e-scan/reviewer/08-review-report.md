---
feature-id: F-122
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- Oracle receipts: dev rework run `run_call_00_DuT4XTVUvO5HlYa24yC34332` → 26 passed / 26 (4 wave-1 oracle files + `test_target_mobile_w2_edges.py`) on the reworked content; QA w1 `run_call_00_UO3cSYvAC3zyLe…` 20/20; QA w2 report Pass (`run_call_00_hdckdolAqVCr3j5ELaWz9637` 20/20, `run_call_00_lvWiTjruLgHfDxQLNaiA5212` 6/6) but committed at `c1ddd4215` BEFORE rework `8098a0ad5` → release gate must re-run QA on `4017fc6b5`. Reviewer did not re-run pytest: code-reviewer seat holds no `test_runner` and bash refuses `python -m pytest` (policy).
- Ruff re-run by reviewer at `4017fc6b5`: `python -m ruff check app/targets/scan.py app/targets/mobile_suite.py app/targets/__init__.py app/api/targets_router.py` → exit 0, All checks passed.
- Diff reviewed: `git show 8098a0ad5 -- .../scan.py .../mobile_suite.py`; `git diff --stat 8098a0ad5 HEAD` empty for the four impl files; five oracle files unchanged since `54babb089`; `ba/00-lean-spec.md`, `design/00-design-plan.md`, updated `dev/05-dev-w1-f-122-mobile-e2e-scan.md`, `qa/07-qa-report-w2.md`.
## Scope inspected
Full read of reworked paths: `scan.py:78-95` (`_locators`), `mobile_suite.py:8-21,185-208,258-282,300-348,350-437`; `repository.py` `create_suite/list_suites/list_suite_cases/add_suite_case`; `targets_router.py`; `targets/__init__.py`; oracle tests + `mobile_e2e_oracle_support.py`; `test_target_mobile_w2_edges.py`.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| R-1 resolved (F-1,F-2,F-3,F-7,F-8) | — | `mobile_suite.py:270-281,322-348,422-427`; `scan.py:89-94`; `mobile_suite.py:192-208` | prior blockers: ios→422, class_bounds shape, raw-SQL suite write, app_ref regex, back-step shape | ios→501 `UNSUPPORTED_PLATFORM`; class_bounds `{strategy,value:class_name,bounds}`; `create_suite(suite_id="SUITE-"+sha256("android-e2e|{project_id}|{app_ref}")[:16])` + `add_suite_case(order_no=flow_index)`; `_APP_REF_RE` reused; back step `page_url=child`, `locators: []` | none — verified by code read; no oracle pins the `bounds` key or suite+iOS (add in QA) | — |
| N-1 | medium × rare | `mobile_suite.py:328-348` | two concurrent `POST /targets/suites` for the same project+app both miss in `list_suites` and the second `create_suite` raises `sqlite3.IntegrityError` (unique name/id) uncaught → 500 (AC-29 "không 500") | lookup + `create_suite` are now two separate repository operations; `repository.py:1580-1603` re-raises; `targets_router.py:199-202` maps only `TargetError` | catch `sqlite3.IntegrityError` and re-read the suite by name, or serialize lookup+insert under one `write_tx` | backend-developer |
| N-2 nit | low × certain | `mobile_suite.py:21` | third copy of the app-ref regex (AP-CODE-DUPLICATE) can drift from `scan.py:28` / `android.py:27` | identical literal in all three | import one shared constant | backend-developer |
| F-4 kept | medium × possible | `mobile_suite.py:265-269` | `generate_mobile_suite` still skips `targets.enabled` when called with `settings=None` and `enabled_reader=None` | route passes `settings` (`targets_router.py:197`); w2 probe proves 403 disabled; dev rationale = wave-1 oracle calls service without settings (`mobile_e2e_oracle_support.py:457-464`) | accepted as tracked residual; align oracle helper if D-4 fail-closed is enforced at service level | backend-developer + QA |
| F-5 kept | low × likely | `scan.py:109-118` | bounds tie-break is document index, not D-2 `(role,name,resource_id,ref)` | F-075 `_parse_bounds` (`android.py:28`) still returns zeros on uiautomator bounds | fix in F-075 then restore D-2 tie-break | F-075 adapter maintainer |
| F-6 kept | low × certain | `mobile_suite.py:117-131` | `machine_checks` adds a `ui_contains` per interactive element, not only the page title | D-3 names `app_running` + first page title (`design:13`); dev keeps superset for masked api_key flow | amend D-3 or trim the check list | solution-designer |
| F-9 kept | low × possible | `mobile_suite.py:63-66` | suite body with neither `site_hash` nor `site_model_id` uses `store.latest(project_id)` | D-1 body names `site_hash|site_model_id` (`design:11`) | document fallback in D-1 or require a selector | solution-designer |
| F-10 residual | medium × likely (pre-existing) | `android.py:28,76-80` | `_BOUNDS_RE` accepts only `[x1,y1,x2,y2]`, uiautomator emits `[x1,y1][x2,y2]` → bounds `[0,0,0,0]`, `class_bounds` values collide | dev residual note (`dev/05…:22`); regex read | fix two-bracket form + add real-bounds oracle | F-075 adapter maintainer |
## Verdict
Pass — F-1..F-3 (and F-7/F-8) verified fixed in the reworked diff; no regressions in scan determinism, masking, 16 KiB cap, token gate, threadpool, typed errors or no-touch; non-blocking N-1 (concurrent first-suite race → 500), N-2 (duplicate regex) and tracked residuals F-4/F-5/F-6/F-9/F-10. No blocking findings remain.
## Untested edges
Reviewer did not re-run pytest (seat lacks `test_runner`; bash refuses pytest) — relies on dev rework receipt `run_call_00_DuT4XTVUvO5HlYa24yC34332` (26/26) and QA w1/w2 receipts, which for QA w2 predate rework `8098a0ad5` → QA must re-run on `4017fc6b5` at the release gate. Oracles do not pin `class_bounds.bounds`, suite-path iOS 501, or the concurrent-create path.
