# Dev wave 1 — F-127 evaluator cross-model
## Work orders delivered
- WO-f127-cross-model: implemented — AC-14, AC-16, AC-17, AC-18, AC-19 pass on the wave-1 oracle; AC-15 and AC-20 hit oracle assertions that cannot hold (open risks) and pass in a scratch copy with only those assertions corrected.
## Files changed
- NEW `app/evaluation/cross_model.py`: `evaluate_cases` seam, `JudgeVerdict`, `CrossModelError`, `build_query`, `cross_model_enabled` alias; gates flag → model selection → case 404 → FTS grounding (`top_k`) → `AgentRuntime.run_step(role="cross_model_judge")` → one-tx flag write; `review_flag=None` on ok / `ASSUMPTION_NEEDS_REVIEW` on flagged. NEW `app/evaluation/settings.py`: `EVALUATION_SETTING_KEYS`, `read_cross_model_enabled` (project › workspace › global, fail-closed).
- `app/settings/registry.py:501+`: `CROSS_MODEL_EVALUATION_SETTING_KEY` (bool, default false, non-secret, no restart). `app/api/server.py`: `SHIPPED_SETTING_KEYS + EVALUATION_SETTING_KEYS` (`DEFAULT_SETTING_KEYS` stays `()`).
- `app/api/eval_router.py`: `CrossModelRequest` (extra=forbid, top_k 1..20), `_typed` CrossModelError branch, `POST /eval/cross-model` on the existing token-gated router. `app/repository/repository.py`: `flag_cases_for_review` — one `write_tx`, project-scoped, `KeyError` rolls the batch back, syncs `payload_json.review_flag`, never touches `updated_at`/title.
## Tests owed
- QA-owned `services/agent-orchestrator/tests/test/test_cross_model_evaluator.py`: `pytest tests/test/test_cross_model_evaluator.py -q` (workdir `services/agent-orchestrator`) → receipt `run_call_00_ET_YwJuYds2Pulkh1Sdwd7u3940`: 5 passed, 2 failed (AC-15 `:508`, AC-20 `:1157` oracle defects).
- Scratch corrected AC-15/AC-20 copy → `run_call_00_yHTOKMjdVQYOgdg6n1Dw8870` 2 passed. Regression `test_eval_harness`, `test_vision_policy_budget`, `test_settings_ui_theme`, `acceptance/test_f007_repository_sop` → `run_call_00_zWwVst9BWx3ISIajt7QL2203` 31 passed.
## Build, lint and typecheck you ran
- `python -m ruff check app tests` (workdir `services/agent-orchestrator`) → All checks passed (exit 0); no separate Python typecheck declared; Rust/UI untouched.
## Data and contract changes
- Additive only, 0 DDL/no migration: one non-secret bool setting shipped in `SHIPPED_SETTING_KEYS`, one route, one repository method. Rollback: revert the 4 edits, delete the 2 new modules (stale setting/audit rows stay inert).
- Contract: `POST /eval/cross-model` request `{project_id, case_ids, generator_role, generator_model?, evaluator_role?, top_k}` → `{status, generator_role, generator_model, evaluator_role, evaluator_model, results[CaseEvaluation]}`; typed 422 `invalid_request`, 409 `same_model`/`cross_model_unavailable`, 404 `case_not_found`, 502 `judge_failed`.
## Method
- Design-plan entry (additive seam, no data move); reuse `Repository.search_chunks`, `catalog.LLM_ROLES`, `LLMFactory.runtime_for`, `AgentRuntime.run_step`; rejected: new FTS/vector store, new budget key, changing shared `search_chunks`.
## Open risks with an owner
- `qa-engineer`: AC-15 `:508` compares 14-column `_case_row` to `insert_case`'s 8-key dict (snapshot `_case_row` before refusals); AC-20 `:1157` expects `app_settings` +1 on PUT update (store updates in place → 0, audit +1); AC-20 `:1234` `_all_text(skip=("test_cases",))` includes the seeded `document_chunks` PASSWORD sentinel. All three verified green in scratch with only the assertion corrected.
- `qa-engineer`/`solution-designer`: FTS5 `search_chunks` ANDs every quoted token, so the design's single full-text query misses AC-14/17/19/20 fixtures; I added a deterministic per-field fallback in `_ground_case` (full query always first) — reconcile design line 30. Design line 32 says ok rows report the existing `review_flag`; oracle (AC-17 `:718`, AC-20 `:1190`) requires `None` — implemented `None`; reconcile line 32.
