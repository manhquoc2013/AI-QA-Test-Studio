---
feature-id: M-015 (F-054, F-055, F-056)
stage: reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-10
---

## Gates cited (revision 23bd0a5bbd2493ff88d29d5713e0b26284c63e45; product bytes = 5a4b4fe85)
- Probe, run by me (`probe_settings3.py`, cwd `services/agent-orchestrator`, trace via `connection.set_trace_callback`): `PUT /settings/svc.absent` → 422 `unknown_key` with `statements before the 422: []`; `DELETE /settings/svc.absent` (If-Match `"0"`) → 422, `[]`; **control** `PUT /settings/svc.grad` → 200, first statements `['BEGIN IMMEDIATE', "SELECT id, workspace_path FROM projects WHERE id = 'P1'"]`; `PUT workspace '/'` → 422 `invalid_scope_id`; unknown key leaves `0/0` rows and audits → `PROBE RESULT: OK`.
- `python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py` → `All checks passed!` (`Command exited with code 0`), run by me at this HEAD.
- Test suite: **I cannot run it** — this seat holds no test runner and the shell refuses test commands. Gate receipt instead: `ai-kit sdlc gate --module M-015 --scope white_box`, its two commands declared at `docs/intel/_gates.json:48-51` and re-run on 23bd0a5bb, receipts read at `.archive/2026-12-10T07-38-32Z/evidence-audit/09-evidence-audit-report.md:17,35,36` → settings slice `collected 35 items` / `35 passed in 2.12s` exit 0, `test_ext_migration_v4.py` `5 passed` exit 0 (35 + 5 pass, exit 0).
- Out of M-015's gates, stated not fixed: `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` — `apps/desktop-ui/src/types/sop.ts` still lists 7 names (M-020, design §7 (a)).

## Scope inspected
`git diff --stat 5a4b4fe85..23bd0a5bb -- services/agent-orchestrator/app` is empty, so I re-reviewed the product delta `50e046e72..5a4b4fe85` in full (`store.py:165-169,227`, `resolve.py:180-190`) plus the new oracles (`test_settings_registry.py:284-339`, `test_settings_resolve.py:380-401`). **Claim set: inside design §5** — every touched path is declared (settings package, `settings_router.py`, `server.py`, `events.py:31-40`, the v6 step, `test_ext_migration_v4.py`, `test_ws_bridge.py:83`). **No work order unimplemented**: v6 + 3 CHECK + 3 triggers, ladder/explain/isolation, 7 routes with a mount-only gate, ETag/If-Match matrix, append-only audit, post-commit event.

## Fix closure (re-verified, not accepted)
- F-054-AC-4 has a product gate and now a real oracle: `store.py:170,230` resolve the key before `write_tx` while the in-tx lookup stays authority, and `test_settings_registry.py:301,310,333-334` traces `[]` for PUT and DELETE with a live `BEGIN` control — an empty list can no longer pass a dead probe. My earlier `note:` (workspace path normalising to `""` → 500 off the v6 CHECK) is closed and tested at `resolve.py:180-190` / `test_settings_resolve.py:393`, a case no earlier test held.

## Findings — all recommendations, nothing blocking
- suggestion, stands: error bodies are `{"detail":{"code",…}}` against design §3:40's `{"code",…}`, and `GET /settings/audit?limit=abc` returns `{"detail":[{"type":"int_parsing",…}]}` with no `code` at all (probe). Owner solution-designer (amend §3) or backend-developer (validate `limit`/`before` in-route).
- suggestion, stands: `registry.py:322` emits `enum: []` on every entry while F-054-AC-1 says `enum` appears only for `type="enum"`; the AC-1 oracle still cannot tell `[]` from an absent key (probe). Owner engineering-business-analyst.
- nit, stands: `events.py:4` still says "(7 names, same spelling)"; `_decode` still duplicated verbatim at `store.py:344` and `resolve.py:337`. No revision-level defect behind either.

## Verdict
Pass — blocker closed on realised code, the AC-4 oracle is no longer vacuous, the probe carries a non-vacuous control, no new defect in the delta, and the diff stays inside design §5 with no work order left unimplemented. Deferred to release: only the F2 `sop.ts` mirror (M-020); QA's acceptance verdict joins on this revision.

## Untested edges
`value_too_large` (probe-verified 422, no case in the slice); the event-name parity red above; a GET during an open write transaction reads the writer's shared connection (design-sanctioned, pre-existing M-009 pattern).
