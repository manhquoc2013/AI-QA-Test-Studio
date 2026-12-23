---
feature-id: F-127
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23T01:45:00Z
---
## Gates cited
- Candidate 5bfdc8371 on validation revision 0d3ca18b1: production paths are byte-identical to round-2 candidate 913082837; delta is `tests/test/test_cross_model_evaluator.py` (+149), `qa/acceptance-map.json` (+2), `qa/07-qa-report-w2.md`, and this report.
- QA wave-2 receipts (QA owns acceptance execution): exact-file `pytest tests/test/test_cross_model_evaluator.py -q` @ `services/agent-orchestrator`, run `run_call_01_JXJnZdpHJNPuMa2NaN6k2802` → 8 passed / 8; regression run `run_call_00_ET_XdWf6CvGEYzEddlKTGco7080` → 31 passed / 31; `python -m ruff check app tests` → exit 0. Not re-executed by this seat (no python/test_runner grant).
- Reviewer scoped lint: `python -m ruff check services/agent-orchestrator/app/evaluation/cross_model.py services/agent-orchestrator/tests/test/test_cross_model_evaluator.py` → exit 0, All checks passed.
- Seam verified: `app/llm/binding_resolver.py:108-145` builds `ResolvedBinding.fallback` from the binding map's `fallback {provider_id, model}`; `app/llm/factory.py:373-411` pairs it via FallbackClient; the oracle's `Harness` boots the real app (`create_app`) with scripted `urllib` network — no FakeFactory.
## Scope inspected
Full F-127 diff + round-3 delta; re-read `app/evaluation/cross_model.py:184-218,263-354,405-535`, R1/R2/R3 hunks in `tests/test/test_cross_model_evaluator.py` (`:200-215,472-476,568-675,1270-1390`), `qa/acceptance-map.json`, `qa/07-qa-report-w2.md` — no sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| F127-R1 resolved + real-binding oracle | high × possible (pre-fix) | `app/evaluation/cross_model.py:263-288,314-354`; `tests/test/test_cross_model_evaluator.py:568-675` | Fallback equal to generator could self-judge on primary failure/breaker open. | `_binding_models` walks primary + fallback chain; explicit clash → 409 `same_model`; auto-pick skips clashing role → 409 `cross_model_unavailable`. New oracle uses real `LLMFactory`/`AgentRuntime` via `POST /eval/cross-model`: 409s with 0 network/0 rows, and distinct fallback → 200 with judge payload model `gpt-4o`; mapped under AC-14/AC-15. | none — verified fixed. | — |
| F127-R2 resolved | medium × likely (pre-fix) | `tests/test/test_cross_model_evaluator.py:476` | Former 14-col vs 8-key shape mismatch. | Snapshot now `_case_row(conn, "C-15")` after seeding; all-columns comparison. | none. | — |
| F127-R3 resolved | medium × likely (pre-fix) | `tests/test/test_cross_model_evaluator.py:1286,1372` | Former (1,1) delta on in-place upsert and whole-DB scan re-reading self-seeded chunk sentinel. | Now asserts `(0,1)`, revision +1, one global key row; `_seeded_input_tables()` skips only `test_cases`/`document_chunks*` (incl. FTS shadow tables); product rows and judge-text scan stay whole-DB. | none. | — |
| F127-R4 suggestion — ok rows return `review_flag=None` | medium × possible | `app/evaluation/cross_model.py:496` | Aligned re-evaluation returns null while DB keeps `ASSUMPTION_NEEDS_REVIEW`; design line 32/33 says existing value, oracles assert None. | Design vs oracle conflict (F127-QA-1). | Reconcile design line 32/33 with oracle+code or amend design. | solution-designer + QA |
| F127-R5 suggestion — grounding per-field fallback | low × likely | `app/evaluation/cross_model.py:184-218` | Deterministic, project-scoped, top_k-capped (AC-16 passes) but diverges from design line 30 single query. | Design conflict (F127-QA-2). | Record fallback in design line 30. | solution-designer |
| F127-R6 suggestion — enable flag falls through on resolve error | low × rare | `app/evaluation/settings.py:51-61` | `except Exception: continue` can reach a shallower `true` on deeper-layer resolve error; design says resolve error ⇒ False. | `app/settings/resolve.py:337-338` `_decode`. | Return `False` on resolve exception. | backend-developer |
## Verdict
Pass — F127-R1/R2/R3 resolved with evidence; the fallback oracle exercises the real binding/runtime/network seam; AC-14..AC-20 invariants verified by inspection and QA wave-2 receipts (8/8 acceptance, 31/31 regression). Remaining items R4/R5/R6 are non-blocking.
## Untested edges
No pytest re-execution by this seat (QA wave-2 receipts cited); runtime retry path (>1 `llm_usage` row) not exercised; R4/R5/R6 remain open suggestions.
