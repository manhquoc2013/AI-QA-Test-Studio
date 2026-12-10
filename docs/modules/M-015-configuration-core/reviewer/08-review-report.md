---
feature-id: M-015 (F-054, F-055, F-056)
stage: reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-10
---

## Gates cited (revision 5a4b4fe85d10465fd77e6138de2d617a7fced192)
- Blocker probe, run by me (scratch `probe_settings3.py`, cwd `services/agent-orchestrator`, trace via `connection.set_trace_callback`): `PUT /settings/svc.absent` → 422 `{"detail":{"code":"unknown_key","key":"svc.absent","field":"key"}}`, `statements before the 422: []`; `DELETE /settings/svc.absent` (If-Match `"0"`) → 422, statements `[]`; **control** `PUT /settings/svc.grad` → 200, first statements `['BEGIN IMMEDIATE', "SELECT id, workspace_path FROM projects WHERE id = 'P1'"]`; `PUT workspace '/'` → 422 `invalid_scope_id`; rows/audits for the unknown key `0 0` → `PROBE RESULT: OK` (exit 0).
- `python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py` → `All checks passed!` (Command exited with code 0).
- pytest: **not run by me** — this seat holds no test runner, the shell refuses test commands. Only receipt is QA w2 `qa/07-qa-report-w2.md:3,96` → `35 passed in 2.05s`, exit 0, but on `50e046e72`, i.e. **before** this fix; release must take a fresh slice run on 5a4b4fe85.
- Out of M-015's gates: `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` (M-020's `sop.ts`, design §7 (a)) — stated, not fixed.

## Scope inspected
Delta `50e046e72..5a4b4fe85` in full: `app/settings/store.py:165-169,227`, `app/settings/resolve.py:180-190`, the QA-added oracles (`test_settings_api.py:434-464,624-647`, `test_settings_registry.py:199-228`), `dev/05-…`, `qa/07-qa-report-w2.md`, `security/06-security-review.md`. Product bytes are otherwise identical to the revision I reviewed; the fix touches no file outside design §5's claim set.

## Blocker closure
`AC_VIOLATION` is closed on realised code: `put`/`delete` resolve the catalog before `write_tx` (`store.py:170,230`) and keep the in-tx lookup as authority; the probe shows no statement before the 422 while the control still opens `BEGIN IMMEDIATE`, so the empty list is an observation, not an unexecuted path. My workspace-normalisation `note:` is closed too — `resolve.py:180-190` answers 422 `invalid_scope_id` instead of reaching the v6 CHECK as a 500, and no case used a scope_id that normalises to `""`.

## Recommendations (no blocker remains)
- suggestion, stands: error bodies are still `{"detail":{"code",…}}` (`settings_router.py:236-264`, `server.py:173`) against design §3:40's `{"code",…}`, and `GET /settings/audit?limit=abc` still returns `{"detail":[{"type":"int_parsing",…}]}` with no `code` (probe). Owner solution-designer (amend §3) or backend-developer (validate `limit`/`before` in-route).
- suggestion, stands: `registry.py:322` emits `enum: []` on every entry while F-054-AC-1 says `enum` appears only for `type="enum"`; the AC-1 oracle cannot tell `[]` from an absent key. Owner engineering-business-analyst.
- nit, stands: `events.py:4` docstring still says "(7 names, same spelling)"; `_decode` is still duplicated verbatim at `store.py:344` and `resolve.py:337`.
- recommendation for the test seat: AC-4's clause now holds in code but still has no oracle — `test_settings_registry.py:254-278` counts rows only. A trace-based case (empty statement list on an unknown key, `BEGIN IMMEDIATE` on the valid-write control) is the regression guard my probe hand-ran. Owner qa-engineer, due at release.

## Verdict
Pass — one blocker closed on realised code with a non-vacuous probe, no new defect in the delta, no work outside the claim set, no work order unimplemented. Deferred to release: a fresh settings-slice run on 5a4b4fe85 (QA's receipt predates the fix) and the F2 `sop.ts` mirror.

## Untested edges
`value_too_large` (verified 422 by probe, no case); the AC-4 no-statement clause (above); a GET during an open write transaction reads the writer's shared connection (design-sanctioned, pre-existing M-009 pattern).
