---
id: F-014
name: OpenAI-Compatible LLM Adapter (Q-03)
slug: llm-adapter
module-id: M-004
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:10:25Z
last-updated: 2026-12-08T07:09:23Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/llm/adapter.py
  - services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py
---
# Feature: OpenAI-Compatible LLM Adapter (Q-03)

## Description

The adapter is the only place the orchestrator talks to a model. It exposes one protocol, `LLMClient.complete(system, user, model, max_tokens) -> str` (`app/llm/adapter.py:24-36`), and two implementations: `ScriptedLLM`, an offline client that pops scripted responses and records `{system, user, model, max_tokens}` for every call so tests can assert exactly what left the process, and `OpenAICompatibleClient`, which POSTs a chat-completions request through stdlib `urllib` — no SDK, no async client, no framework — to `{base_url}/chat/completions` with `temperature: 0.0`, the configured model, an `Authorization: Bearer` header and `max_tokens` only when the task supplies it. Response handling is strict: the assistant string is `choices[0].message.content`; a body that is not JSON, misses that path or returns a non-string is an `LLMError`, as is an HTTP or URL failure, and the error text never echoes the request (which carries the key).

## Business Intent

§13 Q-03:570 settles both the provider story and its cost: "Adapter **OpenAI-compatible**, model chọn theo cấu hình; `max_tokens` động theo tác vụ; Auto-Continuation `15–25 cases/batch`" — one code path must serve local Ollama and cloud providers "không sửa code lõi". A protocol with two implementations is what makes the GĐ1 suite honest: every masking, budget, retry and idempotency assertion in F-012/F-013 runs against a deterministic backend, while production swaps in the HTTP client without touching `AgentRuntime`. It is also the boundary where the zero-leak rule lands: the adapter is the last component before the network, so it must not add prompt text or credentials to its own error messages.

## Flow Summary

Main: `AgentRuntime` calls `complete(system, user, max_tokens)` → the client resolves the model (argument, else configured) → builds `{model, messages: [system, user], temperature: 0.0[, max_tokens]}` → POSTs to `{base_url}/chat/completions` with a bearer header and the configured timeout → reads the body → returns `choices[0].message.content`.

Alternate: in tests and local demos the same call reaches `ScriptedLLM`, which returns the next scripted response and records the call; the scripted sequence drives the retry, budget and replay scenarios offline, with no network.

Error: no model configured ⇒ `LLMError` before any request. HTTP status (e.g. 401) ⇒ `LLMError("HTTP <code> from chat completions endpoint")`, carrying neither prompt nor key. Connection failure/timeout ⇒ `LLMError` with the URL reason. A 200 whose body is not JSON, lacks `choices[0].message.content` or carries non-string content ⇒ `LLMError` about the shape; no partial text is ever returned, so the runtime retries instead of storing garbage.

## Acceptance Criteria

