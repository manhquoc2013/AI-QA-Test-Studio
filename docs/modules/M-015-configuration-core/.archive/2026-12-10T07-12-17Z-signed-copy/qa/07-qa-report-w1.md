---
module: M-015
stage: engineering-qa-engineer-wave-1
status: complete
verdict: pass
authored: 2026-12-10
revision: 2 (D1 helper fix, TM-1 and TM-4 oracles, product delivered)
inputs:
  - module-brief.md
  - ba/00-lean-spec.md
  - _features/F-054-typed-settings-registry/feature-brief.md
  - _features/F-055-scope-precedence/feature-brief.md
  - _features/F-056-settings-api-audit/feature-brief.md
  - design/00-design-plan.md (§3 contracts, §6 acceptance mapping, §7 release blockers)
  - security/03-threat-model.md (TM-1..TM-6)
test-files:
  - services/agent-orchestrator/tests/test/test_settings_registry.py
  - services/agent-orchestrator/tests/test/test_settings_resolve.py
  - services/agent-orchestrator/tests/test/test_settings_api.py
acceptance-map: qa/acceptance-map.json
---

# M-015 QA report — wave 1 (acceptance map + executable oracle)

## 1. Result in one paragraph

All 21 acceptance criteria of F-054/F-055/F-056, plus BR-F056-7 (TM-1) and the
deterministic half of NFR-1, are mapped to **32 test cases in 30 acceptance-map
entries** across the three files the BA spec names (F-054-AC-3 is parametrized three
times). Against the delivered product the suite is **green**: `32 passed in 2.22 s`,
exit 0 — the same 32 cases that passed in 2.04 s before this report was re-signed.

## 2. Oracle inventory (`qa/acceptance-map.json`)

| Feature | AC | Oracle (test) | Level |
|---|---|---|---|
| F-054 | AC-1..AC-7 | 8 entries in `test_settings_registry.py`: schema/served types, duplicate-key fail-fast, untyped/missing-scope/open-type refusal, `unknown_key` 422, type gate + canonical JSON, default without a row, schema-v6 additive step + newer-build refusal | catalog, `create_app`, HTTP, `sqlite_master`, CHECK probes |
| F-055 | AC-1..AC-7 | 8 entries in `test_settings_resolve.py`: project > workspace > global and order-independence, explain order/one-effective/absent layer, delete-falls-back + one audit row, P1/P2 isolation, scope-id validation, `allowed_scopes`, null default ⇒ `source: "none"` | HTTP read + SQL row filter |
| F-056 | AC-1..AC-7 | 14 entries in `test_settings_api.py`: ETag/`if_revision` matrix, DELETE 204/409/428/404, audit old/new per change + silent refusals + fail-closed rollback, append-only under two connections (20 changes), secret refs vs a literal, `settings.changed` once after commit, validate as dry run | HTTP + persisted row + audit table |
| BR-F056-7 | TM-1 | `test_all_seven_settings_routes_are_401_before_any_statement` | 7 routes × 3 headers = 21 refusals; `set_trace_callback` proves zero statements before the 401 |
| F-056-AC-4 | TM-4 | `test_deleting_a_project_clears_its_settings_rows_and_a_recreated_project_resolves_none` | `Repository.delete_project` + re-created project resolves `source: "none"` |
| NFR-1 | — | `test_one_read_of_fifty_keys_stays_within_four_statements` | `set_trace_callback` ≤ 4 `SELECT` |

Depth follows risk: every Must AC has two oracles where two exist (HTTP answer **and**
the persisted row / `sqlite_master` / audit count). Boundaries: `if_revision 0/1/2/3`,
`revision>=1`, stale/current, DELETE before/after, 0 and 50 keys, 20 and 21 audit rows,
absent vs null default, empty vs unknown `scope_id`, project delete/re-create.

## 3. Verify command and result (run for this revision)

```
cd services/agent-orchestrator && python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q
................................                                         [100%]
32 passed in 2.22s

Command exited with code 0.
```

(The identical command on the same revision reported `32 passed in 2.04s` before the
re-sign; only wall-clock differs. The red baseline of wave 1 is retired.)

## 4. Additional verification commands (run for this revision)

| Command | Result |
|---|---|
| `python -m ruff check app/settings app/api/settings_router.py app/api/server.py app/storage/migrations.py` | exit 0 — "All checks passed!" |
| `python scripts/check_layers.py` | exit 0 — "check_layers: OK — 103 file(s) scanned, imports clean" |

Lint of the three new test files is also clean (exit 0, "All checks passed!").

## 5. Red expected OUTSIDE these three files

`tests/test/api/test_ws_bridge.py::test_event_names_match_the_desktop_contract` compares
`WS_EVENT_NAMES` (now 8 names) against `apps/desktop-ui/src/types/sop.ts`, which is
**M-020's file and outside M-015's write boundary**. Design §7 decision (a) makes the
mirror a release blocker, not a stage gate. This stage did not re-run it — the verify
command above excludes it by design — so a later full-suite run that shows it red is
expected, not a regression, and it must be cleared before release.

## 6. Open spec defect (no product change)

F-056-AC-5 states `{"$secret": "env://OPENAI_API_KEY"}` ⇒ 200. BR-F056-4 mandates reusing
`parse_secret_ref`, whose `ENV_KEY_DENY` (`app/security/secrets.py:27`) refuses `OPENAI`,
and design §2 explicitly rejected widening that list. The oracle stores
`env://QA_STUDIO_MODEL*` and asserts **422** for the AC's literal. The business-analyst is
amending the AC text; do not change the test to match the wrong example.

## 7. Rework log (why revision 2 differs)

1. **D1 — the `_write` helper was the defect, not the product.** It started at
   `revision = 0` and pumped, so a second write to a row already at revision 1 sent
   `if_revision=0` and correctly got `{"code":"stale_revision","current_revision":1}`.
   Both files now seed from `_stored_revision(...)` over `app.state.connection`. No
   existing assertion was weakened; the 409 case still asserts the product's refusal.
2. **TM-1/BR-F056-7 had no oracle.** Added, built through `create_app(db_path=..., token=...)`
   so `auth_required` is genuinely true — the injected-connection seam is token-exempt
   and could never observe the gate. Two test-side corrections: a non-ASCII token is sent
   as bytes (httpx encodes header strings as ASCII), and `/settings/schema` legitimately
   answers from the in-memory catalog, so the "reaches the database" half asserts on
   `/settings`.
3. **F-056-AC-4 had no delete-project oracle.** Added, covering the v6
   `projects_clear_app_settings` trigger and the post-delete resolution.

## 8. Residual gaps and assumptions

**Gap — TM-3 / TM-5 / TM-6 exact codes** are closed by `security/03-threat-model.md` on
source evidence; this wave asserts the AC-level behaviour around them. Owner: utility
security audit.

**Gap — NFR-2 and the latency halves of NFR-1** are not asserted (a wall-clock p99 on a
shared host is a flake generator); the statement-count oracle stands in. Measure latency
once on the release host.

**Assumption — OD-3 stays open.** `DEFAULT_SETTING_KEYS = ()`, so a production app serves
an empty `/settings/schema`; only tests and later modules inject keys.

**Out of scope (write scope).** The feature briefs still carry
`## Testing Strategy → (populated by qa stage)`; this stage's ticket names only the three
test files, the map and this report.

## 9. What green means from here

These 32 cases are M-015's regression wall: a later product edit that breaks a ladder, an
ETag, an audit row, a secret ref or the token gate turns one of them red. A test change
is a contract change and comes back through this seat; the suite run for the next
revision belongs to the test seat with the same command as §3.
