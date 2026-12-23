---
feature-id: F-122
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- Candidate `49fcbf8ea70b7f28cd0e785bbc6a273b4d6c3114` (HEAD): the 4 impl files + 6 test files are clean (`git status --porcelain` empty) and byte-identical to `d0ba5aee2` and `8ca7ac875` (`git diff --stat` empty).
- Ruff re-run by this reviewer on `49fcbf8ea`: `python -m ruff check app/targets/scan.py app/targets/mobile_suite.py app/targets/__init__.py app/api/targets_router.py` (workdir `services/agent-orchestrator`) → exit 0, All checks passed.
- Pytest NOT re-run: this seat has no `test_runner` (tool_search: not available) and bash cannot invoke pytest. Cited dev receipt `run_call_00_BPpD9JJLWEO0TTdMpt059672` → 32 passed / 32 on `pytest tests/test/test_target_mobile_{scan,suite,route,compat,w2_edges,evidence}.py -q` at HEAD `d0ba5aee2`; same bytes on candidate. `check_layers.py` cited from same dev report (exit 0, 235 files).
- QA wave-2 receipts in `qa/07-qa-report-w2.md` are pinned to `aa8462ca` (predate `6cde78490`) → due at release on `49fcbf8ea`.
- Docs read: `ba/00-lean-spec.md` (AC-26..AC-32), revised `design/00-design-plan.md` (D-1..D-4, R-4, R-5), `dev/05-dev-w1-f-122-mobile-e2e-scan.md`, `qa/acceptance-map.json`.
## Scope inspected
Read in full: `app/targets/scan.py:1-558`, `app/targets/mobile_suite.py:1-466`, `app/targets/__init__.py:1-44`, `app/api/targets_router.py:1-203`; key cases of `test_target_mobile_{scan,suite,route,compat,w2_edges}.py`, `mobile_e2e_oracle_support.py:426-465`; verified seams `core.py:21-32`, `store.py:332-338`, `repository.py:137-139`, `android.py:27-28,76-80`, `mobile_evidence.py:6-11`, `server.py:411,469`.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| D-1..D-4 / R-4 match | — | `scan.py:57-117,201-204,267-271,439-474,484-558`; `mobile_suite.py:48-68,119-133,221-223,264-268,321-366,443-456`; `targets_router.py:28,160-203` | revised plan drift | D-1 routes/16 KiB/`run_in_threadpool`/`latest` fallback, D-2 key/ladder/flows/caps, D-3 name/case-id/superset `machine_checks`/NO_FLOWS/idempotent regen/N-1 reconcile, D-4 pre-check order/partial persist all match revised text; R-4 bounds-then-XML-index order matches `android.py:28,76-80` | none | — |
| F-4 kept (D-4 wording) | low × possible | `mobile_suite.py:264-268`; `scan.py:201-204`; `core.py:23-24` | service-level gate skipped when both gate args omitted | suite is fail-open without `settings`/`enabled_reader` (accepted residual; route passes `settings` at `targets_router.py:166-167,197`); `MobileScanService.scan` is fail-closed (`is_targets_enabled(None,…)→False`, `test_target_mobile_scan.py:383-389`) — D-4's "omitting both is fail-open" is true only for suite | none in code; optionally reword D-4 | solution-designer (doc) |
| F-5/F-10 deferred (R-4) | medium × likely (pre-existing) | `scan.py:106-117`; `android.py:28,76-80` | uiautomator `[x1,y1][x2,y2]` yields `[0,0,0,0]`, tie-break is XML index not D-2 tuple | revised R-4 defers to F-075 adapter maintainer; restore D-2 `(role,name,resource_id,ref)` + real-bounds oracle with F-075 fix | none for F-122 | F-075 adapter maintainer |
| F-6 / F-9 accepted (R-5) | low × possible | `mobile_suite.py:119-133`; `mobile_suite.py:65-68` | superset checks / `latest()` fallback | revised D-3/D-1 accept; F-077 kinds only (`mobile_evidence.py:6-11`) | none | — |
| Seams doc drift | low × certain | `design/00-design-plan.md:22` vs `targets_router.py:28,167,189-198` | stale names mislead | Seams bullet names `MAX_SCAN_BODY_BYTES`/`MAX_SUITE_BODY_BYTES` + `_mobile_scan`/`_mobile_suite` builders; shipped router uses one `MAX_MOBILE_BODY_BYTES` + inline build; normative D-1 matches code | none in code; align Seams bullet | solution-designer (doc) |
## Verdict
Pass — revised D-1..D-4/R-4 match the delivered bytes at `49fcbf8ea`; no new blocker; N-1/N-2 previously verified; F-4/F-6/F-9 accepted residuals and F-5/F-10 deferred per R-4/R-5; ruff green on touched files; no app/test edits, no commit.
## Untested edges
Pytest not re-run by reviewer (no `test_runner` in seat): relies on dev receipt `run_call_00_BPpD9JJLWEO0TTdMpt059672` on byte-identical files; no committed oracle covers the N-1 concurrent-suite path (probe still owed, `dev/05…:13-14`); QA wave-2 must run/join on `49fcbf8ea`.
