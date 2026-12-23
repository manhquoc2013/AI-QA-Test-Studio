## Work orders delivered
- WO-m034-router-core → implemented: `app/llm/router.py` (`decide_route`, `route_role`, `validate_tier_binding_map`, `ROUTER_SETTING_KEYS`, `RoutingUnavailable`, 5-key `RoutingDecision.as_dict`; pure 0-I/O).
- WO-m034-router-wiring → partial: `resolve_binding_entry`, `LLMFactory._route`, tier_label + canonical role into `CallContext`, `tier_binding_unusable` → `ModelNotConfigured` (0 call). AC-4 blocked on missing `llm_usage.tier` column.
- WO-m034-recommend-engine → implemented per frozen AC/design: `score_pairs`, `build_suggestions`, `read_recommend_thresholds`, `recommend`, `RECOMMEND_SETTING_KEYS`.
- WO-m034-recommend-api → implemented: `recommendations_router.py` (conditional mount), settings validation for `models.tier_bindings` + threshold caps, `SHIPPED_SETTING_KEYS` + shipped-key pin updated, `GET /settings/{key}` read-back.

## Files changed
`app/llm/router.py` (new), `app/llm/recommendation.py` (new), `app/api/recommendations_router.py` (new), `app/llm/binding_resolver.py`, `app/llm/factory.py`, `app/agents/runtime.py`, `app/api/models_router.py`, `app/api/settings_router.py`, `app/api/server.py`, `tests/test/test_context_compression.py` (pin only); all under `services/agent-orchestrator/`.

## Tests owed
- `pytest tests/test/test_model_router.py -q` → 17 passed, 1 failed (`test_ac4_...`: no `tier` column) — run_call_00_gSugxgE3ynFtFAXHVc0f1096.
- `pytest tests/test/test_model_recommendation.py -q` → 8 passed, 1 failed (`test_ac8_cost_...`: expects reason="cost" at 2.5 USD/MTok < 5.0) — run_call_01_M1BYeQopSMMnbmisNVXw7419.
- Green: `test_llm_factory` 11/11, `test_role_catalog` 5/5, `test_usage_ledger` 26/26, `test_provider_circuit` 13/13, `test_llm_tier_routing` (F-120) 18/18, `test_model_bindings` 10/10, `test_settings_api` 16/16. `test_context_compression` 27/28: pre-existing `learning.enabled` pin drift (M-035).
- AC map: AC-1,2,3,5,6,7,9,10,11,12 green; AC-4, AC-8 red per blockers.

## Build, lint and typecheck you ran
- `python -m ruff check app` → exit 0; `ruff check app/llm/router.py app/llm/recommendation.py` → exit 0.
- `python -m ruff check app tests` → exit 1 on pre-existing `tests/test/test_generator_oracle_quota.py:880` F841 (not mine).
- No typecheck script in service; Pyright clean on edited files.

## Data and contract changes
- No DB migration shipped. Contract additions beyond design plan: `GET /settings/{key}` read-back (AC-3 oracle needs it); `/models/recommendations` absent → 404 (oracle; design said 503). Shipped `models.tier_bindings` + 5 `models.recommend.*` keys.

## Method
Design plan: M-015 SettingKey/validate + F-059 `validate_binding`; pure decision; Decimal 1-dp half-even saving; `build_suggestions` default catalog empty (oracle), `recommend()` passes `PRICING_CATALOG`.

## Open risks with an owner
- AC-4 needs `llm_usage.tier` (F-126 v11 migration, `app/storage/migrations.py`): owner solution-designer; outside my write scope.
- AC-8 cost threshold conflict: owner business-analyst (spec) + qa-engineer (oracle `test_model_recommendation.py:253-274`).
- Deterministic role refused only when tier map non-empty (keeps M-029 baseline): owner solution-designer.
