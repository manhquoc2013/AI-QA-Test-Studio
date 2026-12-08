---
id: F-010
name: Chunker & Auto-Continuation Batch Loop
slug: chunker-auto-continuation
module-id: M-003
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:09:56Z
last-updated: 2026-12-08T02:14:49Z
locked-fields: []
version: 1
consumed_by_modules:
  - M-004
source-paths:
  - services/agent-orchestrator/app/ingestion/chunker.py
  - services/agent-orchestrator/tests/test/test_ingestion.py
---
# Feature: Chunker & Auto-Continuation Batch Loop

## Description

Chunking turns one parsed document into context-bearing pieces, and the batch planner turns "how
many test cases this document still needs" into the ordered list of batch sizes the generator will
be asked for. `chunk_markdown` splits on ATX headings: each heading opens a chunk holding its own
line plus the body up to the next heading, and the heading text (with its `#` level prefix) becomes
the chunk's `section_path`; text before the first heading becomes a preamble chunk with an empty
`section_path`, an empty or whitespace-only document yields no chunk, and every chunk carries a
`token_estimate`. `plan_batches(n, 15, 25)` returns sizes that respect the 15–25 ceiling of §3 Bước 3
and sum exactly to `n`. Two deterministic sha256 keys, `batch_key` and chained `step_key`, make a
redelivered batch or step replayable instead of duplicated (D-04), and together with `batch_index`
and `generated_case_codes` they keep a long Auto-Continuation run from repeating cases or drifting
its `TC-xxx` codes.

## Business Intent

§11 line 529 requires "Import và truy vấn **tài liệu/file lớn** qua FTS5 với **Auto-Continuation
batch (`15–25 cases/batch`)**", and the GĐ1 exit criterion (line 530) requires the resulting tree to
be produced "mà không đứt gãy batch"; §12 checks that a document generating over 40 test cases
persists all of them. Batching is what keeps a JSON answer from being truncated mid-object
(§7.2 "Vỡ JSON khi sinh hàng loạt test case"), and idempotency keys are what let the loop be resumed
after a redelivered step without duplicating rows or shifting case codes (D-04) — without them a
retry silently corrupts the tree's identity.

## Flow Summary

Main: a parsed document enters → `chunk_markdown` splits it on headings into `Chunk(section_path,
content, token_estimate)` values, preamble first if any → the caller stores each chunk and indexes
it with FTS5, joining `doc_id` to the chunk (§3 Bước 2). Planning path: the orchestrator computes how
many cases remain and calls `plan_batches(n, 15, 25)` → sizes that never exceed 25 and sum to `n` →
each batch is identified by `batch_key(doc_id, batch_index, content_prefix)` and each step inside it
by `step_key(batch_key_value, step_index, step_name)`. Loop path: generate the batch, validate with
Pydantic, write with `binding_status = "UNBOUND"`, then check whether scenarios remain and whether
`max_batches` is reached; if work remains, request the next batch with its `batch_index` and the
already-generated case codes, and emit a progress event (§3 Bước 3). Alternate: a document without
headings yields one chunk. Error: an empty document yields no chunk, so no empty prompt is generated;
a redelivered step replays its stored result instead of re-invoking the model (D-04).

## Acceptance Criteria

- AC-13 (Must): Given a markdown document with ATX headings, when it is chunked, then each heading starts a chunk whose `section_path` is that heading line (`#` level prefix plus title, immediate heading only), whose `content` runs from the heading to the next heading, and whose `token_estimate` equals `estimate_tokens(content)` of that same content. Source: §3 line 118 — "Chia tài liệu theo cấu trúc mục/tiêu đề (hoặc sliding window có overlap nhỏ nếu văn bản dài không có heading)."
- AC-14 (Must): Given text before the first heading, when the document is chunked, then that text becomes its own chunk with an empty `section_path`; given a document with no heading, then it yields exactly one chunk with an empty `section_path`; given an empty or whitespace-only document, then it yields no chunk at all. Source: §3 line 119 — "Mỗi chunk lưu kèm: `doc_id`, `section_path`, `content`, `token_estimate`, `fts5_rowid`." [derived: the preamble/no-heading/empty edges follow from §3 line 118 splitting on heading structure]
- AC-15 (Must): Given any text, when `estimate_tokens` is applied, then the result is `len(text) // 4` (the GĐ1 heuristic), so the same text always yields the same estimate and an empty text yields 0. Source: §7.2 line 415 batch sizing ("chia batch `15–25 cases/lần`") needs a token estimate; the 4-characters-per-token rule is the GĐ1 simplification documented in `chunker.py:19-26`. [derived: no source fixes a tokenizer for GĐ1]
- AC-16 (Must): Given a case count `n` with the default 15–25 window, when `plan_batches(n, 15, 25)` runs, then `n <= 0` yields an empty plan, `n <= 25` yields the single batch `[n]`, every batch is at most 25, the sizes sum exactly to `n`, batches stay as balanced as the ceiling allows, and no batch drops below 15 unless the 25 ceiling makes that arithmetically impossible. Source: §3 line 123 — "**Ngưỡng batch mặc định:** `15–25 test cases / lần gọi` (hoặc theo từng `Scenario` nhỏ) để đảm bảo output JSON không bị cắt cụt và giữ chất lượng bước kiểm thử cao."
- AC-17 (Must): Given a document id, a batch index and a content prefix, when `batch_key` is computed, then it returns a 64-character lowercase hex sha256 over `"{doc_id}|batch|{batch_index}|{content_prefix}"`, identical inputs give an identical key, and changing any one of the three components changes the key. Source: §13 D-04 — "Khoá idempotency `batch_key`/`step_key` cho batch và step; prompt batch kế tiếp mang `batch_index` + `generated_case_codes` để không lặp case và không lệch mã `TC-xxx`."
- AC-18 (Must): Given a batch key, a step index and a step name, when `step_key` is computed, then it returns a 64-character lowercase hex sha256 over `"{batch_key}|step|{step_index}|{step_name}"`, identical inputs give an identical key, a different step index or name gives a different key, and recomputing the parent batch key from the same inputs reproduces the same step key (the chain is deterministic). Source: §13 D-04 (same line as AC-17).
- AC-19 (Must): Given a document whose scenarios need more cases than one batch, when the Auto-Continuation loop runs, then each request uses the next planned batch size with its `batch_index` and the already-generated case codes, every batch is validated with Pydantic and persisted as `binding_status = "UNBOUND"`, the loop continues while scenarios remain and `max_batches` is not reached and then stops, each generated case is persisted exactly once with no repeated `TC-xxx` code, and a progress event is emitted per batch. Source: §3 line 128 — "Kiểm tra còn `Scenario`/phần nào chưa sinh hay đạt `max_batches` chưa → nếu còn, tự động gọi batch kế tiếp và phát event tiến độ qua WebSocket."; §12 line 556 ("1 tài liệu dài sinh trên 40 test cases (kiểm tra `Auto-Continuation` lưu đủ vào DB)").

