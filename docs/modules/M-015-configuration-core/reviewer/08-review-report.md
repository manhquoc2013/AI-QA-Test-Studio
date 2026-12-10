---
feature-id: M-015 (F-054, F-055, F-056)
stage: reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-10
---

## Gates cited (revision 90cd51d0e517d3a13b1fb8cf5831cee68e3b80a8; product bytes = 5a4b4fe85, `git diff --stat 5a4b4fe85..90cd51d0e -- services/agent-orchestrator/app` empty)
- Probe, run by me (`probe_settings3.py`, cwd `services/agent-orchestrator`, `connection.set_trace_callback`): `PUT /settings/svc.absent` → 422 `unknown_key` with `statements before the 422: []`; `DELETE /settings/svc.absent` → 422, `[]`; control `PUT /settings/svc.grad` → 200, first statements `['BEGIN IMMEDIATE', "SELECT id, workspace_path FROM projects WHERE id = 'P1'"]`; `PUT workspace '/'` → 422 `invalid_scope_id`; `0/0` rows and audits → `PROBE RESULT: OK`.
- Lint, run by me at this HEAD: `python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py` → `All checks passed!` (exit 0).
- Suite: **not run by me** — no test runner in this seat, the shell refuses test commands. Module gate record `docs/modules/M-015-configuration-core/_evidence.json:12-25,28-41`: settings slice `pass 35 / fail 0 / skip 0 / exit_code 0`, `test_ext_migration_v4.py` `pass 5 / fail 0 / exit_code 0`, both under `input_revision: inputs-git:f8d9e90e…` (35 + 5 pass, exit 0).
- Out of M-015's gates, stated not fixed: `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` — `apps/desktop-ui/src/types/sop.ts:154-162` still lists the 7 names (read at this revision; M-020, design §7 (a)).

## Read at this revision (not accepted on trust)
- F-054-AC-1's oracle now pins the literal `("string","int","number","bool","enum","object","list","secret")` at `test_settings_registry.py:184-194` before the membership loop, so a narrowed or reordered `SETTING_TYPES` can no longer stay green; F-054-AC-7's oracle traces `migrate()` at `:474-494` and asserts exactly one `BEGIN IMMEDIATE` with `begins[0] < creates[0]` for the `CREATE TABLE … app_settings`, with the five earlier steps' DDL byte-preserved at `:497-501`. Both strengthenings are real, and both would fail on the pre-fix code.
- Reworded F-054-AC-2 (`_features/F-054-typed-settings-registry/feature-brief.md:36`) matches the code path: `RegistryCatalog(...)` at `app/api/server.py:200` runs before any DB is opened, and `server.run()` calls `create_app()` unguarded at `server.py:372-373` (non-zero exit); `app/main.py` is M-009's readiness CLI and the clause now excludes it explicitly.
- F-054-AC-4 stays closed: `store.py:170,230` resolve the key before `write_tx` with the in-tx lookup as authority, and `test_settings_registry.py:301,310,333-334` traces `[]` for PUT and DELETE against a `BEGIN` control; my earlier workspace-`/` note is held by `resolve.py:180-190` and `test_settings_resolve.py:393`.
## Scope inspected
Delta `5a4b4fe85..90cd51d0e` touches tests (+79/−8 in the two settings files), AC text, reports and `_gates.json` only — product diff empty. **Claim set: inside design §5** (settings package, `settings_router.py`, `server.py`, `events.py:31-40`, the v6 step, `test_ext_migration_v4.py:67,125-130`, `test_ws_bridge.py:83`; nothing else moved). **No work order unimplemented**: v6 with 3 CHECKs and 3 triggers, ladder/explain/isolation, 7 routes behind a mount-only gate, ETag/If-Match matrix, append-only audit, post-commit event.
## Findings — all recommendations, nothing blocking
- suggestion: error bodies are `{"detail":{"code",…}}` against design §3:40's `{"code",…}`, and `GET /settings/audit?limit=abc` returns `{"detail":[{"type":"int_parsing",…}]}` with no `code` (probe). Owner solution-designer or backend-developer.
- suggestion: `registry.py:322` emits `enum: []` on every entry while F-054-AC-1 (`feature-brief.md:35`) says `enum` appears only for `type="enum"`; the AC-1 case still cannot distinguish `[]` from an absent key. Owner engineering-business-analyst.
- nit: `app/api/events.py:4` still says "(7 names, same spelling)"; `_decode` duplicated verbatim at `store.py:344` and `resolve.py:337`.

## Verdict
Pass — product unchanged since the receipted revision, the reworked oracles are discriminating rather than self-referential, the reworded AC matches the real entry point, the diff stays inside design §5 with no work order unimplemented, and no suggestion has grown into a defect. Deferred to release: the F2 `sop.ts` mirror (M-020) only; QA's acceptance verdict joins on this revision.

## Untested edges
`value_too_large` (probe-verified 422, no case in the slice); the event-name parity red above; a GET during an open write transaction reads the writer's shared connection (design-sanctioned, pre-existing M-009 pattern).
