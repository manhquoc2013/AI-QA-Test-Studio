---
id: F-008
name: SecretMasker (Zero-Leak Outbound)
slug: secret-masker
module-id: M-003
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:09:48Z
last-updated: 2026-12-08T02:14:48Z
locked-fields: []
version: 1
consumed_by_modules:
  - M-004
source-paths:
  - services/agent-orchestrator/app/security/secret_masker.py
  - services/agent-orchestrator/app/security/__init__.py
  - services/agent-orchestrator/tests/test/test_secret_masker.py
---
# Feature: SecretMasker (Zero-Leak Outbound)

## Description

SecretMasker is the one sanitizer every outbound string passes before an LLM call or a write to a
shared log. It runs nine ordered pattern groups over the text — PEM private-key blocks, three-part
JWT (`eyJ…`), `Bearer <token>`, provider key shapes (`sk-…`, `ghp_…`, `AIza…`),
`Server=…;Password=…;` connection strings, database URIs (`postgres://`, `mysql://`,
`mongodb+srv://`), and the `password|passwd|pwd=`, `secret=`, `token|api_key|access_token=` pairs —
and replaces every hit with exactly one of five named placeholder tokens. Each token is one of the
names `REDACTED_API_KEY`, `REDACTED_JWT`, `REDACTED_PASSWORD`, `REDACTED_CONN_STR`,
`REDACTED_PRIVATE_KEY`, rendered on the wire inside square brackets (the literal values live in
`app/security/secret_masker.py:23-27`). A structured sibling, `mask_value`, walks dicts, lists and
tuples so a JSON body sent to the model carries no raw secret while keeping its shape valid for
downstream Pydantic validation. The masker is idempotent and never raises on ordinary input.

## Business Intent

§7.1 and §12 require that API keys, passwords, connection strings and private keys never leave this
machine inside an LLM request or a shared log line. Concentrating that obligation in one component
with a frozen five-token vocabulary turns "zero-leak outbound" into a property one component can be
tested for, instead of a discipline every caller must remember, and keeps a redacted prompt
diagnosable: the placeholder still says what kind of secret stood there (§7.1, ADR-006, §12
"Che dữ liệu nhạy cảm").

## Flow Summary

Main: a caller hands text to `mask` → the nine rules run in a fixed order (broadest contextual
patterns first, so a whole connection string or URI is redacted as one unit before its `key=value`
fragments are scanned) → the caller receives text in which every match is a named placeholder.
Structured path: a caller hands a dict/list/tuple to `mask_value` → strings are masked recursively,
a value under a secret-named key (`password`, `passwd`, `pwd`, `secret`, `token`, `api_key`,
`access_token`) is replaced whole, and non-string scalars plus container types pass through so JSON
stays structurally valid. Repeat path: masking already-masked text returns it unchanged, which is
what makes it safe to mask pre-call and again on a retry suffix. Alternate: benign text is returned
byte-identical. Error: a non-string argument is returned as-is, never raised on.

## Acceptance Criteria

