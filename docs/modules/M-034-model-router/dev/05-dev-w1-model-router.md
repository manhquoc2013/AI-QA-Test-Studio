## Work orders delivered
- WO-m034-router-core → implemented: `app/llm/router.py` (`decide_route`, `route_role`, `validate_tier_binding_map`, `ROUTER_SETTING_KEYS`, `RoutingUnavailable`; pure 0-I/O; key `models.routing_bindings`).
- WO-m034-router-wiring → implemented (B2): `_router_effective_binding` returns `(binding, decision.tier, decision.tier_label)` for `source=="role_binding"`; deterministic baseline (`source=="none"`, empty map) stays `(binding, None, None)`; `client_for` keeps `_pair` tier stamp off (F-126 AC-19). No schema change.
- WO-m034-recommend-engine → implemented (B1/R1/R3 + AC-8 quality gate): `recommend(conn, settings, *, scope, scope_id, project_id=None, run_id=None, role=None, quality_map=None, catalog=PRICING_CATALOG)` derives scope `("project", project_id)`, threads `project_id`/`run_id` into `role_model_stats`, `quality_map` into `score_pairs`, `catalog` into `build_suggestions`; invalid `role` raises `ValueError`; `_pick_error_rate` drops the quality gate (AC-8(a)); `_quality_gate` now returns `None` (reject) when both qualities are non-null and `candidate + tolerance < current` (AC-8(b)), keeping `False` only for the missing-quality branch (BR-8).
- WO-m034-recommend-api → implemented (B1/R2): `GET /models/recommendations?project_id=&run_id=&role=`; empty query → 422 `invalid_type`, unknown role → 422 `unknown_role`, `ScopeError` → 422 typed; `GET /settings/{key}` unknown key 404 `not_found`. Conditional mount + shipped keys unchanged.

## Files changed
`app/llm/recommendation.py` (AC-8 gate rework), plus `app/llm/factory.py`, `app/api/recommendations_router.py`, `app/api/settings_router.py`, `app/llm/router.py`, `app/llm/binding_resolver.py`, `app/agents/runtime.py`, `app/api/models_router.py`, `app/api/server.py`, `tests/test/test_context_compression.py` pin; under `services/agent-orchestrator/`.

## Tests owed
- Executed: `pytest tests/test/test_model_recommendation.py tests/test/test_model_router.py -q` → **27/27 passed** (run_call_00_ET_Xw9rllqmjjowzYBZqSFu5827).
- Executed: `python -m ruff check app` → exit 0 (All checks passed).
- Executed: `pytest tests/test/test_usage_tier_ledger.py -q` → 21/21 incl. F-126 AC-19/AC-24 (run_call_00_9DMoFbrBL1brduu3fyMl3283); earlier `test_context_compression.py` 28/28 (run_call_00_YmMkZsVkV1G6IUi4wOUd2898) and `test_llm_factory`/`test_role_catalog`/`test_settings_api` 32/32.

## Build, lint and typecheck you ran
- `python -m ruff check app` → exit 0; no typecheck script in this service; Pyright clean on edited files.

## Data and contract changes
- No DB migration. `recommend` seam (`project_id`, `run_id`, `quality_map`, `catalog`), route query params with typed 422, role-binding tier label per design line 29/AC-4, `GET /settings/{key}` 404, AC-8(a) error_rate rule and AC-8(b) quality rejection (`_quality_gate` both-non-null below tolerance → reject).

## Method
Design plan (amended) lines 29-31: M-015 scope ladder (`check_scope` → 422 unknown project), F-126 `role_model_stats` filters, Decimal 1-dp half-even saving, `catalog=None ⇒ {}` default vs `PRICING_CATALOG` in `recommend`.

## Open risks with an owner
- `tests/test/test_llm_tier_routing.py::test_routing_off_is_f060_identical` (M-016/F-120 oracle) fails 1/18: expects `unassigned` by hiding `app.models.tier_router`, but design line 29/AC-4/B2 require `tier_label="2"` now `app.llm.router` exists — QA wave-2 already flagged as cross-module pre-existing; owner qa-engineer (M-016/F-120) or solution-designer.
