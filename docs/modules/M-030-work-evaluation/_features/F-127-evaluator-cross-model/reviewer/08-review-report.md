---
feature-id: F-127
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23T01:20:00Z
---
## Gates cited
- Validation candidate 913082837 vs round-1 candidate d68d261e9: diff touches only `services/agent-orchestrator/app/evaluation/cross_model.py` (41+/15-); all other delivery paths byte-identical.
- Reviewer scoped lint: `python -m ruff check services/agent-orchestrator/app/evaluation/cross_model.py` → exit 0, All checks passed.
- Dev receipt: `pytest tests/test/test_cross_model_evaluator.py -q` → 5 passed, 2 failed (AC-15 `:508`, AC-20 `:1157`, QA-owned oracle defects); scratch real-binding proof `run_call_00_ET_ECYL0DMG7uTbE8066E806518` → 3 passed. Not re-executed here (no python/test_runner grant).
- QA wave-2 (`engineering-qa-engineer-wave-2`) running in parallel on 913082837; its acceptance receipt is pending and due at release; delivered test file unchanged from 46bac4433.
- Seam re-read: `app/llm/binding_resolver.py:66-145` (`ResolvedBinding.fallback` carries its own `model`) and `app/llm/factory.py:373-411,380-390` (`_pair` builds the fallback client from `fallback` and `runtime_for` attaches it).
## Scope inspected
`services/agent-orchestrator/app/evaluation/cross_model.py` rework hunk + full file, with round-1 paths unchanged (`app/evaluation/settings.py`, `app/settings/registry.py`, `app/api/eval_router.py`, `app/api/server.py`, `app/repository/repository.py`, `tests/test/test_cross_model_evaluator.py`) — no sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| F127-R1 resolved — fallback can no longer self-judge | high × possible (pre-fix) | `services/agent-orchestrator/app/evaluation/cross_model.py:263-288,314-354` | Formerly a binding whose `fallback.model == generator_model` could be selected and called on primary failure/breaker open. | `_binding_models` returns primary plus every model in the `fallback` chain (visited-guard, tolerates bindings without fallback); explicit role raises `same_model` 409 when `generator_model in models`; auto-pick skips such roles and raises `cross_model_unavailable` 409 if none remain; generator uses primary only. Matches `ResolvedBinding`/`FallbackClient` seam. | none — verified fixed. | — |
| F127-R2 QA-owned, still red | medium × likely | `tests/test/test_cross_model_evaluator.py:508` | Compares 14-column `_case_row` to 8-key `insert_case` return; always red on this revision. | Unchanged test file; dev receipt 5/7. | QA wave-2 fixes the assertion; rerun and record receipt. | qa-engineer |
| F127-R3 QA-owned, still red | medium × likely | `tests/test/test_cross_model_evaluator.py:1157,1234` | `:1157` expects app_settings delta (1,1) on an update (`store.py:230-238` upserts in place → (0,1)); `:1234` whole-DB scan re-reads test-seeded `document_chunks_fts` sentinel (`:162-174`). | Unchanged test file; dev receipt. | QA wave-2 fixes both assertions; rerun and record receipt. | qa-engineer |
| F127-R7 suggestion — no committed fallback oracle | medium × possible | `tests/test/test_cross_model_evaluator.py` | F127-R1 is proven only in scratch; a future refactor could regress fallback selection silently. | No test in the delivered file references fallback; dev report Open risks. | Add real-binding oracle: explicit fallback clash → 409 `same_model`; auto-pick skips fallback-clashing role. | qa-engineer |
| F127-R4 suggestion — ok rows return `review_flag=None` | medium × possible | `app/evaluation/cross_model.py:496` | Aligned re-evaluation of an already-flagged case returns null while DB keeps `ASSUMPTION_NEEDS_REVIEW`; design line 32/33 says existing value, oracles `:718,:1190` assert None. | Design vs oracle conflict flagged by dev. | Reconcile design line 32/33 with oracle+code or amend design. | solution-designer + QA |
| F127-R5 suggestion — grounding per-field fallback | low × likely | `app/evaluation/cross_model.py:184-218` | Deterministic, project-scoped, top_k-capped (satisfies AC-16) but diverges from design line 30 single query. | Diff vs design line 30. | Record the fallback in design line 30. | solution-designer |
| F127-R6 suggestion — enable flag falls through on resolve error | low × rare | `app/evaluation/settings.py:51-61` | `except Exception: continue` can fall through to a shallower `true` on deeper-layer resolve error; design says resolve error ⇒ False. | `app/settings/resolve.py:337-338` `_decode`. | Return `False` on resolve exception. | backend-developer |
## Verdict
Pass — F127-R1 is fixed and verified against AC-14/BR-11 and the real `ResolvedBinding`/`FallbackClient` seam; no production blocker remains. Release stays gated on QA wave-2 fixing F127-R2/R3 and adding the fallback oracle (pending receipt due at release).
## Untested edges
Fallback behavior not executed by this seat (no python/test_runner grant; relies on static trace + dev scratch receipt); committed suite stays 5/7 until QA wave-2 lands; runtime retry path (>1 `llm_usage` row on retry) not exercised.
