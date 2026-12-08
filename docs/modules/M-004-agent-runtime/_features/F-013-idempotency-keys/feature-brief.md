---
id: F-013
name: Batch/Step Idempotency Keys (D-04)
slug: idempotency-keys
module-id: M-004
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:10:21Z
last-updated: 2026-12-08T07:09:23Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/keys.py
  - services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py
---
# Feature: Batch/Step Idempotency Keys (D-04)

## Description

D-04 gives every generation batch and every step inside it a deterministic identity, so a redelivered step can be answered from what was already computed instead of paying for the same model call twice. This feature owns that identity: `batch_key` for a document batch and `step_key` chained from it, both lowercase sha256 hex over a fixed pipe-delimited component string — `sha256("{doc_id}|batch|{index}|{prefix}")` and `sha256("{batch_key}|step|{index}|{name}")`. The consumer is `AgentRuntime.run_step`, which returns the stored model when the key is known (`app/agents/runtime.py:115-117`) and stores the result after a successful step (`:155`), and the TestArchitect loops, which build one key per chat request and one per document batch. The keys are the only identity a re-delivery has: the runtime does not re-hash the prompt, so a caller must put every input that changes the answer into the key components.

## Business Intent

§13 D-04:581 freezes the keys because batch generation is the expensive, fragile part of GĐ1: "Khoá idempotency `batch_key`/`step_key` cho batch và step; prompt batch kế tiếp mang `batch_index` + `generated_case_codes` để không lặp case và không lệch mã `TC-xxx`". A retry after a transport failure, a redelivered WebSocket request or a resumed run must not create a second set of cases nor a second charge. Deterministic keys also make replay debuggable: the same input reproduces the same key, so §13 Q-02's "debug/replay từng step dễ hơn" is a property of the key, not of a framework's session store. The key material must be reproducible from stored data alone, which is why the components are ids and indices rather than random tokens or timestamps.

## Flow Summary

Main: the caller computes the identity before the call — for a document batch, `batch_key = sha256("{doc_id}|batch|{index}|{prefix}")` and then `step_key = sha256("{batch_key}|step|{index}|{name}")`; for a single chat request, one step key. It passes the step key to `run_step`. On a first delivery the runtime masks, gates, calls the model, validates and stores the model under that key; the step is `SUCCEEDED` and the caller persists the artifact.

Alternate: a redelivery of the same `step_key` (a retried request, a resumed loop) returns the stored model immediately — no masking pass, no budget charge, no second `LLMClient.complete`, no additional `StepRecord`.

Error: a step that never succeeded — retries exhausted, budget refused, or a transport failure on the last attempt — has no stored entry, so a later delivery with the same key runs for real and may succeed. A caller that reuses a key for different inputs silently receives the older result; that is why the key components, not the prompt, define identity.

## Acceptance Criteria

- AC-8 (Must): Given a `step_key` that already completed successfully, when `run_step` is called again with that key (even with different prompt text), then the stored model is returned unchanged, `LLMClient` receives no second call, `tokens_used` does not grow, and no additional `StepRecord` is appended. Source: §13 D-04:581 — "Khoá idempotency `batch_key`/`step_key` cho batch và step"; `runtime.py:115-117` — "D-04: redelivered step replays its stored result".
- AC-9 (Must): Given `doc_id`, batch `index` and `prefix`, when the batch key is built, then it is the lowercase hex `sha256` digest of the UTF-8 string `"{doc_id}|batch|{index}|{prefix}"` — 64 hex characters, no colon frame, no truncation — and recomputing it after a process restart with the same inputs returns the identical value. Source: §13 D-04:581; the frozen helper `app/ingestion/chunker.py:73-76` — `f"{doc_id}|batch|{batch_index}|{content_prefix}"` then `hashlib.sha256(payload).hexdigest()`.
- AC-10 (Must): Given a `batch_key`, a step `index` and a step `name`, when the step key is built, then it is the lowercase hex `sha256` digest of `"{batch_key}|step|{index}|{name}"`, chained from the batch key, so a step key cannot be produced for a batch that has no batch key. Source: §13 D-04:581; `chunker.py:79-82` — `f"{batch_key_value}|step|{step_index}|{step_name}"`.
- AC-11 (Must): Given two steps that differ only in batch `index`, step `name` or `prefix`, when their keys are computed, then the keys differ, so a delivery for one batch can never replay the stored result of another and no false hit occurs. Source: §13 D-04:581 — the key exists "để không lặp case và không lệch mã `TC-xxx`". [derived: the spec states the composition but not the collision property it implies]
- AC-12 (Must): Given a step whose attempts were exhausted (`FAILED`) or that the budget gate refused, when the same `step_key` is delivered again, then no result is replayed — the model is called again and the step can succeed, because a failure is not cached. Source: §13 D-04:581 with `runtime.py:155-160` (the result is stored only after success). [derived: D-04 says a redelivered step replays its stored result; a failed step has no stored result]

## In Scope

- `batch_key` and `step_key` derivation: components, order, sha256 hex form, chain from batch to step.
- Replay identity in `run_step`: a known key returns the stored model with no egress and no charge.
- Key sensitivity: distinct batches, steps and prefixes never share a key (no false hit).
- Failure is not cached: a failed or refused step stores no entry and re-runs on redelivery.
- The caller-side rule that every input changing the answer belongs in the key (the runtime does not re-hash prompts).

## Out of Scope

- A durable, cross-process replay store: GĐ1 replays from the runtime's in-memory map; persistence and reload are not contracted here.
- The reconciliation of the current local key shape (`test_architect.py:112,119`) with the D-04 form — an open decision for the solution designer (lean spec OD-1/OD-2), not silently accepted here.
- Persisting keys as columns, indices or unique constraints — M-002 schema.
- De-duplication of generated `TC-xxx` codes and batch termination — F-015 AC-24.
- Masking of the key preimage — keys stay in-process; any egress of key material would be a separate concern.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `TestArchitect` (F-015) | compute | Builds one key per chat request and per document batch |
| `AgentRuntime` (F-012) | read/write | Reads the key to replay; writes the stored result after success |
| `OrchestratorAgent` / API caller | compute | Re-sending a request must reuse the identical key to benefit from replay |
| End user | none | Never sees or supplies keys (Q-04:571) |

## Entities

- `batch_key` — 64-char lowercase sha256 hex over `{doc_id}|batch|{index}|{prefix}`.
- `step_key` — 64-char lowercase sha256 hex over `{batch_key}|step|{index}|{name}`.
- Replay entry — `step_key → validated model`, written only on `SUCCEEDED` (`runtime.py:98,155`).
- Key components — `doc_id`, batch `index`, `prefix` (content-derived, default empty), step `index`, step `name`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-013-BR-1 | Keys are sha256 hex over the fixed pipe composition; no random salt, timestamp or counter | key derivation | D-04:581; `chunker.py:73-82` |
| F-013-BR-2 | The step key is chained from the batch key, never derived independently | key derivation | D-04:581; `chunker.py:79-82` |
| F-013-BR-3 | The same key reproduces the same stored result; a different batch/step/prefix never does | replay | D-04:581 |
| F-013-BR-4 | Only a succeeded step stores a result; failures are never replayed | replay | `runtime.py:155-160` |
| F-013-BR-5 | The caller must embed every input that changes the answer in the key, because replay ignores the prompt | caller contract | `runtime.py:14` — "must embed every input in the key" |

## Testing Strategy

(populated by qa stage)
