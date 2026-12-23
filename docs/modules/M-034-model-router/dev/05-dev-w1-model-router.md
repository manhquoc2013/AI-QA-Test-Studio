## Work orders delivered
- WO-m034-router-core → implemented: `app/llm/router.py` (`decide_route`, `route_role`, `validate_tier_binding_map`, `ROUTER_SETTING_KEYS`, `RoutingUnavailable`; pure 0-I/O; key `models.routing_bindings`).
- WO-m034-router-wiring → implemented (ruling c): `_router_effective_binding` computes `routing_on = bool(read_tier_map(...))`; routing OFF (key absent/`{}`) → `source=="role_binding"` returns `(binding, None, None)` → `CallContext.tier=None` → ledger `unassigned` (F-120 frozen oracle unmodified); routing ON → `(binding, decision.tier, decision.tier_label)`; `source=="tier_map"` and refusal-when-on unchanged; `client_for` `_pair` stamp off (F-126 AC-19). No schema change.
- WO-m034-recommend-engine → implemented: `recommend(conn, settings, *, scope, scope_id, project_id=None, run_id=None, role=None, quality_map=None, catalog=PRICING_CATALOG)` derives project scope, threads `project_id`/`run_id`/`quality_map`/`catalog`; `_pick_error_rate` no quality gate (AC-8(a)); `_quality_gate` rejects both-non-null below-tolerance (AC-8(b)), `False` only for missing quality (BR-8).
- WO-m034-recommend-api → implemented: `GET /models/recommendations?project_id=&run_id=&role=` typed 422; `GET /settings/{key}` unknown key 404; conditional mount + shipped keys unchanged. Reviewer blocker `AC12_COST_THRESHOLD_CAPPED_AT_1` fixed this round: `app/api/settings_router.py:212-215` drops `models.recommend.cost_usd_per_mtok_threshold` from the `<= 1` cap tuple (other three caps and `SettingKey` minimum=0 kept; oracle tests untouched).

## Files changed
`app/api/settings_router.py` (cost-cap fix, this round); prior rounds: `app/llm/factory.py`, `app/llm/router.py`, `app/llm/recommendation.py`, `app/api/recommendations_router.py`, `app/llm/binding_resolver.py`, `app/agents/runtime.py`, `app/api/models_router.py`, `app/api/server.py`, `tests/test/test_context_compression.py` pin; under `services/agent-orchestrator/`.

## Tests owed
- Executed: `pytest tests/test/test_model_recommendation.py tests/test/test_model_router.py tests/test/test_settings_api.py tests/test/test_settings_registry.py -q` → **54/54 passed** (exit 0), receipt run_call_00_rmP0DwhTR7zIoZDoqNnk8202.
- Executed (scratch, outside repo): PUT `models.recommend.cost_usd_per_mtok_threshold` 5.0 → 200 (audit delta 1), 10.0 → 200 (audit delta 1); `error_rate_threshold` 1.01 / `quality_tolerance` 1.1 / `min_saving_pct` 101 / cost -1 → 422; exit 0.
- Earlier receipts: `test_llm_tier_routing.py`+`test_model_router.py`+`test_model_recommendation.py`+`test_usage_tier_ledger.py` 66/66 (run_call_00_Sr5d99C6s382s02bq6oj7870); `test_context_compression.py` 28/28.

## Build, lint and typecheck you ran
- `python -m ruff check app` → exit 0 (All checks passed); no typecheck script in this service.

## Data and contract changes
- No DB migration. This round: cost threshold has no upper cap (minimum=0 only). Prior: `models.routing_bindings` non-empty = routing on, empty/absent = F-060 baseline; `recommend` seam, typed query 422s, `GET /settings/{key}` 404, AC-8(a)/(b) rules.

## Method
Design plan (amended, ruling c line 18): opt-in switch = non-empty routing map; design lines 12/32 caps; M-015 scope ladder; F-126 `role_model_stats` filters; Decimal 1-dp half-even saving; `catalog=None ⇒ {}` default vs `PRICING_CATALOG` in `recommend`.

## Open risks with an owner
- None open in M-034 scope. Cross-module note: F-120/F-126 frozen oracles untouched and green; pre-existing F841 in `tests/test/test_generator_oracle_quota.py` (owner that module).
