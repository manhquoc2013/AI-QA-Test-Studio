---
feature-id: F-122
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- Current HEAD / validation revision: `f575ed8201c7026315dce8e56b599800cca5d0ed`; working tree clean for `app/**` and `tests`; `git diff --stat 49fcbf8ea f575ed820` and `git diff --stat 52c1d6546 f575ed820` are empty for the 4 impl + 6 test files → reviewed bytes unchanged; revised `design/00-design-plan.md` and `ba/00-lean-spec.md` unchanged since `49fcbf8ea`.
- Ruff re-run by this reviewer on `f575ed820`: `python -m ruff check app/targets/scan.py app/targets/mobile_suite.py app/targets/__init__.py app/api/targets_router.py` (workdir `services/agent-orchestrator`) → exit 0, All checks passed.
- `python scripts/check_layers.py` re-run by this reviewer on `52c1d6546` → exit 0, 235 file(s) scanned, imports clean (code bytes identical at `f575ed820`).
- Declared white_box scope `docs/intel/_gates.json:147-149` (one bounded pytest command over the 6 exact files at line 148) NOT re-run by this reviewer: no `test_runner` available to this seat and bash refuses pytest. Cited QA wave-2 receipt `run_call_00_oYBLsWB8EVY2NvVoa1Cg6180` → 32 passed / 32 in 14.71s on that exact 6-file command (archived at `.archive/2026-12-23T07-05-55Z/qa/07-qa-report-w2.md:26`), and dev receipt `run_call_00_BPpD9JJLWEO0TTdMpt059672` (32/32, byte-identical files).
- QA wave-2 Pass is joined on byte-identical code; QA owns acceptance execution on `f575ed820` — release joins its verdict.
## Scope inspected
Read in full at reviewed bytes: `app/targets/scan.py:1-558`, `app/targets/mobile_suite.py:1-466`, `app/targets/__init__.py:1-44`, `app/api/targets_router.py:1-203`; revised `design/00-design-plan.md` (D-1..D-4, R-4, R-5), `ba/00-lean-spec.md` (AC-26..AC-32), `dev/05-dev-w1-f-122-mobile-e2e-scan.md`; seams `core.py:21-32`, `store.py:332-338`, `repository.py:137-139`, `android.py:27-28,76-80`, `mobile_evidence.py:6-11`, `server.py:411,469`; key cases of `test_target_mobile_{scan,suite,route,compat,w2_edges}.py`.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| D-1..D-4 / R-4 match | — | `scan.py:57-117,201-204,267-271,439-474,484-558`; `mobile_suite.py:48-68,119-133,221-223,264-268,321-366,443-456`; `targets_router.py:28,160-203` | revised plan drift | D-1 routes/16 KiB/`run_in_threadpool`/`latest` fallback, D-2 key/ladder/flows/caps, D-3 name/case-id/superset `machine_checks`/NO_FLOWS/idempotent regen/N-1 reconcile, D-4 pre-check order/partial persist all match revised text; R-4 bounds-then-XML-index order matches `android.py:28,76-80` | none | — |
| F-4 kept (D-4 wording) | low × possible | `mobile_suite.py:264-268`; `scan.py:201-204`; `core.py:23-24` | service-level gate skipped when both gate args omitted | suite is fail-open without `settings`/`enabled_reader` (accepted residual; route passes `settings` at `targets_router.py:166-167,197`); `MobileScanService.scan` is fail-closed (`is_targets_enabled(None,…)→False`, `test_target_mobile_scan.py:383-389`) — D-4's "omitting both is fail-open" is true only for suite | none in code; optionally reword D-4 | solution-designer (doc) |
| F-5/F-10 deferred (R-4) | medium × likely (pre-existing) | `scan.py:106-117`; `android.py:28,76-80` | uiautomator `[x1,y1][x2,y2]` yields `[0,0,0,0]`, tie-break is XML index not D-2 tuple | revised R-4 defers to F-075 adapter maintainer; restore D-2 `(role,name,resource_id,ref)` + real-bounds oracle with F-075 fix | none for F-122 | F-075 adapter maintainer |
| F-6 / F-9 accepted (R-5) | low × possible | `mobile_suite.py:119-133`; `mobile_suite.py:65-68` | superset checks / `latest()` fallback | revised D-3/D-1 accept; F-077 kinds only (`mobile_evidence.py:6-11`) | none | — |
| N-1 probe owed | medium × possible | `mobile_suite.py:353-369,444-457` | concurrent create/case-race reconciled by catch-and-re-read, unexercised by a committed oracle | dev scratch repro only (`dev/05-dev-w1-f-122-mobile-e2e-scan.md:13-14`); QA residual | add committed deterministic stale-read probe | QA / developer |
| Seams doc drift | low × certain | `design/00-design-plan.md:22` vs `targets_router.py:28,167,189-198` | stale names mislead | Seams bullet names `MAX_SCAN_BODY_BYTES`/`MAX_SUITE_BODY_BYTES` + `_mobile_scan`/`_mobile_suite` builders; shipped router uses one `MAX_MOBILE_BODY_BYTES` + inline build; normative D-1 matches code | none in code; align Seams bullet | solution-designer (doc) |
## Verdict
Pass — reviewed bytes at `f575ed820` match revised D-1..D-4/R-4; no blocking finding; ruff green on current HEAD (check_layers green on identical bytes); white_box pytest not re-runnable from this seat (cited QA `run_call_00_oYBLsWB8EVY2NvVoa1Cg6180` 32/32 + dev receipt on identical bytes); no app/test edits, no commit.
## Untested edges
White-box pytest command not re-run by reviewer (no `test_runner` in seat); no committed oracle for N-1 concurrent-suite path; release joins QA wave-2 on `f575ed820` (prior report archived at `.archive/2026-12-23T07-05-55Z/qa/`).
