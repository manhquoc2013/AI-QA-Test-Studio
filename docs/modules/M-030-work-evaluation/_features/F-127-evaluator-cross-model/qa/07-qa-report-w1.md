---
module: M-030
feature: F-127
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-22
source: ba/00-lean-spec.md; feature-brief.md (AC-14..AC-20, BR-11..BR-16); design/00-design-plan.md
---

# F-127 Cross-Model Evaluator — QA wave 1 (oracles + acceptance map)

Wave-1 test-first acceptance oracles for AC-14..AC-20, all offline (temp SQLite, in-process
TestClient, scripted network). No production code touched by this seat; the intake edit
targets (`test_architect.py`, `api_test.py`, `test_artifact.py`) belong to other features.

## Acceptance map — `qa/acceptance-map.json` (feature-scoped)

Tests live in `services/agent-orchestrator/tests/test/test_cross_model_evaluator.py`:

- **AC-14** `test_ac14_evaluator_uses_a_different_model_through_runtime_and_reports_both_models` — fake factory + real `AgentRuntime`: default `generator_role` pick, explicit `generator_model` flip, `generator_role=optimizer` flip; reports generator/evaluator role+model; runtime built only for non-generator role.
- **AC-15** `test_ac15_no_different_model_returns_typed_error_and_changes_no_flag` — all-same `cross_model_unavailable`, explicit same-model `same_model`, unbound role; seam error code + route 409; 0 runtime/network calls, 0 row delta, case row unchanged.
- **AC-16** `test_ac16_grounding_is_project_scoped_caps_top_k_and_skips_llm_without_context` — recording proxy over real FTS5: project scoping (cross-project decoy excluded), default `top_k=5`, explicit `top_k=2`, deterministic case-derived query, no match → `no_requirement_context` with 0 LLM/0 writes/flag unchanged.
- **AC-17** `test_ac17_low_verdict_flags_in_one_transaction_and_high_verdict_never_clears` — decision table (`misunderstood`/`uncertain`/`aligned 0.69` flagged; `aligned 0.7`/`1.0` ok); `review_flag` + `payload_json.review_flag` set, `updated_at`/title/objective/steps preserved; high never clears; hint fallback non-empty; mixed batch; idempotent re-flag; `flag_cases_for_review` missing/cross-project id rolls back whole tx.
- **AC-18** `test_ac18_default_disabled_reports_disabled_and_keeps_the_harness_offline` — key bool/default false/non-secret in `SHIPPED_SETTING_KEYS` + schema endpoint; default route 200 `disabled` with null fields, 0 rows, 0 network; explicit false; project-false over global-true ladder; bare app boots disabled; subprocess import of `app.evaluation` does not load `cross_model`; `POST /eval/run` 200 offline with 0 `llm_usage` rows.
- **AC-19** `test_ac19_judge_failure_and_unknown_case_leave_db_unchanged` — schema violations → `judge_failed`; partial batch writes nothing (judge-all-before-write); unknown/cross-project/mixed ids → `case_not_found`, 0 runtime calls; route 404, route 502 for bad JSON and provider HTTP 500, row unchanged.
- **AC-20** `test_ac20_token_gate_masks_secrets_writes_one_usage_row_and_persists_no_text` — 401 + `WWW-Authenticate: Bearer` before DB read (raising repo stub) and egress; one PUT = one `app_settings` + one audit row, 422 wrong type; real `LLMFactory` + `FakeNet` happy path; API-key/JWT/password sentinels absent from wire, response and DB while three masker placeholders appear on wire; one `llm_usage` row (`role=optimizer`, `model=gpt-4o`, `provider_id`, `step_key=cross-model:<project>:<case>`, tokens 120/30, OK); reason/hint/response-shape markers absent from DB.

## Pinned seams (design plan)

`evaluate_cases(project_id=, case_ids=, settings=, repository=, llm_factory=, generator_role=, generator_model=, evaluator_role=, top_k=, run_id=)` → dict; `CrossModelError.code ∈ {same_model, cross_model_unavailable, judge_failed, case_not_found}`; factory seam `resolve_binding(role).model` + `runtime_for(role, project_id=, run_id=)`; fake runtime is a real `AgentRuntime` so masking/schema/ledger run through production code; `POST /eval/cross-model` behind token gate with 404/409/502 `detail.code`; setting `evaluation.cross_model.enabled`; `Repository.flag_cases_for_review(project_id, case_ids) -> int`.

## Receipts

- **Tests** — `test_runner` `pytest tests/test/test_cross_model_evaluator.py -q`, cwd `services/agent-orchestrator`, run `run_call_00_QOh8pLLuAmFNcoB9I46i8399`: exit 1, **7 failed / 7 total**, every failure `ModuleNotFoundError: No module named 'app.evaluation.cross_model'` (`work_evaluation_oracle_support.py:104`) — expected red before development.
- **Ruff** — `python -m ruff check app tests`, cwd `services/agent-orchestrator`, exit 0, `All checks passed!`.

Reuse: `work_evaluation_oracle_support.py` and `usage_oracle_support.py` unmodified. Frozen boundaries untouched (`app/agents/*`, `app/llm/*`, `app/evaluation/{__init__,harness,fixtures,metrics}.py`, `migrations.py`, `repository.py`, existing M-030/F-106 tests). Product-coverage gap: none. Module-level `qa/acceptance-map.json` left to module QA (feature map is authoritative for F-127).

## Verdict — Pass (7 oracles + map; 7/7 red for expected pre-dev reason; ruff green)
