---
feature-id: M-015 (F-054, F-055, F-056)
stage: reviewer
agent: code-reviewer
verdict: Changes-requested
last-updated: 2026-12-10
---

## Gates cited
- QA w1 (`qa/07-qa-report-w1.md` rev 2): `python -m pytest tests/test/test_settings_{registry,resolve,api}.py -q` → 32 passed; `python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py` → exit 0; `python scripts/check_layers.py` → exit 0 (103 files).
- Reviewer run (scratch `probe_settings.py`, cwd `services/agent-orchestrator`, this revision): unknown-key PUT under `connection.set_trace_callback` → `['BEGIN IMMEDIATE', 'ROLLBACK']`; 409 body; `GET /settings/audit?limit=abc` body; `value_too_large`; `GET /settings/schema` entry; `{"password":"hunter2"}` on an object key → 422 `secret_literal`.
- Red by design: `tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` — `apps/desktop-ui/src/types/sop.ts` still lists 7 names; design §7 F2 assigns that edit to M-020/F-070, so release must not pass with it red.

## Scope inspected
All 27 changed paths at 50e046e7: `app/settings/{__init__,registry,resolve,store}.py`, `app/api/{settings_router,server,events}.py`, `app/storage/migrations.py:357-379`, `tests/test/test_settings_{registry,resolve,api}.py`, `tests/test/test_ext_migration_v4.py:67,125-130`, `tests/test/api/test_ws_bridge.py:83`, module docs. Working tree equals the revision byte-for-byte apart from an EOL sweep, so cited lines are the revision's.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| blocking | med × certain | `app/settings/store.py:168` (first statement of `_tx`, reached via `store.py:208` → `repository.py:1179`) | F-054-AC-4 and design §6 ("unknown_key **before any transaction**") promise a refused unregistered key opens no write transaction; it opens `BEGIN IMMEDIATE`, takes the writer lock and the single-writer slot, then rolls back — the pre-transaction gate the AC pins is replaced by rollback | probe trace: `['BEGIN IMMEDIATE', 'ROLLBACK']` for `PUT /settings/svc.absent`; AC-4's oracle `tests/test/test_settings_registry.py:254-278` counts rows only, so it passes regardless | resolve the key with `catalog.get(key)` in `put_setting` (or first line of `SettingsStore.put`) before `write_tx`; keep the in-tx lookup (registry is immutable, so it cannot regress) | backend-developer |
| suggestion | low × certain | `app/api/settings_router.py:236-264`, `app/api/server.py:173`; design `00-design-plan.md:40` | design §3 freezes "body is always `{"code", …}`"; every error arrives as `{"detail": {"code", …}}`, and `?limit=abc` / `?before=abc` escape the closed set entirely (`{"detail":[{"type":"int_parsing",…}]}`, no `code`) | probe: 409 body `{"detail":{"code":"stale_revision",…}}`; `?limit=abc` → `{"detail":[{"type":"int_parsing","loc":["query","limit"]}]}` | amend §3 to the house `detail` envelope (M-009 already returns it) and validate `limit`/`before` in-route, or register a `RequestValidationError` handler, so a consumer always finds `code` | solution-designer + backend-developer |
| suggestion | low × certain | `app/settings/registry.py:322` | F-054-AC-1 says "`enum` chỉ xuất hiện khi `type="enum"`" but every schema entry emits `enum: []` (design §3 lists it for all types); the AC-1 oracle `tests/test/test_settings_registry.py:189-190` (`assert not entry.get("enum")`) cannot distinguish `[]` from an absent key | probe: `{"key":"svc.int","type":"int","enum":[],…}` | omit `enum` for non-enum entries, or amend AC-1 to "non-empty only when `type="enum"`" and tighten the oracle to `"enum" not in entry` | engineering-business-analyst (+ backend-developer) |
| nit | — | `app/api/events.py:4`; `app/settings/store.py:338` = `app/settings/resolve.py:326` | module docstring still says "(7 names, same spelling)" while the tuple carries 8; `_decode` is duplicated verbatim in two modules | file read | one-line docstring fix; import one `_decode` | backend-developer |

## Verdict
Changes-requested — one blocker (F-054-AC-4's no-transaction gate). The diff **stays inside** design §5's claim set: every changed file is declared there, the only foreign files touched are the declared F1/F2 seams (`test_ext_migration_v4.py`, `test_ws_bridge.py:83`), and `sop.ts` is left to F2. The QA-owned `test_settings_*.py` in the same candidate are QA deliverables, not developer claims. **No work order is unimplemented**: all three Done-when lists are present (v6 + 3 CHECK + 3 triggers, ladder/explain/isolation, 7 routes + mount-only gate + ETag/If-Match matrix + append-only audit + post-commit event). The write path is not bypassed (`write_tx` is the only writer), row and audit cannot diverge (one `_tx`), and no client error collapses to 500 (unmapped exceptions alone stay 500).

## Untested edges
`value_too_large` works (`store.py:206-210`, probe 422) but no case covers it; TM-5's `{"password": …}` object form has no oracle (it is `secret_literal` only on an object-typed key — probe; a string/int key answers `invalid_type` first); NFR-4's "byte search of the DB file" oracle is missing (the AC-5 test uses `:memory:` + `scan_db`, which design §6 says alone is not the oracle); `explain` at workspace scope (2 entries) has no case; a GET during an open write transaction reads the same shared connection (design-sanctioned, pre-existing M-009 pattern) — unfenced.
