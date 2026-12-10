# dev wave 1 — M-015 configuration core
## Work orders delivered
`WO-settings-registry` → **implemented** · `WO-settings-resolve` → **implemented** · `WO-settings-api` → **implemented** (F-054/055/056-AC-1..7 + BR-F056-7). Re-reviewed against the designer's latest candidate: it is the same 60-line revision-4 text I already aligned to (`e4964545a1d9`, lines 1-10 and 41-60 byte-identical to my prior read) — no contract change, no code change.
## Files changed
`app/settings/{__init__,registry,resolve,store}.py` (new) · `app/api/settings_router.py` (new, 7 routes) · `app/storage/migrations.py` (`SCHEMA_VERSION=6`, `_v6_app_settings`) · `app/api/{server,events}.py` (catalog-before-DDL + mount-only gate, 8th event name) · the two adaptations §5 grants: `tests/test/test_ext_migration_v4.py:67,126` and `tests/test/api/test_ws_bridge.py:83`. Nothing else.
## Tests owed — every command run, exit status verbatim
- `pytest tests/test/test_settings_registry.py tests/test/test_ext_migration_v4.py -q` → **15 passed, exit 0**: F-054-AC-1..7 — boot refusal before any connection, v6 in one transaction, v1..v5 bytes untouched, 3 CHECKs + 2 audit triggers by refusal — and F-051-AC-5/BR-F051-5 via F1 `previous = 4`.
- `pytest tests/test/test_settings_resolve.py -q` → **8 passed, exit 0**: precedence, explain-consistency, inherit-after-delete, project isolation, scope validation.
- `pytest tests/test/test_settings_api.py -q` → **14 passed, exit 0** (run_call_00_NbxofNRt…): F-056-AC-1..7, including `test_all_seven_settings_routes_are_401_before_any_statement` (:731, TM-1) and `test_deleting_a_project_clears_its_settings_rows_and_a_recreated_project_resolves_none` (:784, TM-4).
- `pytest tests/test/test_settings_api.py tests/test/api/test_ws_bridge.py -q` → **23 passed, 1 failed** (run_call_00_wnkSMRMF…): only `test_event_names_match_the_desktop_contract`, the intermediate state §7 F2 pins verbatim. The runner classifies it `[pre-existing failure]` — all 186 files it reads are identical to commit `50e046e72`, so it is not introduced by this session.
- Settings slice: **32 of 32 green**.
## Gates run
`python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/api/events.py app/storage/migrations.py` → All checks passed · `python scripts/check_layers.py` → `OK — 103 file(s) scanned, imports clean` · typecheck: NONE for this service (ruff is the gate).
## Data and contract changes
Schema **v6, additive**: `app_settings` (+`DEFAULT ''` on `scope_id`), `app_settings_audit`, `app_settings_scope`, `app_settings_audit_key_at`, 3 triggers, one `BEGIN IMMEDIATE`. Rollback (§4): one transaction `DROP TABLE app_settings; DROP TABLE app_settings_audit; DROP TRIGGER projects_clear_app_settings; PRAGMA user_version = 5` — export via `GET /settings/audit` first. §3 rev-4 alignments shipped: `SettingsStore.put` and the `SettingKey` field order `…, allowed_scopes, secret, restart, enum, …` — both inert, every call site keyword.
## Method
Design plan §3/§5 rev 4 (OD-1..OD-3, TM-1..TM-6). No `NOVEL`. The one product red this wave produced — ladder precedence iterating the display order instead of its reverse — is fixed and covered by the 8 green resolve cases; §3 now states "a later element wins".
## Open risks
- **F2 owner-hold, recorded in the canvas (§7), not a gate:** `apps/desktop-ui/src/types/sop.ts` inserts `"settings.changed",` before `] as const;` — executing owner `M-020 workbench-ux`, release gate `software-project-manager`; `apps/**` is outside this module's write boundary.
- TM-2 closed upstream: AC-F056-5 orders `{"$secret":"env://OPENAI_API_KEY"}` ⇒ 422 `invalid_secret_ref`; the product already returns exactly that via `parse_secret_ref`, `secrets.py` byte-unchanged.
- assumption: `DEFAULT_SETTING_KEYS = ()` (OD-3, `software-project-manager`); `actor="local:operator"` comes from the store default, the router never supplies it (TM-6).
