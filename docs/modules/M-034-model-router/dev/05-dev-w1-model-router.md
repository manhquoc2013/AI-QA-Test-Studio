## Work orders delivered
- WO-m034-router-core → implemented: `app/llm/router.py` (`decide_route`, `route_role`, `validate_tier_binding_map`, `ROUTER_SETTING_KEYS`, `RoutingUnavailable`; pure 0-I/O; key `models.routing_bindings`).
- WO-m034-router-wiring → implemented (ruling c): `_router_effective_binding` computes `routing_on = bool(read_tier_map(...))`; routing OFF (key absent/`{}`) → `source=="role_binding"` returns `(binding, None, None)` so `runtime_for` writes `CallContext.tier=None` → ledger `unassigned` (F-120 `test_routing_off_is_f060_identical` passes unmodified); routing ON → `(binding, decision.tier, decision.tier_label)`; `source=="tier_map"` and deterministic refusal-when-on unchanged. `client_for` `_pair` stamp off (F-126 AC-19). No schema change.
- WO-m034-recommend-engine → implemented: `recommend(conn, settings, *, scope, scope_id, project_id=None, run_id=None, role=None, quality_map=None, catalog=PRICING_CATALOG)` derives project scope, threads `project_id`/`run_id`/`quality_map`/`catalog`; `_pick_error_rate` no quality gate (AC-8(a)); `_quality_gate` rejects both-non-null below-tolerance (AC-8(b)), `False` only for missing quality (BR-8).
- WO-m034-recommend-api → implemented: `GET /models/recommendations?project_id=&run_id=&role=` typed 422 (`invalid_type`/`unknown_role`/`ScopeError`); `GET /settings/{key}` unknown key 404; conditional mount + shipped keys unchanged.

## Rework note (this round)
- Solution-designer Ruling (c) applied in `app/llm/factory.py` `_router_effective_binding` only: routing is opt-in via a non-empty `models.routing_bindings` map. Resolves the F-120/F-112 conflict (F-120 frozen oracle expects `unassigned` when routing is off; AC-4 expects `tier_label` when routing is on). Deterministic roles and `client_for` untouched. No other production file edited.

## Files changed
`app/llm/factory.py` (ruling-c edit); prior wave: `app/llm/router.py`, `app/llm/recommendation.py`, `app/api/recommendations_router.py`, `app/llm/binding_resolver.py`, `app/agents/runtime.py`, `app/api/models_router.py`, `app/api/settings_router.py`, `app/api/server.py`, `tests/test/test_context_compression.py` pin; under `services/agent-orchestrator/`.

## Tests owed
- Executed: `pytest tests/test/test_llm_tier_routing.py tests/test/test_model_router.py tests/test/test_model_recommendation.py tests/test/test_usage_tier_ledger.py -q` → **66/66 passed** (18 + 27 + 21), receipt run_call_00_Sr5d99C6s382s02bq6oj7870.
- Executed: `python -m ruff check app` → exit 0 (All checks passed).
- Earlier receipts: `test_context_compression.py` 28/28 (pin includes M-034/M-035/M-010/F-105 keys).

## Build, lint and typecheck you ran
- `python -m ruff check app` → exit 0; no typecheck script in this service; Pyright clean on edited files.

## Data and contract changes
- No DB migration. Ruling (c) contract: `models.routing_bindings` non-empty = routing on; empty/absent = F-060 byte-identical baseline (ledger tier `unassigned`). Prior: `recommend` seam, typed query 422s, role-binding tier label when on, `GET /settings/{key}` 404, AC-8(a)/(b) rules.

## Method
Design plan (amended, ruling c line 18): opt-in switch = non-empty routing map; M-015 scope ladder; F-126 `role_model_stats` filters; Decimal 1-dp half-even saving; `catalog=None ⇒ {}` default vs `PRICING_CATALOG` in `recommend`.

## Open risks with an owner
- None open in M-034 scope. Cross-module note: F-120/F-126 frozen oracles stay untouched and green; `ruff check app tests` has an unrelated pre-existing F841 in `tests/test/test_generator_oracle_quota.py` (owner that module).
