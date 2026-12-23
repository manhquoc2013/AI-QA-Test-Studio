## Work orders delivered
- WO-m034-router-core → implemented: `app/llm/router.py` (`decide_route`, `route_role`, `validate_tier_binding_map`, `ROUTER_SETTING_KEYS`, `RoutingUnavailable`; pure 0-I/O; key `models.routing_bindings`).
- WO-m034-router-wiring → implemented (rework B2): `_router_effective_binding` now returns `(binding, decision.tier, decision.tier_label)` for `source=="role_binding"` too; deterministic baseline (`source=="none"`, empty map) still `(binding, None, None)`; `client_for` keeps `_pair` tier stamp off (F-126 AC-19). No schema change.
- WO-m034-recommend-engine → implemented (rework B1/R1/R3): `recommend(conn, settings, *, scope, scope_id, project_id=None, run_id=None, role=None, quality_map=None, catalog=PRICING_CATALOG)` derives scope `("project", project_id)` when given and threads `project_id`/`run_id` into `role_model_stats`, `quality_map` into `score_pairs`, `catalog` into `build_suggestions`; explicit invalid `role` raises `ValueError`; `_pick_error_rate` drops the quality gate (AC-8(a): lower error_rate only; quality_comparable = both non-null).
- WO-m034-recommend-api → implemented (rework B1/R2): `GET /models/recommendations?project_id=&run_id=&role=`; empty/wrong-type query → 422 `invalid_type`, unknown role → 422 `unknown_role`, `ScopeError` (unknown project) → 422 typed; `GET /settings/{key}` unknown key now 404 `not_found` (ScopeError still 422). Conditional mount + shipped keys unchanged.

## Files changed
`app/llm/recommendation.py`, `app/llm/factory.py`, `app/api/recommendations_router.py`, `app/api/settings_router.py` (plus prior wave files: `app/llm/router.py`, `app/llm/binding_resolver.py`, `app/agents/runtime.py`, `app/api/models_router.py`, `app/api/server.py`, `tests/test/test_context_compression.py` pin) under `services/agent-orchestrator/`.

## Tests owed
- Executed: `python -m ruff check app` → exit 0 (All checks passed).
- Executed: `pytest tests/test/test_usage_tier_ledger.py -q` → 21/21 incl. F-126 AC-19/AC-24 (run_call_01_W8pWccOLC7qAH0yfHGlb4971).
- Executed: `pytest tests/test/test_context_compression.py -q` → 28/28 (run_call_00_YmMkZsVkV1G6IUi4wOUd2898); `pytest tests/test/test_llm_factory.py tests/test/test_role_catalog.py tests/test/test_settings_api.py -q` → 32/32 (run_call_01_RvY8ug111VSkWJIMaVh07153).
- For QA wave-2 (WO-m034-oracle-align, owns oracle alignment): `test_model_router.py`/`test_model_recommendation.py` still pin `models.tier_bindings` + old AC-8 fixture → 16 failed/11 passed, 1 failed/9 passed respectively (not mine to edit; QA in flight).

## Build, lint and typecheck you ran
- `python -m ruff check app` → exit 0; no typecheck script in this service; Pyright clean on edited files.

## Data and contract changes
- No DB migration. Rework: `recommend` seam additions (`project_id`, `run_id`, `quality_map`, `catalog`); route query params `project_id`/`run_id` with typed 422; role-binding route carries tier label per design line 29 / AC-4; `GET /settings/{key}` unknown key 404; error-rate rule per AC-8(a).

## Method
Design plan (amended) lines 29-31: M-015 scope ladder (`check_scope` gives 422 for unknown project), F-126 `role_model_stats` filters, Decimal 1-dp half-even saving, `catalog=None ⇒ {}` default vs `PRICING_CATALOG` in `recommend`.

## Open risks with an owner
- `tests/test/test_llm_tier_routing.py::test_routing_off_is_f060_identical` (M-016/F-120 oracle) now fails 1/18: it asserts `runtime_for("test_architect")` on shipped keys with empty routing map records `unassigned`, which contradicts design line 29 / AC-4 / reviewer B2 ("any uses_llm route carries tier_label") — its premise (no M-034 module when `app.models.tier_router` is None) no longer holds now `app.llm.router` exists; owner qa-engineer (M-016/F-120) or solution-designer ruling.
- QA oracle alignment (`test_model_router.py`/`test_model_recommendation.py`) pending in WO-m034-oracle-align; owner qa-engineer wave 2.
