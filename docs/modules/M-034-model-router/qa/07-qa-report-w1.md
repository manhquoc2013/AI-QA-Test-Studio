---
module: M-034
module-name: "Model Router"
stage: engineering-qa-engineer-wave-1
verdict: Pass
features: [F-112, F-113]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
source: ba/00-lean-spec.md; _features/F-112-role-tier-router/feature-brief.md; _features/F-113-model-recommendation/feature-brief.md; design/00-design-plan.md
revision: d0690f10120adabde4b8646f974730ea534a7055
verdict-summary: "Wave-1 test-first oracle authored for AC-1..AC-12 (27 cases, 2 files); all 27 collected and red for the expected implementation-absent reasons (re-confirmed at HEAD d0690f10)."
---

# M-034 — QA wave-1 acceptance oracle and report

## 1. Deliverables

| Artifact | Path |
|---|---|
| Acceptance map (AC-1..AC-12) | `docs/modules/M-034-model-router/qa/acceptance-map.json` |
| F-112 role/tier router oracle (AC-1..AC-6, 18 cases) | `services/agent-orchestrator/tests/test/test_model_router.py` |
| F-113 model recommendation oracle (AC-7..AC-12, 9 cases) | `services/agent-orchestrator/tests/test/test_model_recommendation.py` |
| This report | `docs/modules/M-034-model-router/qa/07-qa-report-w1.md` |

No production source was modified. No file outside `docs/modules/M-034-model-router/**` and the two new test files was touched. Nothing was committed (the orchestrator commits by pathspec).

## 2. Per-AC oracle mapping

Each criterion is pinned against the seam names of `design/00-design-plan.md`: `app.llm.router` (`decide_route`, `route_role`, `RoutingUnavailable`), the settings key `models.tier_bindings`, the `llm_usage.tier` column via `LLMFactory.runtime_for`/`AgentRuntime.run_step`, `app.llm.recommendation` (`score_pairs`, `build_suggestions`, `recommend`, `read_recommend_thresholds`, `RECOMMEND_SETTING_KEYS`), the five `models.recommend.*` keys and `GET /models/recommendations`. The oracle reuses the existing M-029 harness (`tests/test/usage_oracle_support.py`) for the temp app, auth, scripted network, ledger seeding and schema inspection.