- AC-1 (Must): Given text carrying an API key or token in the `sk-…`, `ghp_…`, `AIza…`, `Bearer <token>` or three-part `eyJ…` JWT shape, when the text is masked, then every match is replaced by the `REDACTED_API_KEY` token (the `REDACTED_JWT` token for the JWT shape) and no fragment of the raw credential survives in the output. Source: §7.1 line 405 — "Khóa API / token dạng `sk-...`, `ghp_...`, `AIza...`, `Bearer <token>`, JWT 3 phần `eyJ...`."
- AC-2 (Must): Given config, URL, JSON or log text holding a `password=`, `passwd=`, `pwd=`, `secret=`, `token=`, `api_key=` or `access_token=` pair, when the text is masked, then the pair's value is replaced by the `REDACTED_PASSWORD` token (password/secret shapes) or the `REDACTED_API_KEY` token (token shapes) and the value string no longer appears. Source: §7.1 line 406 — "Cặp `password=...`, `pwd=...`, `secret=...`, `token=...`, `api_key=...` trong config/URL/JSON/log."
- AC-3 (Must): Given text with a database connection string (`Server=…;Password=…;`, `postgres://user:pass@…`, `mysql://…`, `mongodb+srv://…`) or a `-----BEGIN … PRIVATE KEY-----` block, when the text is masked, then the connection string is replaced by the `REDACTED_CONN_STR` token and the key block by the `REDACTED_PRIVATE_KEY` token, with no key material or password left. Source: §7.1 lines 407–408 — "Chuỗi kết nối database (`Server=...;Password=...;`, `postgres://user:pass@...`, `mongodb+srv://...`)." / "Khối `-----BEGIN ... PRIVATE KEY-----`."
- AC-4 (Must): Given any masked output, when the redaction tokens in it are collected, then the set is a subset of exactly five tokens — `REDACTED_API_KEY`, `REDACTED_JWT`, `REDACTED_PASSWORD`, `REDACTED_CONN_STR`, `REDACTED_PRIVATE_KEY` — and no sixth placeholder is ever emitted. Source: §7.1 line 404 — "Che giấu tự động các mẫu dữ liệu nhạy cảm bằng token thay thế có định danh (ví dụ … )" [five named tokens listed verbatim in the source line].
- AC-5 (Must): Given text already masked once, when it is masked a second time, then the second output equals the first (no pattern matches a placeholder), and given ordinary text with no secret shape, when it is masked, then it is returned unchanged. Source: §7.1 line 403 — "Trước khi gửi bất kỳ chuỗi nào … tới LLM provider" (the same text passes the masker more than once on the pre-call and retry paths). [derived: idempotency is the consequence of re-masking the same outbound string at two call sites]
- AC-6 (Must): Given a dict/list/tuple payload whose strings and secret-named keys carry raw secrets, when `mask_value` is applied, then secret strings are replaced by their token, a value under a secret-named key is replaced whole, benign values and keys survive unchanged, non-string scalars keep their value and type, the tuple/list/dict container type is preserved, and the raw secret is absent from the serialized result. Source: §7.1 line 406 — "… trong config/URL/JSON/log."
- AC-7 (Must): Given an agent step whose prompt, user message or retry suffix carries a secret, when the step reaches the LLM adapter, then system and user text arriving at the adapter are the masked forms (pre-call mask, retry-suffix mask, adapter call), so no unmasked variant reaches the provider; replaying a step returns the stored result without re-emitting the prompt. Source: §7.1 line 403; enforcement sites `app/agents/runtime.py:119-120`, `:129`, `:138-139` (wiring owned by M-004 F-012).

## In Scope

- `mask(text) -> str`: nine ordered pattern groups mapped onto the five named placeholder tokens (§7.1).
- `mask_value(obj) -> Any`: recursive masking for dict / list / tuple, secret-named-key value replacement,
  structure-preserving pass-through of keys and non-string scalars (§7.1 "trong JSON").
- Idempotency of `mask`, and immunity of benign text (§7.1 line 403).
- The public placeholder constants `API_KEY`, `JWT`, `PASSWORD`, `CONN_STR`, `PRIVATE_KEY` and the
  `PLACEHOLDERS` tuple that M-004 imports (contract frozen, see lean spec).
- The outbound enforcement contract that M-004 F-012 must honour at every LLM call site.

## Out of Scope

- The runtime call sites themselves (pre/post-call hooks, token budget, retry policy) — M-004 F-012.
- Any inbound or at-rest encryption; masking is an outbound transformation only (§7.1 scope).
- A configurable or user-extensible pattern list, false-negative management, and a policy for secrets
  split across prompt boundaries — no source asks for them in GĐ1.
- Masking of evidence artifacts on disk and log retention policy — §6.3 / GĐ2–GĐ3 evidence store.
- UI surfacing of redaction counts — §8 desktop shell, later phase.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Agent runtime / orchestrator (caller) | write | Must pass system text, user text and retry suffix through `mask` / `mask_value` before the adapter call (§7.1) |
| Parser / chunker / logger (caller) | write | Same obligation for chunk content, accessibility tree and error logs (§7.1 line 403) |
| End user | none | Single local user, no auth/RBAC (§13 Q-04); sees masked prompts, never raw secrets in logs |

## Entities

None persistent. `SecretMasker` is a stateless function pair over strings and JSON-like values; it
owns no table and writes nothing (the five placeholder tokens are its only vocabulary).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-008-BR-1 | Every string bound for an LLM provider (chat, chunk, accessibility tree, error log) passes the masker first; there is no unmasked LLM call path | all outbound call sites | §7.1 line 403 |
| F-008-BR-2 | A match is replaced by one of exactly five named tokens; the vocabulary is closed | `mask`, `mask_value` | §7.1 line 404 |
| F-008-BR-3 | Rules run broadest-context first so a URI/connection string is redacted as one unit before its `key=value` fragments | rule ordering | §7.1 lines 407–408 (implementation note `secret_masker.py:53-65`) |
| F-008-BR-4 | Masking is idempotent and never alters benign text | `mask` | §7.1 line 403 [derived: re-masking at two call sites] |
| F-008-BR-5 | Values under a secret-named key are masked whole even when the value matches no textual pattern | `mask_value` | §7.1 line 406 ("trong JSON") |

## Testing Strategy

(populated by qa stage)
