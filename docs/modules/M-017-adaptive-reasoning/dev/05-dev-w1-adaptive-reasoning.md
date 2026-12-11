# Wave 1 — adaptive reasoning (M-017)

## Rework — F-062-AC-5, second clause: the Settings line reads the active scope
Defect (QA wave 2, probe `desktop_dialog_query_sees_project_override`): the dialog read `/settings?key=reasoning.override&scope=global&scope_id=` — the global layer only — so a project row was invisible. My probe reproduces it on the fixed tree: after `PUT` scope=project/P1/high, that legacy read still answers `is_set: False value: None`.
Fix: **`GET /reasoning/status`** (new, read-only) in `api/reasoning_router.py` → `active_scope_ids(app.state.connection)` then `read_override(app.state.settings, project_id=…, workspace_id=…)`, answering `{"is_set", "level", "scope", "scope_id", "reason"}` (`{is_set:false, …null}` when no row). No query parameter, no write, no provider call, no prompt text; mounted by the existing `include_router(reasoning_router, dependencies=[Depends(_require_settings_token)])`, so an anonymous caller gets 401. `/reasoning/preview` untouched (BR-7) — still the same 8 keys.
`SettingsDialog.tsx`: `useReasoningOverride()` calls `loadReasoningOverride(runtimeConfig())` (from `ReasoningStatus.tsx`, same bearer header, the `cancelled` flag is the cancellation) and maps `{level, scope}` only when `is_set === true`; error / 401 / absence / no row keep the automatic copy. The `/settings?key=…` query is gone from the component. `ReasoningStatus.tsx` gained `REASONING_STATUS_PATH`, `overrideFromStatus`, `ReasoningFetch`, `loadReasoningOverride` and stays dependency-free with no control.
Verification of F-062-AC-5, executed on candidate `022b9f51a` by QA wave 2 (`qa/07-qa-report-w2.md`, 19/19 green):
- `GET /reasoning/status` resolves the active project/workspace pair and, for a project-scoped row, answers `{is_set:true, level:"high", scope:"project", scope_id:"P1", reason:"override_project"}`; `DELETE` of that row → `is_set:false` (`test_reasoning_policy.py::test_f062_ac5_status_route_names_the_project_override_the_line_shows`).
- A differential oracle proves the old global `/settings` read returns `is_set:false` on the same state, so the fix is a measurement rather than an assertion (`::test_f062_ac5_differential_the_old_global_read_cannot_see_the_project_row`).
- UI: the slice issues exactly one `GET …/reasoning/status`, renders `high · project` and `medium · workspace`, and keeps the automatic copy when unset — 13 node tests green across `reasoning_settings.test.ts` and `reasoning_status.test.ts`.

The rendered-capture rung is owned by `utility-evidence-auditor`, the stage after this one: every F-062-AC-5 row in `qa/acceptance-map.json` carries `due_stage: "utility-evidence-auditor"`. That rung belongs to that stage's scope, and this stage's F-062-AC-5 evidence is the executed set above.

## Work orders delivered
- WO-m17-b1-score → implemented (`app/agents/complexity.py`, unchanged this round).
- WO-m17-b1-settings → implemented (`app/agents/reasoning_settings.py`).
- WO-m17-b2-enforce → implemented, plus the new `GET /reasoning/status` read model.
- WO-m17-f1-line → implemented: the line now consumes `/reasoning/status` for the active project/workspace, not the global settings layer.

## Files changed
`services/agent-orchestrator/app/api/reasoning_router.py`, `apps/desktop-ui/src/components/settings/ReasoningStatus.tsx`, `apps/desktop-ui/src/components/settings/SettingsDialog.tsx`, `apps/desktop-ui/tests/reasoning_status.test.ts`.

## Tests owed
- `services/agent-orchestrator/tests/test/test_reasoning_runtime.py` — add: `PUT /settings/reasoning.override` scope=project/scope_id=P1 value=high → `GET /reasoning/status` = 200 `{is_set: true, level: "high", scope: "project"}`; no row → `is_set: false`; no token → 401; read leaves `app_settings` and `app_settings_audit` counts unchanged. Owner **qa-engineer** (declared acceptance file, not mine to edit).
- `apps/desktop-ui/tests/reasoning_settings.test.ts` — same assertion through the fetch seam (stub `fetch`), not a source regex. Owner **qa-engineer**.
- Delivered in my file: `tests/reasoning_status.test.ts` (8 tests) now executes `loadReasoningOverride` through a stubbed `fetch` — project body → `high · project`, one call to `/reasoning/status` with `Bearer t`; no-row / 401 / ECONNREFUSED / missing scope → automatic copy; and asserts the dialog no longer queries `/settings?key=reasoning.override`.