| AC | Feature | Test(s) in `test_model_router.py` / `test_model_recommendation.py` | Oracle technique | Wave-1 status |
|---|---|---|---|---|
| AC-1 | F-112 | `test_ac1_decide_route_alias_pins_deterministic_roles_and_unknown_role` | Equivalence classes (alias, LLM role, 3 deterministic roles), boundary pins 1..4, negative role values, determinism + bounded cost | red — `app.llm.router` absent |
| AC-2 | F-112 | `test_ac2_tier_entry_wins_then_role_binding_then_none` | Decision table: entry hit / entry miss / absent-or-empty map / `uses_llm=false` | red — module absent |
| AC-3 | F-112 | `test_ac3_valid_tier_bindings_write_audits_and_takes_effect_on_next_read`, `test_ac3_invalid_tier_bindings_write_is_422_with_zero_rows_and_zero_audit[payload0..11]` | Valid write → 200 + 1 audit row + next-read effect (second oracle: HTTP state and `route_role`); 12 negative payloads → 422 typed + 0 rows + 0 audit + no literal secret echo | red — `models.tier_bindings` unknown_key (HTTP 422 before validation) |
| AC-4 | F-112 | `test_ac4_runtime_writes_tier_label_and_canonical_alias_role` | Ledger state check after real `run_step` through `LLMFactory.runtime_for` plus request payload check; alias canonical role; roleless → `unassigned`; deterministic role → 0 row / 0 request | red — key absent |
| AC-5 | F-112 | `test_ac5_disabled_tier_provider_refuses_with_tier_binding_unusable` | Lifecycle (provider disabled after write) → typed refusal `tier_binding_unusable`, no downgrade, 0 requests/rows/audit | red — key absent |
| AC-6 | F-112 | `test_ac6_absent_tier_map_keeps_baseline_binding_and_no_schema_change` | Baseline regression: role binding path, `binding_unbound` negative, `schema_objects` before/after identical | red — module absent |
| AC-7 | F-113 | `test_ac7_score_pairs_shape_sufficiency_boundary_and_nulls`, `test_ac7_scoring_from_live_ledger_is_offline_and_deterministic` | Exact scored shape, `min_calls` boundary 19/20/21, null cost/quality never coerced to 0, order determinism, live `role_model_stats` scoring with 0 network | red — `app.llm.recommendation` absent |
| AC-8 | F-113 | `test_ac8_error_rate_reason_and_priority_over_cost_and_catalog`, `test_ac8_cost_reason_quality_tolerance_and_min_saving` | Rule priority error_rate > cost > catalog; `error_rate == threshold` boundary; quality tolerance 0.05 boundary (0.86 pass / 0.84 reject); min saving 25% boundary (94% pass, 95% threshold suppress, 10% saving reject) | red — module absent |
| AC-9 | F-113 | `test_ac9_catalog_candidate_reason_tier4_vision_dedup_and_tie_break` | Catalog-only candidate (`reason=catalog`, `calls=0`, `quality_comparable=null`), tier-4 `vision=true` capability filter, equal-saving lexicographic tie-break, max 1 per role, determinism under reordered input, no suggestion when already cheapest | red — module absent |
| AC-10 | F-113 | `test_ac10_recommend_is_read_only_and_approval_is_the_existing_bindings_put` | Two-oracle read-only check (settings rows/revisions, audit count, ledger rows, network count, bindings projection) on repeated calls; approval via existing `PUT /models/bindings` with `if_revision` | red — module absent |
| AC-11 | F-113 | `test_ac11_recommendations_route_auth_empty_query_and_conditional_mount`, `test_ac11_route_is_not_mounted_without_recommend_settings_keys` | 401 unauth, 200 empty defaults, 200 shape + no raw secret, 422 typed on bad `role`, route absent (404) when `models.recommend.*` keys are not mounted | red — route 404 / keys not shipped |
| AC-12 | F-113 | `test_ac12_threshold_keys_ship_with_defaults_and_typed_validation` | Shipped-key catalog check (non-secret, defaults), 12 out-of-domain/type writes → 422 typed + 0 row + 0 audit, valid write → 1 row + 1 audit + next-read effect, invalid rewrite preserves previous value, `schema_objects` unchanged | red — module absent |

## 3. Execution receipt

- Command: `pytest tests/test/test_model_router.py tests/test/test_model_recommendation.py -q` (via `test_runner` `op=run`)
- Working directory: `services/agent-orchestrator`
- Revision: `d0690f10120adabde4b8646f974730ea534a7055` (oracle authored at `c566441c91e9430dc0545ebff3470c4814b14d4a`; files unchanged since)
- Receipt (re-confirmation at HEAD): `run_call_00_ET_6k5St1Bb33VMHoSpDRA13579` — **27 collected, 27 failed, 0 passed** (exit 1), 5.76 s.
- Prior receipt: `run_call_00_ET_aYvtYS5cYYzP2FadGgA95736` — **27 collected, 27 failed, 0 passed** (exit 1), 4.82 s at `c566441c91e9430dc0545ebff3470c4814b14d4a`.
- Classification of the reds (all expected for a wave-1 test-first oracle):
  - 10 cases fail on the seam guard: `app.llm.router` (AC-1, AC-2, AC-6) or `app.llm.recommendation` (AC-7 x2, AC-8 x2, AC-9, AC-10, AC-12) not implemented yet.
  - 15 router cases reach HTTP and fail on `models.tier_bindings` = `unknown_key` (422) before payload validation (AC-3 valid + 12 invalid, AC-4, AC-5); the invalid-payload test asserts the code is not `unknown_key`, so it only goes green once real validation refuses the payload.
  - AC-11's 2 cases fail on `/models/recommendations` = 404 (route not mounted) and on the shipped-key existence assertion (37 shipped keys, none `models.recommend.*`).
- No test failed for a wrong reason (no syntax/collection/import errors outside the seam guards; collection is clean).

## 4. Edge-case and technique notes

