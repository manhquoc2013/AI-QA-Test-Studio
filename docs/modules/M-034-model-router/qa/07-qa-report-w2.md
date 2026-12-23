---
module: M-034
stage: engineering-qa-engineer-wave-2
verdict: Changes-requested
confidence: high
features: [F-112, F-113]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
source: design/00-design-plan.md (amended); _features/F-112-role-tier-router/feature-brief.md; _features/F-113-model-recommendation/feature-brief.md; qa/acceptance-map.json; qa/07-qa-report-w1.md; dev/05-dev-w1-model-router.md
revision: 71eff5b90f700d6340a7c03aff6d04001a7a670f
---

# M-034 — QA wave-2: oracle alignment and verification battery

## 1. Deliverables and scope
- `tests/test/test_model_router.py` — `TIER_KEY = "models.routing_bindings"` (OD-1, 0 `tier_bindings` left); docstring updated; AC-4 rewritten per ruling (b): no `row["tier"]` on v10, asserts `"tier" not in column_names(llm_usage)`, canonical `(role, model)` on the ledger row, tier via runtime `CallContext` (`_ledgered._primary._context.tier` == `"2"` / alias `"3"` / roleless `None`), plain-v10 `role_model_stats(...)[0]["tiers"] == {"unassigned": 1}`, then a test-local 16-col `ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'` simulation (F-120 pattern) asserting persisted `"2"`, `"3"`, `"unassigned"`; deterministic role still 0 requests / 0 rows.
- `tests/test/test_model_recommendation.py` — AC-8 fixture per ruling (a): current `6.0e-6` USD/token (6.0 USD/MTok > 5.0), candidate `0.36e-6` (94% saving, quality 0.86 >= 0.90 - 0.05), `too_low` 0.84, `weak` `5.4e-6` (10%); added boundary check that current `2.5e-6` never yields `reason="cost"`; stale comment removed.
- No production source touched; `qa/acceptance-map.json` untouched (no AC text change); `qa/07-qa-report-w1.md` untouched; nothing committed (orchestrator commits by pathspec). Edits sit in the working tree on `71eff5b90f700d6340a7c03aff6d04001a7a670f`.

## 2. Receipts (cwd `services/agent-orchestrator`, via `test_runner` `op=run`)
| Receipt | Command | Result |
|---|---|---|
| `run_call_00_ET_78mEcUnsLlsOCsTdHp3L8204` | `pytest tests/test/test_model_router.py tests/test/test_model_recommendation.py -q` | 27 collected, 26 passed, 1 failed (exit 1), 3.06 s |
| `run_call_00_cMj9oSxZHoaFZ0wvUFqx8544` | `pytest tests/test/test_model_router.py tests/test/test_model_recommendation.py tests/test/test_usage_tier_ledger.py tests/test/test_context_compression.py tests/test/test_llm_tier_routing.py tests/test/test_f125_role_catalog_tier.py tests/test/test_model_bindings.py tests/test/test_settings_api.py -q` | 129 collected, 126 passed, 3 failed (exit 1), 33.70 s |

- `tests/test/test_model_bindings_router.py` does not exist; substituted `tests/test/test_model_bindings.py`. All other seven named files ran as-is.
- Lint: `python -m ruff check tests/test/test_model_router.py tests/test/test_model_recommendation.py` (cwd `services/agent-orchestrator`) -> exit 0.
- Battery detail: router 18/18 (AC-1..AC-6); recommendation 8/9 (only AC-8 cost case red); usage_tier_ledger, f125_role_catalog_tier, model_bindings, settings_api green; llm_tier_routing 17/18; context_compression 27/28.

## 3. Failure classification
1. **AC-8(b) product defect (blocker, backend-developer):** `test_model_recommendation.py::test_ac8_cost_reason_quality_tolerance_and_min_saving` fails at `too_low` (got one `reason="cost"` suggestion, expected `[]`). Frozen F-113 AC-8(b) (`feature-brief.md:39`) requires `quality_candidate >= quality_current - quality_tolerance` (0.84 < 0.85 fails). `app/llm/recommendation.py:193-201` `_quality_gate` returns `False` "accepted" for the both-non-null below-tolerance branch and `_pick_cost` (`:378-381`) only skips on `None`, emitting the suggestion with `quality_comparable=False`; `False` must stay only for the missing-quality branch (BR-8). Fix: return `None` (reject) in the below-tolerance branch.
2. **F-120 oracle premise conflict (cross-module, pre-existing):** `test_llm_tier_routing.py::test_routing_off_is_f060_identical` gets tier `'2'` where its monkeypatched `app.models.tier_router = None` expects `unassigned`; design line 29 / AC-4 / ruling B2 require `tier_label` for any uses_llm route. Already flagged in `dev/05-dev-w1-model-router.md:26`; owner solution-designer / qa-engineer M-016.
3. **F-105 shipped-key pin drift (cross-module, pre-existing):** `test_context_compression.py::test_f080_ac7_shipped_composition...` lacks F-105 keys `explorer.context_aware.enabled` and `explorer.context_aware.max_interactions_per_page` shipped at `app/api/server.py:166-167`; M-034 keys already in the pin list; owner M-010/F-105.