- AC-13 (Must): Given a configured `base_url`, key and model, when `complete(system, user, max_tokens=n)` runs, then exactly one POST goes to `{base_url}/chat/completions` whose JSON body is `{model, messages:[{role:"system"},{role:"user"}], temperature:0.0, max_tokens:n}` — the `max_tokens` key omitted when none is supplied — with header `Authorization: Bearer <key>`; and given no model argument and none configured, then `LLMError` is raised and no request is sent. Source: §13 Q-03:570 — "model chọn theo cấu hình; `max_tokens` động theo tác vụ"; `adapter.py:88-110`.
- AC-14 (Must): Given a 200 response whose `choices[0].message.content` is a string, when it is parsed, then that string is returned verbatim; given a body that is not JSON, misses `choices[0].message.content`, or holds a non-string content, then `LLMError` is raised and no partial or empty text is returned to the caller. Source: §13 Q-03:570 (one protocol over any compatible provider) and §7.2:415 — malformed model output must be retried, never stored.
- AC-15 (Must): Given the endpoint answers HTTP 401, when `complete` runs, then `LLMError` naming `HTTP 401` is raised and its message contains no prompt text, request body or `Authorization` value; given a connection failure or timeout, then `LLMError` carries the URL reason and the call fails instead of hanging. Source: §7.1:403 — "Trước khi gửi bất kỳ chuỗi nào … tới LLM provider" (the adapter is the last hop and must not echo what it sent); `adapter.py:111-118`.
- AC-16 (Must): Given `ScriptedLLM` holding a response sequence, when steps run, then each call appends `{system, user, model, max_tokens}` to `calls` and returns the next response in order, and a call made after the sequence is exhausted raises `LLMError` rather than returning empty text or looping. Source: §13 Q-03:570 — "Chạy được cả local (Ollama) lẫn cloud (OpenAI/DeepSeek/Claude) không sửa code lõi" (the scripted seam is the offline proof of that swap); `adapter.py:39-63`.
- AC-17 (Must): Given the adapter module, when its imports and the service's declared dependencies are inspected, then no third-party model SDK (`openai`, `anthropic`, or any `autogen*` package) is imported or declared, and the HTTP client uses stdlib `urllib` only, so changing provider is configuration. Source: §13 Q-03:570 — "không sửa code lõi"; §13 Q-02:569 (no AutoGen); AGENTS.md D-02.

## In Scope

- The `LLMClient` protocol: one synchronous completion call with `system`, `user`, `model`, `max_tokens`.
- `OpenAICompatibleClient`: request shape, auth header, timeout, response extraction, typed errors.
- `ScriptedLLM`: deterministic offline backend that records every call for assertions and fails loudly when exhausted.
- The no-SDK boundary: stdlib `urllib` only, no provider SDK and no agent framework.

## Out of Scope

- Masking and the budget gate — F-012 runs them before the adapter is reached; the adapter trusts its input is already masked.
- Retry policy and attempt accounting — F-012; the adapter only raises `LLMError`.
- Prompt construction per role, batch sizing and token estimation — F-015 and `runtime.py`.
- Streaming responses, tool/function calling, embeddings and multi-turn conversation state — not in GĐ1 (§13 Q-03).
- Provider-specific quirks beyond the OpenAI-compatible shape (e.g. DeepSeek reasoning fields) — later, via configuration.
- Key storage and secret retrieval — the caller configures the key; storing it is outside this module.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `AgentRuntime` (F-012) | invoke | The only caller; supplies already-masked prompts and `max_tokens` |
| Operator/configuration | write | Supplies `base_url`, key and default model; never passed through prompts |
| External model provider | execute | Receives the request; must be OpenAI-compatible (Q-03) |
| QA / test suite | read | Uses `ScriptedLLM.calls` to assert the exact outbound strings |
| End user | none | No direct access to the adapter (Q-04:571) |

## Entities

- `LLMClient` — protocol: `complete(*, system, user, model=None, max_tokens=None) -> str`.
- `ScriptedLLM` — `responses: Sequence[str]`, `calls: list[{system, user, model, max_tokens}]`.
- `OpenAICompatibleClient` — `base_url`, `api_key`, `model`, `timeout`; endpoint `{base_url}/chat/completions`.
- `LLMError` — transport or payload failure; the runtime retries it.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-014-BR-1 | One protocol, two implementations; the runtime never imports a provider directly | whole feature | Q-03:570 |
| F-014-BR-2 | The model comes from configuration (or an explicit argument); `max_tokens` is per task and omitted when unset | request build | Q-03:570 |
| F-014-BR-3 | `temperature` is `0.0` so a replayed step and a re-run agree | request build | Q-03 + D-04 replay determinism |
| F-014-BR-4 | Only `choices[0].message.content` is returned; any other shape is `LLMError` | response parse | Q-03:570; §7.2:415 |
| F-014-BR-5 | Error messages name the status or reason only — never the prompt, body or credentials | error path | §7.1:403 |
| F-014-BR-6 | No third-party model or agent SDK; stdlib `urllib` only | dependency boundary | Q-03:570; Q-02:569 |

## Testing Strategy

(populated by qa stage)