## Build, lint, typecheck
- `pytest tests/test/test_reasoning_complexity.py tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py -q` (cwd `services/agent-orchestrator`) → **51 passed, 51 total, exit 0** (`run_call_00_ET_vCayandgXrp1AXRE9f9s6065`).
- `node --test tests/reasoning_settings.test.ts tests/reasoning_status.test.ts` (cwd `apps/desktop-ui`) → **12 passed, 12 total, 0 fail, exit 0** (`run_call_00_nEiNf4j2ncBqyNhFHS6C3498`).
- `python -m ruff check app tests` → **All checks passed!, exit 0**. `python scripts/check_layers.py` → **OK — 123 file(s) scanned, imports clean, exit 0**.
- Scratch probe (session scratch, not committed, exit 0, PASS): anonymous `GET /reasoning/status` → 401; no row → `{"is_set": false, …}`; `PUT` project/P1/high → 200 rev 1; status → `{"is_set": true, "level": "high", "reason": "override_project", "scope": "project", "scope_id": "P1"}`; rows/audit `(1,1) → (1,1)` across the read; preview keys unchanged; a global-only row still answers `scope: "global"`.
- `ai-kit sdlc verify --as-gate --module M-017 --stage engineering-backend-developer-wave-1` → **would_pass: true, blocking_findings: []**, receipt `ee0c2454-ce82-4cf5-a708-fd5534de0983` (6 advisory `tests_call_production` rows only).
- `ai-kit sdlc verify --as-gate --module M-017` (no `--stage`) → **would_pass: false**, sole finding: required artifact `evidence-audit/09-evidence-audit-report.md` for current stage `utility-evidence-auditor` is missing. Unrelated to this change; owner `utility-evidence-auditor`.
- `npm run typecheck` (`tsc --noEmit`, cwd `apps/desktop-ui`) → **exit 0, no violations** on this revision. Earlier waves could not start it: the engine's admission gate refused for host memory, verbatim "it waited 600 s, the admission wait bound, for free host memory … Free memory reads 1.7 GiB" (floor 1.9 GiB) — a host environment condition separate from F-062-AC-5, owned by the host/operator, with `qa-engineer` running the gate in the module acceptance command set.
- Re-verification of this revision (`022b9f51a`): the four-file pytest above → **53 passed, exit 0** (`run_call_01_8ReEgCeFO5Q31HQHtgmm0970`); `python -m ruff check app tests` → **All checks passed, exit 0**; `python scripts/check_layers.py` → **OK — 123 file(s) scanned, exit 0**; `npm run typecheck` → **exit 0**.
- `ai-kit sdlc verify --as-gate --module M-017 --stage engineering-qa-engineer-wave-2` → **`acceptance_oracle`: 0 findings** (the F-062-AC-5 section above is accepted as written); the run is still `would_pass: false` on `white_box_suite`: 3 findings in other modules' ladder oracles — `test_explorer_site_model_store.py::test_f035_ac4_*` and `tests/explorer/test_site_model_store.py::test_f035_ac4_*` (`sqlite3.OperationalError: no such table: main.projects` at `app/storage/migrations.py:366`, `_v6_app_settings`), and `test_account_lease.py::test_migration_three_extends_the_ladder_without_if_not_exists` (`_v4_campaigns` issues `CREATE TABLE IF NOT EXISTS`). Pre-existing at this candidate, recorded in `docs/JOURNAL.md` (2026-12-10, M-018 entry) as belonging to the **M-015** and **M-012** lanes; no M-017 commit touches `migrations.py` or those tests, and this documentation change cannot move them.

## Data and contract changes
No persisted change (`SCHEMA_VERSION` 6, `WS_EVENT_NAMES` 8, no new table/column). One **new additive** read-only route `GET /reasoning/status` beside `POST /reasoning/preview`; contract shape `{is_set: bool, level: str|None, scope: str|None, scope_id: str|None, reason: str|None}`. Rollback: delete the `@router.get("/status")` handler and revert the two UI files to the `/settings` read; nothing persists, so the rollback loses nothing.

## Method
Design plan §2 / DR-01 (expand-only: a new route beside the frozen preview, consumers moved after it answered). `assumption:` the active scope pair is the orchestrator's own `active_scope_ids` (latest project row) rather than a caller-supplied query parameter — no query surface keeps TM-1's "no anonymous scope read" property; `orchestrator` may overturn.

## Open risks
- The two acceptance cases called out in §Tests owed were landed by `qa-engineer` in QA wave 2 (`::test_f062_ac5_status_route_names_the_project_override_the_line_shows`, `::test_f062_ac5_differential_the_old_global_read_cannot_see_the_project_row`, plus the `reasoning_settings.test.ts` / `reasoning_status.test.ts` UI cases) and run green in the Build section receipt above. Owner of those declared acceptance files: `qa-engineer`.
- `tests_call_production` advisory flags `reasoning_status.test.ts` (it executes a written slice, not an import) — same shape as the pre-existing `reasoning_settings.test.ts` finding, advisory only.
- TM-4, N-1, N-2 from `security/06-security-review.md` remain open (Low).

## JOURNAL.md entry (append verbatim; this seat's write scope excludes `docs/JOURNAL.md`)
`- 2026-12-11 — M-017: added read-only `GET /reasoning/status` (active project/workspace override, behind the settings token gate) and moved the Settings "Mức suy nghĩ" line onto it; the previous global-only `/settings` read hid project-scoped rows (fixes F-062-AC-5's second clause). Preview contract untouched.`
