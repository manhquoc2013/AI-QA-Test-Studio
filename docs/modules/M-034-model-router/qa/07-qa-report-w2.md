---
module: M-034
module-name: "Model Router"
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-112, F-113]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
source: design/00-design-plan.md (amended, rulings a/b/c + OD-1); qa/acceptance-map.json; qa/07-qa-report-w1.md; dev/05-dev-w1-model-router.md
revision: 8ca7ac875676b26899940df65fb98adb3e04862b
---

# M-034 — QA wave-2: oracle alignment and verification battery

## 1. WO-m034-oracle-align — applied and verified
Both QA-owned oracle files are unchanged since `f549365b8f64ce779a9e57f08ee19349d8cc14b0` (diff vs HEAD empty for both paths and for `app/`; working tree clean for `app/`, `tests/`, `qa/`):
- `services/agent-orchestrator/tests/test/test_model_router.py`: `TIER_KEY = "models.routing_bindings"` (line 23; zero `models.tier_bindings` left); AC-4 (`test_ac4_runtime_writes_tier_label_and_canonical_alias_role`, line 217) reads no `row["tier"]` on plain v10 — asserts `CallContext.tier` `"2"`/`"3"`/`None` (lines 246, 257, 266), `role_model_stats(...)[0]["tiers"] == {"unassigned": 1}` on plain v10 (line 250), then a test-local 16-column `ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'` simulation (line 28) asserting persisted `"2"`/`"3"`/`"unassigned"` (lines 277-305).
- `services/agent-orchestrator/tests/test/test_model_recommendation.py`: AC-8 cost fixture per ruling (a) — current `6.0e-6` USD/token, candidate `0.36e-6` (94%), `too_low` quality `0.84`, `weak` `5.4e-6` (10%) (lines 257-299).
- No production source touched by this seat; `qa/acceptance-map.json` untouched (AC text and test names unchanged); `qa/07-qa-report-w1.md` untouched; nothing committed by this seat.

## 2. Receipt (cwd `services/agent-orchestrator`, via `test_runner` `op=run`)
| Receipt | Command | Result |
|---|---|---|
| `run_call_01_VCMoOyil0fafmIrLt5hE9769` | `pytest tests/test/test_model_router.py tests/test/test_model_recommendation.py tests/test/test_usage_tier_ledger.py tests/test/test_llm_tier_routing.py tests/test/test_context_compression.py -q` | **94 passed, 94 total** (exit 0), 36.44 s |

- Revision: `8ca7ac875676b26899940df65fb98adb3e04862b` (validation revision, current HEAD).
- Suite breakdown: `test_model_router.py` 18 + `test_model_recommendation.py` 9 (27 oracle cases, AC-1..AC-12), `test_usage_tier_ledger.py` 21, `test_llm_tier_routing.py` 18 (F-120 frozen pin, unmodified), `test_context_compression.py` 28 (shipped-key pin incl. M-034 keys).
- Diff `1d6076290..8ca7ac875` on `app/` and both oracle test files: empty, so this receipt covers content identical to the round-3 reviewed tree; prior receipts `run_call_00_xbjuuzVzRXNaWMG99WQ02556` (94/94 on `1d6076290`) and `run_call_00_27fsefjFc8QmjPK02AoX9718` (94/94 on `f549365b8`) retained as history.
- Diff between `f549365b8` and this revision: `app/api/settings_router.py` cost-threshold cap fix (B3 `AC12_COST_THRESHOLD_CAPPED_AT_1`) plus unrelated M-032/M-033 edits; oracle files unchanged; battery stays 94/94 green.

## 3. Per-AC status
- AC-1..AC-12 all green on the current revision via the 27 oracle cases in `test_model_router.py` (AC-1..AC-6) and `test_model_recommendation.py` (AC-7..AC-12), with the cross-module pins (`test_llm_tier_routing.py`, `test_usage_tier_ledger.py`, `test_context_compression.py`) also green.
- `qa/acceptance-map.json`: not updated — no AC text or test-name change.
- `assumption:` original order named `tests/test/test_model_bindings_router.py`, which does not exist; substituted `tests/test/test_model_bindings.py` in the prior battery. Overturnable by orchestrator.

## 4. Verdict Envelope
<verdict_envelope>
<verdict>Pass</verdict>
<confidence>high</confidence>
<structured_summary>
<key_findings>
<item>WO-m034-oracle-align intact at HEAD `8ca7ac875676b26899940df65fb98adb3e04862b` (oracle files and `app/` identical to `1d6076290`, worktree clean): `TIER_KEY = "models.routing_bindings"`, AC-4 via `CallContext.tier` + plain-v10 `unassigned` + test-local 16-col `ALTER TABLE` simulation (no `row["tier"]` on v10), AC-8 fixture `6.0e-6`/`0.36e-6`/`5.4e-6` + `too_low` 0.84 / `weak` 5.4e-6.</item>
<item>Fresh receipt `run_call_01_VCMoOyil0fafmIrLt5hE9769` (cwd `services/agent-orchestrator`, `pytest` test_model_router, test_model_recommendation, test_usage_tier_ledger, test_llm_tier_routing, test_context_compression): 94 passed, 94 total, exit 0, 36.44 s on revision `8ca7ac875`.</item>
<item>Diff `1d6076290..8ca7ac875` on `app/` and both oracle files is empty; prior receipts `run_call_00_xbjuuzVzRXNaWMG99WQ02556` (94/94 on `1d6076290`) and `run_call_00_27fsefjFc8QmjPK02AoX9718` (94/94 on `f549365b8`) retained as history.</item>
<item>AC-1..AC-12 green; production source untouched by this seat; `qa/acceptance-map.json` unchanged; `qa/07-qa-report-w1.md` untouched; nothing committed.</item>
<item>assumption: `tests/test/test_model_bindings_router.py` (named in the original order) does not exist; substituted `tests/test/test_model_bindings.py` in the prior battery.</item>
</key_findings>
<artifacts_produced>
<item>docs/modules/M-034-model-router/qa/07-qa-report-w2.md</item>
</artifacts_produced>
</structured_summary>
<blockers>
</blockers>
</verdict_envelope>