## 4. Per-AC status and notes
- AC-1..AC-7, AC-9..AC-12 green; AC-8 red (1 of 2 cases; `test_ac8_error_rate_reason_and_priority_over_cost_and_catalog` green).
- `recommendation:` stale descriptive notes in `qa/acceptance-map.json` (AC-3/AC-6 say `models.tier_bindings`) left untouched per "AC text only"; refresh wording next map edit.
- `assumption:` missing `test_model_bindings_router.py` substituted by `test_model_bindings.py`; overturnable by orchestrator.

## 5. Verdict Envelope
<verdict_envelope>
<verdict>Changes-requested</verdict>
<confidence>high</confidence>
<structured_summary>
<key_findings>
<item>WO-m034-oracle-align applied to `test_model_router.py` (key `models.routing_bindings`, AC-4 via CallContext + plain-v10 unassigned + 16-col ALTER simulation) and `test_model_recommendation.py` (AC-8 fixture 6.0e-6 / 0.36e-6 / 5.4e-6 per ruling (a) + threshold boundary).</item>
<item>Receipts: `run_call_00_ET_78mEcUnsLlsOCsTdHp3L8204` -> 27 total, 26 passed, 1 failed; `run_call_00_cMj9oSxZHoaFZ0wvUFqx8544` -> 129 total, 126 passed, 3 failed (battery uses `test_model_bindings.py` for missing `test_model_bindings_router.py`); ruff on both oracle files exit 0.</item>
<item>Red #1 is a product defect (`app/llm/recommendation.py:198-201` accepts a quality-regressed cost candidate instead of rejecting per frozen AC-8(b)). Reds #2/#3 are cross-module pre-existing (`test_llm_tier_routing.py` F-120 premise; `test_context_compression.py` F-105 shipped-key pin).</item>
<item>No production source edited; `qa/acceptance-map.json` untouched; `qa/07-qa-report-w1.md` untouched; nothing committed. `assumption:` battery substitution `test_model_bindings_router.py` -> `test_model_bindings.py`.</item>
</key_findings>
<artifacts_produced>
<item>docs/modules/M-034-model-router/qa/07-qa-report-w2.md</item>
<item>services/agent-orchestrator/tests/test/test_model_router.py</item>
<item>services/agent-orchestrator/tests/test/test_model_recommendation.py</item>
</artifacts_produced>
</structured_summary>
<blockers>
<blocker><code>AC8_COST_QUALITY_GATE</code><description>`app/llm/recommendation.py:185-201` (`_quality_gate`, called `:378-381`) accepts a candidate whose both qualities are non-null and `quality_candidate + quality_tolerance < quality_current` (0.84 < 0.90 - 0.05) with `quality_comparable=False`, emitting a `reason="cost"` suggestion; frozen F-113 AC-8(b) requires `quality_candidate >= quality_current - tolerance` (or same tier when one quality is null). Fix: return `None` (reject) in the both-non-null below-tolerance branch; keep `False` only for the missing-quality branch.</description><request_ref>AC-8</request_ref><check>tests/test/test_model_recommendation.py::test_ac8_cost_reason_quality_tolerance_and_min_saving</check><route_to>backend-developer</route_to></blocker>
<blocker><code>F120_ROUTING_OFF_ORACLE_CONFLICT</code><description>`tests/test/test_llm_tier_routing.py::test_routing_off_is_f060_identical` asserts tier `unassigned` by hiding `app.models.tier_router`, but the factory now routes through `app.llm.router` and design line 29 / AC-4 / ruling B2 require tier_label `"2"` for any uses_llm route; align the M-016/F-120 oracle or rule — outside M-034 QA scope.</description><request_ref>AC-4</request_ref><check>tests/test/test_llm_tier_routing.py::test_routing_off_is_f060_identical</check><route_to>solution-designer</route_to></blocker>
<blocker><code>F105_SHIPPED_KEY_PIN_DRIFT</code><description>`tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression` lacks F-105 keys `explorer.context_aware.enabled` and `explorer.context_aware.max_interactions_per_page` (`app/api/server.py:166-167`); refresh the pin in the F-105 owner's lane.</description><request_ref>AC-12</request_ref><check>tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression</check><route_to>backend-developer</route_to></blocker>
</blockers>
</verdict_envelope>