## In Scope

- `chunk_markdown(text) -> list[Chunk]` with heading-level `section_path`, preamble chunk and empty
  input behaviour (§3 Bước 2).
- `estimate_tokens(text) -> int` — the documented 4-characters-per-token GĐ1 estimate.
- `plan_batches(n, min=15, max=25) -> list[int]` — ceiling, exact total, soft floor (§3 Bước 3).
- `batch_key(doc_id, batch_index, content_prefix)` and `step_key(batch_key_value, step_index, step_name)`
  as frozen D-04 keys (contract consumed by M-004 F-013).
- The Auto-Continuation loop's stop conditions (`scenarios remaining`, `max_batches`) and the
  per-batch `batch_index` / `generated_case_codes` hand-off.
- The chunk fields the storage layer stores: `section_path`, `content`, `token_estimate` (+ `doc_id`
  supplied by the caller when the chunk is written).

## Out of Scope

- Persisting chunks, FTS5 indexing/ranking and the `document_chunks` DDL — M-002 F-006/F-007 (§4.1).
- Sliding-window chunking with overlap for long heading-less text — named in §3 line 118 as the
  alternative; not implemented in GĐ1 (`chunker.py` docstring records it as the upgrade path).
- Full heading breadcrumb (parent headings joined by `/`) — GĐ1 records the immediate heading only.
- A real tokenizer (tiktoken or model tokenizer) — upgrade path for D-05 budget control.
- Case generation, Pydantic SOP validation and WebSocket emission — M-004 (§3 Bước 3, §10.1).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Orchestrator (caller) | read | Plans batches and drives the continuation loop; reads the plan, never resizes a batch on its own |
| Ingestion / repository (caller) | write | Stores each chunk with `doc_id` + `section_path` + `content` + `token_estimate` (M-002 F-007) |
| TestArchitect step (consumer) | read | Receives one batch per call, bounded by the 25 ceiling |
| End user | none | Single local user, no auth/RBAC (§13 Q-04) |

## Entities

- `Chunk` — frozen dataclass `(section_path: str, content: str, token_estimate: int)`.
- `document_chunks` row — `doc_id`, `section_path`, `content`, `token_estimate`, `fts5_rowid`
  (§3 line 119; DDL owned by M-002 F-006).
- Idempotency keys — `batch_key` and `step_key`, 64-hex sha256 strings (D-04); derived, not stored here.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-010-BR-1 | A batch never exceeds 25 cases and the plan's sizes always sum to the requested count | `plan_batches` | §3 line 123 |
| F-010-BR-2 | 15 is a soft floor: a batch falls below it only when the 25 ceiling forces it | `plan_batches` | §3 line 123 |
| F-010-BR-3 | `batch_key` and `step_key` are deterministic sha256 over their documented component strings; identical inputs replay, never duplicate | generation loop | §13 D-04 |
| F-010-BR-4 | The next batch request carries `batch_index` and the already-generated case codes so cases are not repeated and `TC-xxx` codes do not drift | continuation loop | §13 D-04 |
| F-010-BR-5 | The loop stops on scenario exhaustion or `max_batches`, whichever comes first, and emits a progress event per batch | Auto-Continuation | §3 line 128 |

## Testing Strategy

(populated by qa stage)
