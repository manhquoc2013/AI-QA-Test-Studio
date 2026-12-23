---
feature-id: F-127
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23T02:15:00Z
---
## Gates cited
- Validation revision de724efc3: F-127 production + test paths are byte-identical to QA-tested 0d3ca18b1 (`git diff --stat 0d3ca18b1 de724efc3 -- <F-127 7 files>` empty; de724efc3 only touched docs/state and archived `qa/07-qa-report-w2.md` to `.archive/2026-12-23T01-30-55Z/`).
- QA wave-2 receipts (QA owns acceptance execution, on 0d3ca18b1): exact-file `pytest tests/test/test_cross_model_evaluator.py -q` @ `services/agent-orchestrator`, run `run_call_01_JXJnZdpHJNPuMa2NaN6k2802` → 8 passed / 8; regression run `run_call_00_ET_XdWf6CvGEYzEddlKTGco7080` → 31 passed / 31; `python -m ruff check app tests` → exit 0.
- Reviewer scoped lint at de724efc3: `python -m ruff check app/evaluation/cross_model.py app/evaluation/settings.py app/api/eval_router.py app/settings/registry.py app/api/server.py app/repository/repository.py tests/test/test_cross_model_evaluator.py` → exit 0, All checks passed (run by this seat).
- Seams confirmed at source: `binding_resolver.py:108-145` (`ResolvedBinding.fallback`), `factory.py:373-411` (FallbackClient pairing), `settings/resolve.py:304` (`source={"scope":...}`), `server.py:246-266,509` (token gate 401 + router dependency), `settings/registry.py:505+` (key, default=False, secret=False).
## Scope inspected
Full F-127 diff (f0a62deef, 46bac4433, cfac882e8, 5bfdc8371) on the 7 files; read `cross_model.py` all 561 lines, `evaluation/settings.py`, eval_router delta, registry/server/repository flag-write hunks, full `test_cross_model_evaluator.py` (8 oracles + Harness), `qa/acceptance-map.json` (9 mappings), dev report — no sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| F127-R1 resolved + real-binding fallback oracle | high × possible (pre-fix) | `app/evaluation/cross_model.py:263-288,314-354`; `tests/test/test_cross_model_evaluator.py:568-675` | Fallback model equal to generator could self-judge on primary failure/breaker open. | `_binding_models` walks primary + `fallback` chain; explicit clash → 409 `same_model`; auto-pick skips clashing role → 409 `cross_model_unavailable`. Oracle boots real `create_app` + real `models.bindings` (fallback seeded via `usage_oracle_support.py:542-570`) and scripted `urllib`: 409/0 network/0 rows, distinct fallback → 200 on `gpt-4o`. | none — verified fixed. | — |
| F127-R2 resolved | medium × likely (pre-fix) | `tests/test/test_cross_model_evaluator.py:476` | Former 14-col `_case_row` vs 8-key `insert_case` equality. | Now snapshots `_case_row(conn, "C-15")` after seeding; same-shape all-column compare. | none. | — |
| F127-R3 resolved | medium × likely (pre-fix) | `tests/test/test_cross_model_evaluator.py:1286,1372` | Former `(1,1)` delta for in-place upsert and whole-DB scan re-reading self-seeded FTS sentinel. | Asserts `(0,1)`, revision +1, one global key row; `_seeded_input_tables()` skips only `test_cases`/`document_chunks*` (FTS shadow tables); judge-text scan stays whole-DB. | none. | — |
| F127-R4 suggestion — ok rows return `review_flag=None` | medium × possible | `app/evaluation/cross_model.py:496` | Aligned re-eval returns null while DB keeps existing flag; design lines 32/33 says existing value; oracles `:843`,`:1327` assert None. AC-17 frozen criterion (flag unchanged in DB) passes. | Design vs oracle divergence F127-QA-1. | Reconcile design line 32/33 with response+oracles. | solution-designer + QA |
| F127-R5 suggestion — grounding per-field fallback | low × likely | `app/evaluation/cross_model.py:184-218` | Deterministic, project-scoped, top_k-capped (AC-16 passes) but diverges from design line 30 single query. | Design divergence F127-QA-2. | Record fallback in design line 30. | solution-designer |
| F127-R6 suggestion — enable flag falls through on resolve error | low × rare | `app/evaluation/settings.py:51-61` | `except Exception: continue` can reach a shallower `true` on deeper-layer fault; design says resolve error ⇒ False. | `settings/resolve.py:337-338` `_decode`. | Return `False` on resolve exception. | backend-developer |
| F127-R7 suggestion — corrupt `payload_json` overwritten on flag | low × rare | `app/repository/repository.py:1218-1227` | Flagging a case whose `payload_json` is malformed replaces it with `{"review_flag": ...}`, discarding raw text. | `json.loads` failure → `decoded=None` → empty dict written. No valid path produces this state. | Preserve raw payload or refuse the corrupt row. | backend-developer |
## Verdict
Pass — AC-14..AC-20 satisfied: 401 token gate, opt-in default off (shipped in `SHIPPED_SETTING_KEYS`, `DEFAULT_SETTING_KEYS` untouched), 422/409/404/502 typed gates before LLM, 1 `llm_usage` row via real runtime, SecretMasker on system+user+reason+hint+errors, one-tx project-scoped flag write, no prompt/response persisted, F-099 harness offline (`app.evaluation` does not import `cross_model`). F127-R1/R2/R3 resolved; R4..R7 non-blocking with owners.
## Untested edges
No pytest re-execution by this seat (QA wave-2 receipts on 0d3ca18b1 apply: F-127 paths byte-identical at de724efc3); runtime retry path (>1 `llm_usage` row) not exercised; `_state.md` still records a round-4 Changes-requested at 01:33:14 targeting backend-developer-wave-1 (R1 already fixed in cfac882e8, Pass report 01:45:00) — orchestrator should refresh state.
