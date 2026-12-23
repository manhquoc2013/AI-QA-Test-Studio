## Work orders delivered
- WO-m034-router-core → implemented (rework): `app/llm/router.py` (`decide_route`, `route_role`, `validate_tier_binding_map`, `ROUTER_SETTING_KEYS`, `RoutingUnavailable`; pure 0-I/O). Setting key renamed `models.tier_bindings` → `models.routing_bindings` (OD-1 ruling c).
- WO-m034-router-wiring → implemented: `resolve_binding_entry`, `LLMFactory._route`, tier_label + canonical role into `CallContext`, `tier_binding_unusable` → `ModelNotConfigured` (0 call). No schema change (ruling b): `migrations.py` untouched, SCHEMA_VERSION stays 10.
- WO-m034-recommend-engine → implemented per frozen AC/design: `score_pairs`, `build_suggestions`, `read_recommend_thresholds`, `recommend`, `RECOMMEND_SETTING_KEYS`.
- WO-m034-recommend-api → implemented: `recommendations_router.py` (mounted only when all 5 `models.recommend.*` keys registered, else 404), settings validation for `models.routing_bindings` + threshold caps, `SHIPPED_SETTING_KEYS` + shipped-key pin updated, `GET /settings/{key}` read-back.

## Files changed
`app/llm/router.py`, `app/llm/recommendation.py`, `app/api/recommendations_router.py` (new); `app/llm/binding_resolver.py`, `app/llm/factory.py`, `app/agents/runtime.py`, `app/api/models_router.py`, `app/api/settings_router.py`, `app/api/server.py`, `tests/test/test_context_compression.py` (pin only); under `services/agent-orchestrator/`.

## Tests owed
- Rework checks: `grep tier_bindings app/` → 0; `python -m ruff check app` → exit 0; `python -m pytest tests/test/test_context_compression.py -q` → 28/28 (run_call_00_hR6W7ZzNW6s5aACQ7PUS0794); `python -m pytest tests/test/test_usage_tier_ledger.py -q` → 21/21 incl. F-126 AC-24 pin (run_call_03_uY4m1VUZuZj4TkaY6V9o6533).
- For QA wave-2 (owns oracle alignment): `test_model_router.py` AC-3/AC-4/AC-5 and `test_model_recommendation.py` AC-8/AC-12 must use `models.routing_bindings` and the frozen AC-8 threshold; then run both files.
- Regression green on wave-1: `test_llm_factory` 11/11, `test_role_catalog` 5/5, `test_usage_ledger` 26/26, `test_provider_circuit` 13/13, `test_llm_tier_routing` 18/18, `test_model_bindings` 10/10, `test_settings_api` 16/16.

## Build, lint and typecheck you ran
- `python -m ruff check app` → exit 0 (All checks passed); `ruff check app tests/test/test_context_compression.py` → exit 0.
- No typecheck script in this service; Pyright diagnostics clean on edited files.

## Data and contract changes
- No DB migration. Rework delta: key `models.routing_bindings` (renamed from `models.tier_bindings`), test pin comment updated; also added M-035 `LEARNING_SETTING_KEYS` to the shipped-key pin (pre-existing drift that blocked `test_f080_ac7`).
- Contract notes from wave-1 stand: `GET /settings/{key}` read-back; `/models/recommendations` unmounted (404) without recommend keys; `build_suggestions` default catalog `{}`, `recommend()` passes `PRICING_CATALOG`.

## Method
Design plan (amended): M-015 SettingKey/validate + F-059 `validate_binding`; pure decision; Decimal 1-dp half-even saving; tier on CallContext only (no schema).

## Open risks with an owner
- QA oracle `test_model_router.py`/`test_model_recommendation.py` still pin `models.tier_bindings` / AC-8 cost fixture until WO-m034-oracle-align lands: owner qa-engineer (wave 2).
- `ruff check app tests` fails on pre-existing `tests/test/test_generator_oracle_quota.py` F841 (not mine); owner that module.
