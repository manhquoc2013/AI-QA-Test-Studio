---
module: M-034
module-name: "Model Router"
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-112, F-113]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
source: design/00-design-plan.md (amended, rulings a/b/c + OD-1); qa/acceptance-map.json; qa/07-qa-report-w1.md; dev/05-dev-w1-model-router.md
revision: f549365b8f64ce779a9e57f08ee19349d8cc14b0
---

# M-034 — QA wave-2: oracle alignment and verification battery

## 1. WO-m034-oracle-align — applied and verified at handed-over revision
Both QA-owned oracle files are committed at `f549365b8f64ce779a9e57f08ee19349d8cc14b0` (working tree clean for both paths and for `qa/`):
- `services/agent-orchestrator/tests/test/test_model_router.py`: `TIER_KEY = "models.routing_bindings"` (line 23; zero `models.tier_bindings` left); AC-4 (`test_ac4_runtime_writes_tier_label_and_canonical_alias_role`, line 217) reads no `row["tier"]` on plain v10 — asserts `CallContext.tier` `"2"`/`"3"`/`None` (lines 246, 257, 266), `role_model_stats(...)[0]["tiers"] == {"unassigned": 1}` on plain v10 (line 250), then a test-local 16-column `ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'` simulation (line 28) asserting persisted `"2"`/`"3"`/`"unassigned"` (lines 277-305).
- `services/agent-orchestrator/tests/test/test_model_recommendation.py`: AC-8 cost fixture per ruling (a) — current `6.0e-6` USD/token, candidate `0.36e-6` (94%), `too_low` quality `0.84`, `weak` `5.4e-6` (10%) (lines 257-299).
- No production source touched; `qa/acceptance-map.json` untouched (AC text and test names unchanged); `qa/07-qa-report-w1.md` untouched; nothing committed by this seat.

## 2. Receipts (cwd `services/agent-orchestrator`, via `test_runner` `op=run`)
| Receipt | Command | Result |
|---|---|---|
| `run_call_00_27fsefjFc8QmjPK02AoX9718` | `pytest tests/test/test_model_router.py tests/test/test_model_recommendation.py tests/test/test_usage_tier_ledger.py tests/test/test_llm_tier_routing.py tests/test/test_context_compression.py -q` | **94 passed, 94 total** (exit 0), 55.77 s |
| `run_call_00_AkhWwYdtUHK9oJwl8L4O8733` | `pytest tests/test/test_f125_role_catalog_tier.py tests/test/test_model_bindings.py tests/test/test_settings_api.py -q` | **35 passed, 35 total** (exit 0), 12.19 s |

- Suite breakdown (five-file battery): `test_model_router.py` 18 + `test_model_recommendation.py` 9 (27 oracle cases, AC-1..AC-12), `test_usage_tier_ledger.py` 21, `test_llm_tier_routing.py` 18 (F-120 frozen pin, unmodified), `test_context_compression.py` 28 (shipped-key pin incl. M-034 keys).
- Lint: `python -m ruff check tests/test/test_model_router.py tests/test/test_model_recommendation.py` (cwd `services/agent-orchestrator`) -> exit 0, all checks passed.
- Handed-over revision `f549365b8f64ce779a9e57f08ee19349d8cc14b0`; `git status --porcelain` empty on the M-034 ticket paths and `git diff f549365...` empty on both oracle files.
- Argument adjustment: the original order named `tests/test/test_model_bindings_router.py`, which does not exist; substituted `tests/test/test_model_bindings.py` (as in prior attempt).

## 3. Prior blockers — closed
1. `AC8_COST_QUALITY_GATE` (fixed at `89a2911de`): `app/llm/recommendation.py` `_quality_gate` now rejects both-non-null below tolerance; `test_ac8_cost_reason_quality_tolerance_and_min_saving` green.
2. `F120_ROUTING_OFF_ORACLE_CONFLICT` (closed by ruling (c), fix `3cddd37fe`): opt-in switch `models.routing_bindings` non-empty; key absent ⇒ `unassigned`, so `tests/test/test_llm_tier_routing.py::test_routing_off_is_f060_identical` passes unmodified (18/18).
3. `F105_SHIPPED_KEY_PIN_DRIFT`: `tests/test/test_context_compression.py` 28/28 green (pin includes F-105 and M-034 keys).

## 4. Per-AC status
- AC-1..AC-12 all green on the current revision via the 27 oracle cases in `test_model_router.py` (AC-1..AC-6) and `test_model_recommendation.py` (AC-7..AC-12), with the cross-module pins (`test_llm_tier_routing.py`, `test_usage_tier_ledger.py`, `test_context_compression.py`, `test_f125_role_catalog_tier.py`, `test_model_bindings.py`, `test_settings_api.py`) also green.
- `qa/acceptance-map.json`: not updated — no AC text or test-name change (status refresh left to the next map edit if the lane requires it).
- `assumption:` the five-suite battery in the dispatch note is authoritative; the three remaining regression files were run as a second receipt and are green. Overturnable by orchestrator.

## 5. Verdict Envelope
<verdict_envelope>
<verdict>Pass</verdict>
<confidence>high</confidence>
<structured_summary>
<key_findings>
<item>WO-m034-oracle-align verified at HEAD `f549365b8f64ce779a9e57f08ee19349d8cc14b0`: `TIER_KEY = "models.routing_bindings"` (zero `models.tier_bindings`), AC-4 via `CallContext.tier` + plain-v10 `unassigned` + test-local 16-col `ALTER TABLE` simulation (no `row["tier"]` on v10), AC-8 fixture `6.0e-6`/`0.36e-6`/`5.4e-6` + `too_low` 0.84 / `weak` 5.4e-6.</item>
<item>Receipt `run_call_00_27fsefjFc8QmjPK02AoX9718` (cwd `services/agent-orchestrator`, `pytest` 5 files): 94 passed, 94 total, exit 0, 55.77 s — router 18, recommendation 9, usage_tier_ledger 21, llm_tier_routing 18, context_compression 28.</item>
<item>Receipt `run_call_00_AkhWwYdtUHK9oJwl8L4O8733` (cwd `services/agent-orchestrator`, `pytest` f125_role_catalog_tier + model_bindings + settings_api): 35 passed, 35 total, exit 0, 12.19 s. Ruff on both oracle files exit 0.</item>
<item>Prior blockers AC8_COST_QUALITY_GATE, F120_ROUTING_OFF_ORACLE_CONFLICT and F105_SHIPPED_KEY_PIN_DRIFT are all closed on this revision; AC-1..AC-12 green; production source untouched; acceptance-map unchanged; nothing committed by this seat.</item>
<item>assumption: `tests/test/test_model_bindings_router.py` (named in the original order) does not exist; substituted `tests/test/test_model_bindings.py`.</item>
</key_findings>
<artifacts_produced>
<item>docs/modules/M-034-model-router/qa/07-qa-report-w2.md</item>
</artifacts_produced>
</structured_summary>
<blockers>
</blockers>
</verdict_envelope>
