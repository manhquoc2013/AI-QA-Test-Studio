# M-004 wave 1 — runtime, keys, adapter, architect

## Work orders delivered
- WO-f012-runtime **implemented** (AC-1–AC-7): retry tail bounded as a whole — `_RETRY_TAIL_CHARS=500` split over the last two errors, two 500-char errors now give 504 not ~1010; every collected error (transport, JSON, `ValidationError`) masked at collection so `StepFailed` never echoes a secret; message keeps 12 key chars + `...`, never a 64-hex digest; budget refusal still precedes the call and records `attempts`; one `StepRecord` per finished step, unchanged.
- WO-f013-keys **implemented** (AC-8–AC-12): `app/agents/keys.py` NEW — `validate_doc_id`, `chat_identity`, `document_identity`, `batch_key_for`, `step_key_for`, `chat_step_key`, `document_step_key`; every key delegates to `chunker.batch_key`/`step_key`; one `hashlib.sha256` site serves both identity digests; empty/frame-bearing id raises `ValueError` before any call.
- WO-f014-adapter **implemented** (AC-13–AC-17): `TimeoutError`/`ConnectionError` → `LLMError` naming URL + reason only; `HTTPError`→status stays first; 200-shape rules, `max_tokens` omission, no-model refusal untouched.
- WO-f015-architect **implemented** (AC-18–AC-24): `_hash` deleted, both paths key only through `app.agents.keys`, keyword-only `doc_id` (validated up front, derived when absent); `<1` raises before any call, `None`/`101`→100, counts-only event per batch, repeats dropped, short/all-repeat batch ends the loop.

## Files changed
`app/agents/keys.py` (new), `app/agents/runtime.py`, `app/llm/adapter.py`, `app/agents/test_architect.py`.

## Tests owed
`cd services/agent-orchestrator && pytest tests/test_test_architect.py tests/test_browser_coder.py tests/test/test_ingestion.py -q` — AC-1–AC-7 `test_runtime_*`, AC-8–AC-12 `test_keys_*` + ingestion `test_batch_key_*`/`test_step_key_*`, AC-13–AC-17 `test_openai_compatible_*`, AC-18–AC-24 `test_generate_from_*`. Ran: 41 passed (run_call_00_fBGlPtjpTnb62disKqTs1773), 100 passed (run_call_00_ET_v5chJJXBwzo1CQF1zo8l2820), declared `-k` subsets 11/5/10/11 passed. AC-1 case at `tests/test_test_architect.py:214` passes; QA's file untouched.

## Build, lint, typecheck
Build: none for Python (no compile step). Typecheck: pyright clean on all four files (one pre-existing return-type diagnostic fixed with `cast`). Lint **not run**: `ruff` absent (`No module named ruff`, not on PATH) — needs `pip install -e "…[dev]"`, outside this seat's grants.

## Data and contract changes
New public module `app/agents/keys.py`; chat/document step-key values change shape. Persisted data `none` — keys live only in `AgentRuntime._replay` (in-process), not in the DB or evidence, so no migration; rollback is `git revert` of the four files.

## Method
Design D1/D2/D5/D6/D8 + DD-1…DD-4. Rejected: a local key frame in `test_architect` (D1), `doc_id` alone as identity (T5 cross-tenant replay). Thresholds: §12:554 / §3:123 for `MAX_BATCHES=100`.
JOURNAL line (docs/JOURNAL.md outside my scope): `M-004 wave 1 — D-04 keys extracted to app/agents/keys.py (delegates to chunker.batch_key/step_key, project_id inside every identity, caller doc_id accepted); AgentRuntime masks errors at collection and bounds the retry tail to 500 chars total; adapter maps TimeoutError/ConnectionError to LLMError.`

## Open risks
`ruff` unverified (owner QA/CI); `validate_doc_id` also refuses `:` to keep `document:{project}:{doc_id}` unambiguous — owner solution-designer if M-002 issues ids with `:`; DD-3 masks what the runtime collects, not model-reworded secrets (accepted, owner security-auditor).
