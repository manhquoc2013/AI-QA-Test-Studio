---
module: M-003
stage: engineering-business-analyst
output: lean
verdict: Pass
source: docs/MASTER_SPECIFICATION.md (v2.0.0-DETAILED) §3, §4.1, §7.1–§7.2, §11 (GĐ1), §12, §13 (Q-01, D-04); MODULE_PLAN §3; AGENTS.md (D-02/D-10); TRI-1796644757798-63a7
features: F-008, F-009, F-010, F-011
revision: 2026-12-08 re-emitted after git history rewrite; content unchanged
---
# Lean Spec — M-003 Security & Document Ingestion

## Scope & Non-Goals
In: outbound masking with a closed five-token vocabulary (F-008); 4-mode router, 2 modes executable in GĐ1 (F-009); markdown chunking, 15–25 batch planning, D-04 keys and the Auto-Continuation stop contract (F-010); the `{kind, content}` parser envelope, text/markdown only (F-011) — the Phase-1 code on disk is the contract, fixed here for M-004 rather than re-invented.
Out: pre/post-call hooks, SOP validation and batch generation (M-004 F-012/F-013); chunk persistence and FTS5 (M-002 F-006); browser mapping and healing (M-006, GĐ2–GĐ3); `.docx/.pdf/.xlsx/.csv`/OpenAPI/SQL/code/image parsers, OCR, sliding-window overlap chunking, full heading breadcrumb, desktop UI (later waves).

## Actors & Flows
Actors: end user (single local user, no RBAC — §13 Q-04); orchestrator / session starter; ingestion step; generator step (M-004); storage layer (M-002).
Main: mode resolved (F-009) → source parsed to `{kind, content}` (F-011) → chunked on headings (F-010) → chunks stored and FTS5-indexed (M-002) → batch planned 15–25 with `batch_key` (F-010) → every prompt, retry suffix and log masked (F-008) → cases validated and written `UNBOUND` → loop until scenarios are exhausted or `max_batches` is reached → progress event (§3 line 128).
Alternate: `chat_quick_case` is in the GĐ1 executable set and needs no parse or chunk step (`app/ingestion/intent_router.py:22`); a heading-less document yields one chunk with empty `section_path` (one-element branch at `app/ingestion/chunker.py:41`); a second mask pass on already-masked text is a no-op because no rule matches a placeholder (`mask` at `app/security/secret_masker.py:80`).
Error: a closed mode raises `ModeNotEnabledError` naming GĐ2/GĐ3 (`app/ingestion/intent_router.py:30-39`, Q-01); a format outside GĐ1 is refused, never passed through as `kind: "text"` (GĐ1 ships text/markdown only, `app/ingestion/parsers/__init__.py:3-4`); an empty document yields no chunk and no prompt (`app/ingestion/chunker.py:36-37`); a redelivered step replays its stored result instead of re-invoking the model (`app/agents/runtime.py:115-117`, D-04).

## Acceptance Index (ids only; criterion text lives in the feature briefs)
| Feature | Criteria | Unhappy-path edge (taxonomy) |
|---|---|---|
| F-008 | AC-1…AC-7 (Must) | AC-5 repeat/idempotency; AC-6 boundary (non-string scalar, container type); AC-4 closed-set boundary (no sixth token) |
| F-009 | AC-8…AC-11 (Must), AC-12 (Should) | AC-10 phase/permission refusal; AC-11 invalid input (unknown mode value) |
| F-010 | AC-13…AC-19 (Must) | AC-14 empty/degenerate input; AC-16 numeric boundary (0, 1, 25, 26, soft floor); AC-17/AC-18 determinism |
| F-011 | AC-20, AC-21, AC-22, AC-24 (Must), AC-23 (Should) | AC-22 unsupported input (out-of-scope refusal); AC-21 shape boundary (exactly two keys) |

