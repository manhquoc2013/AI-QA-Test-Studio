---
id: F-011
name: Document Parsers (md/docx/pdf/xlsx/openapi/code/image)
slug: document-parsers
module-id: M-003
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:10:00Z
last-updated: 2026-12-08T02:14:50Z
locked-fields: []
version: 1
consumed_by_modules:
  - M-004
source-paths:
  - services/agent-orchestrator/app/ingestion/parsers/__init__.py
  - services/agent-orchestrator/app/ingestion/__init__.py
  - services/agent-orchestrator/tests/test/test_ingestion.py
---
# Feature: Document Parsers (md/docx/pdf/xlsx/openapi/code/image)

## Description

The parser layer is the door a document passes through before chunking: it takes the raw text of one
source and returns the single normalized envelope `{"kind", "content"}` — `kind` names the source
format, `content` is the text the rest of the pipeline consumes. GĐ1 ships the two formats that need
no binary decoding, `parse_text` (`kind = "text"`) and `parse_markdown` (`kind = "markdown"`), both
passthrough: the content is returned unchanged so headings survive for the chunker. The remaining
formats of §3 Bước 1 — `.docx`, `.pdf`, `.xlsx`, `.csv`, OpenAPI/Swagger, SQL schema, source code and
UI images — are declared, not stubbed: they land in later waves and must reuse this same two-key
envelope so the chunker, the storage write and the M-004 generation step never branch on a new shape.
`kind` stays a parser-level discriminator and is not conflated with the closed `source_type` enum the
storage row stores (§4.1).

## Business Intent

§3 Bước 1 promises one ingestion entry for both free chat and imported documents, and §11 line 530
makes it the GĐ1 exit condition — "Nhập 1 đoạn chat hoặc 1 file spec đều sinh ra cây `Story →
Scenario → TestCase` hợp lệ … mà không đứt gãy batch": chat and documents must reach the same
generation path. Fixing the envelope as two keys means every format added later is a parser
swap, not a pipeline change — which is what lets GĐ1 ship text/markdown honestly, without pretending
binary formats work, and keeps the §4.1 `source_type` column a closed, declarative set rather than a
value each parser invents.

## Flow Summary

Main: the ingestion step receives a source whose `source_type` is `chat` or `markdown` → it calls
`parse_text` or `parse_markdown` → the parser returns `{"kind", "content"}` with the text byte-identical
→ the chunker (F-010) splits that content on headings. Alternate: markdown content keeps its `#`
headings untouched, so the chunker can derive `section_path` without re-parsing the source. Later
wave: a new format adds its own function returning the same two keys with its own `kind` value, and
nothing downstream changes. Error: a format outside the GĐ1 set is refused as unsupported at the
dispatch point — it is never passed through as `kind: "text"`, which would silently feed binary noise
into chunking and FTS5.

## Acceptance Criteria

- AC-20 (Must): Given text input, when `parse_text` runs, then it returns exactly `{"kind": "text", "content": <the input, unmodified>}`; given markdown input, when `parse_markdown` runs, then it returns exactly `{"kind": "markdown", "content": <the input, unmodified>}`, with headings and whitespace preserved. Source: `app/ingestion/parsers/__init__.py:1-4` — "GĐ1 ships text/markdown passthrough only"; §3 line 112 — "**`DOC_INGEST_AND_GENERATE`:** Người dùng import tài liệu (`.md`, …)".
- AC-21 (Must): Given any parser output, when its keys are inspected, then it holds exactly `kind` and `content` — `kind` a non-empty string naming the source format, `content` a string — and no parser adds a third top-level key or wraps the text in a structure the chunker must unpack. Source: `parsers/__init__.py:3-4` — ".docx/.pdf/.xlsx/.csv/OpenAPI/SQL parsers land in later waves and reuse this {kind, content} contract."
- AC-22 (Must): Given a source whose format is outside the GĐ1 set (`.docx`, `.pdf`, `.xlsx`, `.csv`, OpenAPI/Swagger, SQL schema, code folder, UI image), when ingestion dispatches it, then the request is refused as unsupported for this phase and no chunk is produced — the raw bytes are never returned as `kind: "text"`. Source: §3 line 112 (the format list) + `parsers/__init__.py:3-4` ("GĐ1 ships text/markdown passthrough only"). [derived: a silent passthrough would satisfy the envelope while violating the §3 intent of format-aware ingestion]
- AC-23 (Should): Given a markdown document, when it is parsed, then the parser returns the whole content unchunked, and chunking happens only in the next step, so `parse_markdown` followed by `chunk_markdown` yields the same `section_path` values as chunking the raw document. Source: §3 Bước 1 → Bước 2 ordering (parse, then "Chia tài liệu theo cấu trúc mục/tiêu đề", line 118). [derived: the two steps are separate in the spec]
- AC-24 (Must): Given a parsed document that is persisted, when the storage row is written, then `source_type` is a value from the closed §4.1 set (`'chat' | 'markdown' | 'docx' | 'pdf' | 'xlsx' | 'openapi' | 'code' | 'image'`) and the parser's `kind` remains a parser-level discriminator — a new parser may not introduce a new `source_type` value on its own. Source: §4.1 line 169 — "source_type TEXT NOT NULL, -- 'chat' | 'markdown' | 'docx' | 'pdf' | 'xlsx' | 'openapi' | 'code' | 'image'".

## In Scope

- `parse_text(text) -> dict` and `parse_markdown(text) -> dict` as GĐ1 passthrough parsers.
- The frozen `{"kind", "content"}` envelope every later parser must reuse.
- The declared-but-deferred format list from §3 Bước 1, recorded as out of GĐ1 scope (not stubbed).
- The separation between the parser discriminator `kind` and the stored `source_type` enum (§4.1).

## Out of Scope

- Binary/structured extraction: `.docx`, `.pdf`, `.xlsx`, `.csv`, OpenAPI/Swagger, SQL schema, source
  code and UI-image (OCR/vision) parsing — later waves; the envelope is the only contract now.
- Encoding detection, file reading from disk and path safety — the caller/MCP workspace layer.
- Chunking, token estimation, FTS5 indexing — F-010 and M-002 F-006.
- Image understanding for UI/flowchart sources (needs vision path, GĐ2+ per §11).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Ingestion step (caller) | read | Selects the parser by `source_type` and receives the two-key envelope |
| Chunker (consumer) | read | Consumes `content` only; never re-reads the source file |
| Storage layer (consumer) | write | Persists the §4.1 `source_type` value, not the parser `kind` |
| End user | none | Single local user, no auth/RBAC (§13 Q-04); supplies the document through the UI/chat |

## Entities

- Parsed document — `{kind: str, content: str}`, the only parser output shape (in-memory, not a table).
- `source_documents` row — `source_type` from the closed §4.1 enum, `file_path`, `checksum_sha256`,
  `created_at` (DDL owned by M-002 F-006).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-011-BR-1 | Every parser returns exactly `{kind, content}`; the envelope is frozen for later formats | all parsers | `parsers/__init__.py:3-4` |
| F-011-BR-2 | GĐ1 parsers are passthrough: content is returned unmodified so headings survive for chunking | `parse_text`, `parse_markdown` | `parsers/__init__.py:1-4` |
| F-011-BR-3 | A format outside the GĐ1 set is refused as unsupported, never passed through as text | dispatch | §3 line 112 + `parsers/__init__.py:3-4` |
| F-011-BR-4 | `source_type` is the closed §4.1 enum; a parser may not extend it | persistence hand-off | §4.1 line 169 |

## Testing Strategy

(populated by qa stage)
