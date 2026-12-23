# F-122 Mobile E2E Scan — Backend Wave-1 Dev Summary
Verdict: Pass (rework 2 after code-review N-1/N-2 + QA-w2)
## Work orders delivered
- WO-F122-scan → implemented (`app/targets/scan.py`): D-2 SiteModel scan, D-4 pre-checks, caps/node_cap halts, typed partial-persist errors, `class_bounds` locator `{strategy,value=class_name,bounds}` (F-2), shared `APP_REF_RE` (N-2).
- WO-F122-suite → implemented (`app/targets/mobile_suite.py`): D-3 suite `android:e2e:<app_ref>`, `mcase-<h>` cases, replay steps + F-077 checks + bindings, NO_FLOWS 422, idempotent regen, iOS 501 (F-1), suite via `Repository.create_suite(suite_id="SUITE-"+sha256("android-e2e|proj|app_ref")[:16])` + `add_suite_case(order_no=flow_index)` (F-3), concurrent first-suite/membership race closed (N-1).
- WO-F122-surface → implemented (`app/api/targets_router.py`, `app/targets/__init__.py`): token-gated POST /targets/scan + /targets/suites, 16 KiB, run_in_threadpool; package now exports `APP_REF_RE`.
## Files changed (this rework)
- `services/agent-orchestrator/app/targets/mobile_suite.py` — N-1, N-2; `services/agent-orchestrator/app/targets/__init__.py` — N-2 (`APP_REF_RE`); `services/agent-orchestrator/app/targets/scan.py` — N-2; `targets_router.py` unchanged since wave 1.
## Rework for the review findings (what changed and why)
- N-1 (`mobile_suite.py`): `list_suites` + `create_suite` are two repository ops, so two concurrent `POST /targets/suites` for one project+app could both miss; the loser's `create_suite` raised raw `sqlite3.IntegrityError` → 500. Now a UNIQUE conflict (`is_unique_conflict`) re-reads the suite by name and uses its id, any other error re-raises. Same guard around `add_suite_case` (PK suite_id, case_id): on UNIQUE conflict, re-read membership and continue if the row exists.
- N-1 options: `write_tx` lookup+insert rejected — Repository writes submit to the single-writer queue, so calling `create_suite` inside `write_tx` deadlocks, and raw SQL suite writes were rejected at F-3 (design-plan:22). Catch-and-reconcile keeps the Repository API.
- N-2: `APP_REF_RE` defined once in `app/targets/__init__.py` above the submodule imports (`# noqa: E402`, so `scan`/`mobile_suite` can import it back); the local `re` import + `_APP_REF_RE` in both files removed. android/ios/desktop copies untouched (out of F-122 write scope; see risks).
## Tests owed (QA owns tests/)
- Probe for the N-1 path, e.g. in `tests/test/test_target_mobile_w2_edges.py`: patch `repository.list_suites` / `list_suite_cases` to miss once, call `generate_mobile_suite` → same `suite_id`, `created=0`, no IntegrityError (guards AC-28/AC-29 concurrency).
- Throwaway repro `test_f122_n1_race.py` in the session scratch dir (not committed): red before fix — `sqlite3.IntegrityError: UNIQUE constraint failed: test_suites.project_id, test_suites.name` (`run_call_00_2LLHYVN86RW04gmUNVQi3186`) and `suite_cases.suite_id, suite_cases.case_id` (`run_call_00_ET_mo6ZyJtANalb7LdA1yE78892`); green 2/2 after (`run_call_00_ET_mgpG4a9Bc99OoxoFMNih9390`).
## Gates run (fresh, after last edit)
- `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py tests/test/test_target_mobile_w2_edges.py tests/test/test_target_mobile_evidence.py -q` (workdir `services/agent-orchestrator`) → exit 0, 32 passed / 32 (`run_call_00_OkOiY1KGLY597KHHIiFB3968`).
- `python -m ruff check app tests` → exit 0, All checks passed; `python scripts/check_layers.py` (repo root) → exit 0, 235 files scanned, imports clean; no separate typecheck gate declared (ruff + check_layers are the Python gates).
## Data and contract changes
- none persisted: SiteModelStore 6 tables (schema v10), no migration, id formats and HTTP bodies unchanged; additive package export `app.targets.APP_REF_RE`.
## Method
- Design plan D-2/D-4 (scan) + D-3 (suite) unchanged; N-1 by optimistic catch-and-reconcile on the existing Repository API (option chosen above), N-2 by one package-level constant.
## Prior findings kept / open risks
- F-4 fail-open default kept (route passes settings, 403 proven); F-5 XML tie-break kept; F-6 machine_checks superset kept; F-8 back step page_url=child + locators [] fixed; F-9 `latest` fallback kept; F-10 bounds parsing deferred.
- Risk N-2 residual: `android.py:27`, `ios.py:27`, `desktop.py:31` still hold private `_APP_REF_RE` copies (F-074/F-075/F-076/F-078 no-touch list); owner adapter maintainers/orchestrator follow-up. Risk: `android._parse_bounds` parses only `[x1,y1][x2,y2]` → zeros on the uiautomator fixture; owner F-075 maintainer. Note: `qa/07-qa-report-w2.md` receipts predate this rework — release gate re-runs QA wave-2.
