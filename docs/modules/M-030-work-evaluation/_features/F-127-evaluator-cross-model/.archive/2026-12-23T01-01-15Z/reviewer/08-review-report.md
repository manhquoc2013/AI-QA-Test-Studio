---
feature-id: F-127
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Changes-requested
last-updated: 2026-12-22T10:25:00Z
---
## Gates cited
- Dev receipt (F-127 delivery 46bac4433 + f0a62deef): wave-1 oracle 5/7 pass; AC-15 (`:508`) and AC-20 (`:1157`, `:1234`) fail on oracle assertions that cannot hold; scratch-corrected copy reported green. Not re-executed here — this seat has no test_runner/python grant.
- QA wave-2 (`engineering-qa-engineer-wave-2`) is current-stage on validation revision d68d261e9: its acceptance receipt is pending and due at release; wave-1 QA receipt (7/7 red, ModuleNotFoundError) is stale.
- Review checks: full diff `46bac4433^..f0a62deef`, 7 paths / 1981 insertions; seam traces at `app/agents/runtime.py:942-1381`, `app/llm/factory.py:373-411`, `app/llm/binding_resolver.py:66-145`, `app/settings/resolve.py:90-338`, `app/settings/store.py:196-257`.
## Scope inspected
`services/agent-orchestrator/app/evaluation/cross_model.py`, `app/evaluation/settings.py`, `app/settings/registry.py`, `app/api/eval_router.py`, `app/api/server.py`, `app/repository/repository.py`, `tests/test/test_cross_model_evaluator.py` — full diff, no sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| F127-R1 blocking — judge fallback can self-judge | high × possible | `services/agent-orchestrator/app/evaluation/cross_model.py:262-268,294-328` | Evaluator binding's primary model ≠ generator_model but `fallback.model == generator_model`; on primary failure/breaker open the paired FallbackClient calls the judge on the generator model (AC-14/BR-11 "không fallback tự chấm cùng model"). | `_bound_model` reads only `binding.model`; `app/llm/binding_resolver.py:108-145` attaches distinct `fallback.model`; `app/llm/factory.py:409-411,380-390` pairs it into the runtime. | Reject (`same_model` 409) or skip (auto-pick) any role whose primary **or fallback** model equals generator_model; add a real-binding fallback oracle. | backend-developer |
| F127-R2 blocking — AC-15 oracle unsatisfiable | medium × likely | `services/agent-orchestrator/tests/test/test_cross_model_evaluator.py:508` | Compares full 14-column `_case_row` to 8-key `insert_case` return; always red regardless of production code. | `_case_row` (`:204-207`) vs `insert_case` return (`:150-159`); dev receipt. | Compare same-shape rows (or `_case_row` before/after); rerun and record receipt. | qa-engineer (wave 2) |
| F127-R3 blocking — AC-20 oracle unsatisfiable | medium × likely | `tests/test/test_cross_model_evaluator.py:1157,1234` | `:1157` expects app_settings count delta (1,1) on an update, but `SettingsStore.put` upserts in place → (0,1); `:1234` whole-DB scan skips only `test_cases` and re-reads `document_chunks_fts` seeded by the test with `PASSWORD_SENTINEL` (`:162-174`). | `app/settings/store.py:230-238`; `_seed_chunk`/`_all_text`; dev receipt. | Expect (0,1) for existing row; exclude self-seeded chunk content from scan; rerun. | qa-engineer (wave 2) |
| F127-R4 suggestion — ok rows return `review_flag=None` | medium × possible | `app/evaluation/cross_model.py:496` | Aligned re-evaluation of an already-flagged case returns `review_flag: null` while DB keeps `ASSUMPTION_NEEDS_REVIEW`; `no_requirement_context` returns the existing flag (`:445`); design line 32/33 says existing value, null only in disabled rows, while QA oracles `:718,:1190` assert None. | Design vs oracle conflict flagged by dev; API response is public contract. | Reconcile design line 32/33 with oracle+code (prefer existing flag on `ok` rows, update `:718,:1190`) or amend design. | solution-designer + QA |
| F127-R5 suggestion — grounding per-field fallback | low × likely | `app/evaluation/cross_model.py:184-218` | Full query then deterministic per-field queries on zero hits; project-scoped, top_k-capped, satisfies AC-16, but design line 30 specifies a single query. | Diff vs `design/00-design-plan.md` line 30. | Record the fallback in design line 30; no code change required. | solution-designer |
| F127-R6 suggestion — enable flag falls through on resolve error | low × rare | `app/evaluation/settings.py:51-61` | `except Exception: continue` lets a deeper-layer resolve error (e.g. corrupt `value_json`) fall through to a shallower `true`; design says resolve error ⇒ False. | `app/settings/resolve.py:337-338` `_decode`; loop in `read_cross_model_enabled`. | Return `False` on resolve exception instead of continuing. | backend-developer |
## Verdict
Changes-requested — production blocker F127-R1 (AC-14/BR-11 fallback may use generator model) and QA-owned oracle defects F127-R2/R3 in the delivered test file; masking, 1 `llm_usage` row, one-tx flag write, opt-in default off and F-099 offline isolation verified by inspection.
## Untested edges
No test execution in this seat (no test_runner/python grant); QA wave-2 acceptance receipt pending, due at release; the evaluator-fallback path has no existing oracle; runtime retry path (>1 `llm_usage` row on retry) not exercised.
