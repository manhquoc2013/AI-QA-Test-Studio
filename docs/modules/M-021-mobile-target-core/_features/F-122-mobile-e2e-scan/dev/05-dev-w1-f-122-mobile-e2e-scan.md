# F-122 Mobile E2E Scan — Backend Wave-1 Dev Summary
Verdict: Pass (plan reconciliation after designer replan round 3; HEAD `d0ba5aee261de536349d91ba3f553dc962ffb5d8`)
## Work orders delivered
- WO-F122-scan → implemented (`app/targets/scan.py`): D-2 SiteModel scan, D-4 pre-checks, caps/node_cap halts, typed partial-persist errors, `class_bounds` locator `{strategy,value=class_name,bounds}` (F-2), shared `APP_REF_RE` (N-2).
- WO-F122-suite → implemented (`app/targets/mobile_suite.py`): D-3 suite `android:e2e:<app_ref>`, `mcase-<h>` cases, replay steps + F-077 `machine_checks` (accepted F-6 superset) + bindings, NO_FLOWS 422, idempotent regen, iOS 501 (F-1), suite via `Repository.create_suite(suite_id="SUITE-"+sha256("android-e2e|proj|app_ref")[:16])` + `add_suite_case(order_no=flow_index)` (F-3), concurrent first-suite/membership race closed (N-1).
- WO-F122-surface → implemented (`app/api/targets_router.py`, `app/targets/__init__.py`): token-gated POST /targets/scan + /targets/suites, 16 KiB `MAX_MOBILE_BODY_BYTES`, `run_in_threadpool`; package exports both services + `APP_REF_RE`.
## Plan reconciliation (designer replan round 3, commit d0ba5aee2)
- No code change required: re-read `design/00-design-plan.md` against the 4 files — D-1 routes/bodies/16 KiB/`run_in_threadpool`/`latest(project_id)` fallback (`mobile_suite.py:65-68`), D-2 constants/screen_key/locator ladder/flows+edges/bounds+halts (`scan.py:23-26,57-94,164-173,267-271`), D-3 suite name/case id/`machine_checks` superset (`mobile_suite.py:119-133,221-223,321-324`), D-4 pre-check order/partial persist/fail-open service default (`scan.py:219-257,439-467`; `targets_router.py:160-203`), R-4 bounds-then-XML-index candidate order (`scan.py:106-117`) all match the revised text; `git status --porcelain` on the 4 files empty at d0ba5aee2.
- Accepted residuals documented in plan, not code changes: F-4 fail-open direct-service default (route passes `settings`; 403 proven), F-5/F-10 two-bracket bounds regex deferred to F-075 (`android.py:28,76-80`), F-6 `machine_checks` superset, F-9 `latest` fallback.
## Files changed
- None in this reconciliation; prior rework: `mobile_suite.py` (N-1, N-2), `__init__.py` (N-2 `APP_REF_RE`), `scan.py` (N-2); `targets_router.py` unchanged since wave 1.
## Tests owed (QA owns tests/)
- Probe for the N-1 path, e.g. in `tests/test/test_target_mobile_w2_edges.py`: patch `repository.list_suites` / `list_suite_cases` to miss once, call `generate_mobile_suite` → same `suite_id`, `created=0`, no IntegrityError (guards AC-28/AC-29 concurrency).
- Throwaway repro `test_f122_n1_race.py` in the session scratch dir (not committed): red before fix — `sqlite3.IntegrityError: UNIQUE constraint failed: test_suites.project_id, test_suites.name` (`run_call_00_2LLHYVN86RW04gmUNVQi3186`) and `suite_cases.suite_id, suite_cases.case_id` (`run_call_00_ET_mo6ZyJtANalb7LdA1yE78892`); green 2/2 after (`run_call_00_ET_mgpG4a9Bc99OoxoFMNih9390`).
## Gates run (fresh at HEAD d0ba5aee261de536349d91ba3f553dc962ffb5d8)
- `pytest tests/test/test_target_mobile_scan.py tests/test/test_target_mobile_suite.py tests/test/test_target_mobile_route.py tests/test/test_target_mobile_compat.py tests/test/test_target_mobile_w2_edges.py tests/test/test_target_mobile_evidence.py -q` (workdir `services/agent-orchestrator`) → exit 0, 32 passed / 32 in 9.83s (`run_call_00_BPpD9JJLWEO0TTdMpt059672`).
- `python -m ruff check app tests` (workdir `services/agent-orchestrator`) → exit 0, All checks passed.
- `python scripts/check_layers.py` (repo root) → exit 0, 235 files scanned, imports clean; no separate Python typecheck gate declared (ruff + check_layers are the Python gates).
## Data and contract changes
- none persisted: SiteModelStore 6 tables (schema v10), no migration, id formats and HTTP bodies unchanged; additive package export `app.targets.APP_REF_RE`.
## Method
- Design plan D-1..D-4 unchanged by this pass; prior N-1 optimistic catch-and-reconcile on the existing Repository API, N-2 one package-level constant.
## Open risks with an owner
- R-4 (owner: F-075 adapter maintainer) `android.py:28,76-80` `_BOUNDS_RE` parses only `[x1,y1,x2,y2]` → `[0,0,0,0]` on uiautomator `[x1,y1][x2,y2]`; `scan.py:106-117` keeps bounds-then-XML-index order until fixed (F-5/F-10 deferred in plan).
- R-2 (owner: M-032 designer) switch to F-108/F-109 suite service/assertion kinds when they land, HTTP unchanged; N-2 residual `android.py:27`, `ios.py:27`, `desktop.py:31` private `_APP_REF_RE` copies (out of F-122 scope) — owner adapter maintainers; note `qa/07-qa-report-w2.md` receipts predate the rework — release gate re-runs QA wave-2 on validation rev `8ca7ac875` and adds the N-1 concurrent-suite probe.