- **Boundaries exercised:** `min_calls` 19/20/21; `error_rate` 0.10 vs 0.11; `min_saving_pct` 25 vs 94 vs 95; `quality_tolerance` 0.05 boundary (0.86 pass / 0.84 reject); `max_tokens` 0 and 32769; `pinned_tier` 1..4; catalog prices 0.15/0.40/2.50 USD/MTok.
- **Negative paths:** unknown/non-string role; 12 invalid `models.tier_bindings` payloads (invalid tier key, unknown field, unknown provider, disabled provider, empty model, out-of-range `max_tokens`, self-fallback, literal secret, non-object, list); 12 invalid `models.recommend.*` values; disabled provider after write; unbound role; bad `role` query; missing token; route built without keys.
- **Determinism:** repeated identical calls in AC-1/AC-9/AC-10 and reordered inputs give identical results; AC-1 adds a generous wall-clock bound (<1 s for 100 decisions) against NFR-1.
- **Two independent oracles** on the critical paths: AC-3/AC-4 combine HTTP/settings state and ledger rows with the outbound request payload; AC-10 combines DB row snapshots and the bindings projection.
- **No quality/cost coercion:** null `quality` and null `cost_per_token` are asserted to stay `None` and never default to 0 or "best".

## 5. Risks, assumptions and gaps

- `risk:` Existing shipped-key pin at `services/agent-orchestrator/tests/test/test_context_compression.py:998` (`F-080-AC-7` loop over `SHIPPED_SETTING_KEYS`) will need the 6 new keys (`models.tier_bindings` + 5 `models.recommend.*`) once they ship; the design plan assigns that pin update to `WO-m034-recommend-api`. This oracle does not edit that file; the orchestrator/developer must carry it.
- `assumption:` `models.tier_bindings` entry shape is `{ "<tier 1..4>": { provider_id, model, max_tokens?, fallback? } }` and `bindings.resolve` normalizes the resolved binding to `{provider_id, model, max_tokens, fallback}`; taken from the design plan's WO-m034-role-router contract, overturnable by the solution designer.
- `assumption:` AC-3's "secret literal" negative uses an unknown field carrying `sk-...` and asserts the 422 body echoes no literal; if the designer chooses a dedicated code it still satisfies the typed-code assertion.
- `assumption:` AC-9 catalog price comparison is direction-agnostic between input/output rates because the test catalog entries keep the same 4:1 input:output ratio as the shipped catalog and the tie-break case uses identical prices; overturnable by the designer if the cost formula differs.
- `deferred:` AC-12's "existing usage/models tests stay green" and the full Python suite run are the orchestrator/verify seat's gate; this wave-1 stage only ran the two new files. The two new files are outside this stage's declared write scope list (`test_architect.py`, `api_test.py`, `test_artifact.py`) but were explicitly named in the dispatch as the oracle test paths; recorded here for the orchestrator.
- No untestable criterion was found; every AC-1..AC-12 line maps to at least one executable check.

## 6. Verdict Envelope

<verdict_envelope>
<verdict>Pass</verdict>
<confidence>high</confidence>
<structured_summary>
<key_findings>
<item>Test-first oracle authored for AC-1..AC-12: `services/agent-orchestrator/tests/test/test_model_router.py` (AC-1..AC-6, 18 cases) and `services/agent-orchestrator/tests/test/test_model_recommendation.py` (AC-7..AC-12, 9 cases), plus `docs/modules/M-034-model-router/qa/acceptance-map.json`.</item>
<item>Receipt `run_call_00_ET_6k5St1Bb33VMHoSpDRA13579` (re-confirmed at HEAD d0690f10120adabde4b8646f974730ea534a7055; prior `run_call_00_ET_aYvtYS5cYYzP2FadGgA95736` at c566441c): `pytest tests/test/test_model_router.py tests/test/test_model_recommendation.py -q` in `services/agent-orchestrator` → 27 collected, 27 failed, 0 passed (exit 1), 5.76 s; all reds are expected implementation-absent or pre-ship key/route absence, no collection or syntax failures.</item>
<item>risk: `services/agent-orchestrator/tests/test/test_context_compression.py:998` shipped-key pin must take the 6 new keys when they land (owner: WO-m034-recommend-api); oracle does not edit it.</item>
<item>deferred: full Python suite / existing usage and models regression run is the orchestrator's gate; this seat ran only the two new oracle files.</item>
</structured_summary>
<blockers></blockers>
</verdict_envelope>