## Cross-Feature Business Rules & NFRs
- BR-1: every outbound string — prompt, chunk, accessibility tree, error log, retry suffix — is masked before an LLM call; there is no unmasked call path (§7.1 line 403; §11 line 526).
- BR-2: the placeholder vocabulary is closed at five named tokens; a match maps to one of them and no sixth is emitted (§7.1 line 404).
- BR-3: exactly two modes are executable in GĐ1; widening the set is a phase decision, never a call-site override (§13 Q-01).
- BR-4: a batch never exceeds 25 cases, 15 is a soft floor, and the plan sums exactly to the requested count (§3 line 123).
- BR-5: `batch_key` / `step_key` are deterministic sha256 over their documented component strings; identical inputs replay, never duplicate (§13 D-04).
- BR-6: every parser returns exactly `{kind, content}`, and `source_type` stays the closed §4.1 enum (§4.1 line 169; `parsers/__init__.py:3-4`).
- BR-7: no AutoGen (D-02/Q-02/ADR-007) and no code copied from `knowledges/` (D-10/Q-09).
- NFR-1 Security / zero-leak: 0 raw secret fragments in any adapter-bound string, verified with API key, password and connection-string samples (§7.1; §12 line 557).
- NFR-2 Reliability / resumability: identical `(doc_id, batch_index, content_prefix)` yields byte-identical `batch_key` on every recomputation (64 lowercase hex, D-04).
- NFR-3 Performance / output integrity: ≤25 cases per call so generated JSON is not truncated (§3 line 123; §7.2 line 415).
- NFR-4 Reliability / coverage: a document generating over 40 cases persists every case exactly once (§12 line 556).
- NFR-5 Maintainability / contract stability: adding a parser or opening a mode changes no downstream contract and needs no consumer edit (§3 line 112; §13 Q-01).

## Constraints & Data/Permission Boundaries
- Public contracts consumed by M-004 (depends-on M-003; frozen by this spec):
  - `mask(text: str) -> str`; `mask_value(obj) -> Any` (dict / list / tuple recursed, secret-named keys masked whole); constants `API_KEY, JWT, PASSWORD, CONN_STR, PRIVATE_KEY` and `PLACEHOLDERS` (names in `secret_masker.py:23-27`).
  - `IntentMode` — `chat_quick_case`, `doc_ingest_and_generate`, `sync_and_automate`, `execute_and_heal`; `route(mode: IntentMode | str) -> IntentMode`; `ModeNotEnabledError.mode`.
  - `Chunk(section_path, content, token_estimate)`; `chunk_markdown(text) -> list[Chunk]`; `estimate_tokens(text) -> int`.
  - `plan_batches(n, min=15, max=25) -> list[int]`; `batch_key(doc_id, batch_index, content_prefix="") -> str`; `step_key(batch_key_value, step_index, step_name="") -> str`.
  - `parse_text(text) -> dict`, `parse_markdown(text) -> dict` — envelope exactly `{kind, content}`.
- Data: M-003 owns no table and writes no state; chunks land in `document_chunks` (M-002 F-006) carrying `doc_id`, `section_path`, `content`, `token_estimate`, `fts5_rowid` (§3 line 119); no raw secret reaches any persisted or logged string.
- Permission: single local user, no auth/RBAC (§13 Q-04); the executable mode set is a spec decision (§13 Q-01), not a runtime flag.
- One-way door: `intent_router.py:45` — `if resolved not in _ENABLED_IN_GD1:` is the only gate that keeps GĐ2/GĐ3 pipelines out of GĐ1.

## Open Decisions
- Parser refusal site for AC-22: §3 names the formats but not where an unsupported one is rejected. Default taken: the GĐ1 parser set exposes only `parse_text`/`parse_markdown`, so the caller refuses any other `source_type` before dispatch. Owner: engineering-solution-designer (M-004 ingestion step).
- `token_estimate`: the 4-characters-per-token heuristic stands until D-05 budget control needs a real tokenizer (`chunker.py:19-26` records the upgrade path). Owner: engineering-solution-designer (M-004).
- `max_batches` default value: §3 line 128 requires the stop test but sets no number. Default taken: caller-supplied, no default inside `plan_batches`. Owner: engineering-solution-designer (M-004).
- Secret-named key list inside `mask_value` (`password`, `passwd`, `pwd`, `secret`, `token`, `api_key`, `access_token`) is code-derived; §7.1 only enumerates the textual `key=value` forms. Owner: security-design pass.
- Batch progress event: §3 line 128 says "phát event tiến độ qua WebSocket" without naming it; §10.1 `sop.updated` carries `current_batch / total_batches`, so that is the event. Owner: engineering-solution-designer (M-007 consumer).
