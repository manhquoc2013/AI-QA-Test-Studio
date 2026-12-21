---
module: M-023
stage: engineering-business-analyst
verdict: Pass
scope: F-081 Project Memory (P7.2) — baseline F-080 (P7.1) giữ nguyên, không đổi mã AC
source: docs/modules/M-023-context-memory/module-brief.md (Purpose); docs/intel/_intake/TRI-1797842119343-1d7b.json; _features/F-081-project-memory/feature-brief.md; kế hoạch P7 §3/§4/§6 + phụ lục P7 §A/§D/§E/§F/§G (reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md, phu-luc-P7-dang-ky-module-feature.md); services/agent-orchestrator/app/storage/migrations.py (SCHEMA_VERSION=8); .archive/2026-12-21T08-38-54Z/ba/00-lean-spec.md (baseline F-080)
---

# Lean Spec — M-023 Context Compression & Project Memory (lượt F-081)

Lượt P7.2 chỉ thêm F-081 Project Memory; F-080 (P7.1) đã release giữ nguyên làm ngữ cảnh, AC và hành vi mặc định không đổi.

## Phạm vi & Non-goals
- **Trong phạm vi (F-081):** `app/memory/` mới (store, recall, settings, errors), router loopback `GET/POST /projects/{id}/memories` (`?kind=&q=`), `DELETE /memories/{mid}`, `POST /memories/{mid}/feedback`, `recall(project_id, query, max_tokens)` nội bộ; settings `memory.enabled=false` / `memory.recall_top_k=5` / `memory.recall_max_tokens=800`; một bước migration `v8→v9` (OD-1).
- **Non-goals:** không ML/embedding/vector DB; không đổi M-017 hay mặc định F-080 (`context_compression.mode=off`); không nối recall vào prompt `AgentRuntime` [giả định OD-3]; không UI desktop; không sửa bảng/feature F-080; không chạm IPC Rust; không copy `knowledges/` (D-10).
- **Giá trị người dùng:** bộ nhớ dự án bền theo project (`fact|convention|flaky|timing|selector|decision`) có provenance, chống trùng sha256, TTL/supersede, recall có trần token; mặc định tắt.

## Actors & Flows
- **Actors:** caller HTTP loopback (token `_require_settings_token`); operator settings (`PUT /settings`); caller nội bộ `recall(...)`; `migrate()` của ladder schema.
- **Main — ghi (POST):** auth → `memory.enabled` (tắt ⇒ 403 `MEMORY_DISABLED`, 0 row) → project (404) → validate (`kind` ∈ 6, `content` ≠ rỗng, `confidence` 1..10, `expires_at` ISO-8601 UTC, `source_kind` mặc định `manual`, `source_id`, `provenance` object, `supersedes`) → mask content + provenance (`SecretMasker`) → `fingerprint` = sha256 hex content đã mask (trim) → trùng active `(project_id, fingerprint)` ⇒ trả row cũ 200; còn lại insert row active + doc FTS 201; `supersedes` ⇒ row cũ `status='superseded'`, `superseded_by`=id mới, giữ row.
- **Main — đọc/xoá/feedback:** GET trả mọi `status` của đúng project sau sweep, lọc `?kind=&q=` (FTS quote an toàn; `q` sai ⇒ 422); DELETE gỡ row + doc FTS (gọi lại 404); feedback `{"helpful": bool}`: `confidence` ±1 (kẹp 1..10), helpful ⇒ `use_count`+1 + `last_used_at`=now [giả định OD-2].
- **Main — recall nội bộ:** disabled ⇒ `[]`, 0 DB read; sweep; FTS row `active`, chưa hết hạn, đúng project; thứ tự relevance → `confidence` DESC → `updated_at` DESC; cắt theo `memory.recall_top_k` và trần token `min(max_tokens, memory.recall_max_tokens)`; chỉ nhận nguyên mục.
- **Alternate:** ghi trùng ⇒ row cũ; project khác cùng nội dung ⇒ row riêng; hết hạn ⇒ `expired` (giữ row); supersede ⇒ giữ row cũ; sweep chạy lười trước list/recall.
- **Error:** 401 thiếu token (trước khi đọc body); 403 `MEMORY_DISABLED`; 404 `NOT_FOUND` (project/memory/supersedes target); 409 `CONFLICT` (supersedes target không active); 422 `INVALID_ARGS`; 413 `PAYLOAD_TOO_LARGE`; mọi lỗi 0 row đổi.

## Acceptance Index

| Feature | AC (ưu tiên) | Cạnh taxonomy của AC unhappy-path |
|---|---|---|
| F-080 baseline (P7.1) | F-080-AC-1..AC-7 (không đổi; oracle `test_context_compression.py`, `test_compression_zero_leak.py` phải xanh) | giữ nguyên |
| F-081 Project Memory | F-081-AC-1..AC-11 (Must: 1–11) | AC-2 kind ngoài tập; AC-3 hết hạn; AC-4 supersedes thiếu/không active/trùng lại; AC-6 opt-in tắt; AC-7 401/404/413/422/delete lặp; AC-8 trần token loại cả mục; AC-9 payload sai/404; AC-10 v8→v9 idempotent + cascade; AC-11 mặc định F-080/M-017 |

## Cross-feature Business Rules & NFR

| ID | Loại | Quy tắc / Mục tiêu đo được | Nguồn |
|---|---|---|---|
| BR-1 | Rule | `memory.enabled` mặc định `false`, non-secret; tắt ⇒ 403 `MEMORY_DISABLED` + 0 row, recall `[]`; bật qua settings (global→project) | phụ lục P7 §A/§F; kế hoạch P7 §6.5 |
| BR-2 | Rule | `fingerprint` = sha256 hex content sau mask + trim; active-unique `(project_id, fingerprint)` (`ux_pm_active` WHERE `status='active'`); trùng ⇒ trả row cũ, 0 row mới | module brief; phụ lục §D/§E |
| BR-3 | Rule | `status` active/superseded/expired; chỉ active & chưa hết hạn vào recall; supersede giữ row cũ (`superseded_by`); sweep active quá `expires_at` → expired | phụ lục §D/§E |
| BR-4 | Rule | Content + provenance qua `SecretMasker` trước fingerprint/lưu/FTS/response; placeholder `[REDACTED_*]` (5 lớp); leak-scan 0 raw secret trên `project_memories`, `project_memories_fts`, file DB, response API | phụ lục §D/§G; KB-006/ADR-006 |
| NFR-1 | Reliability | fresh + fixture v8 hội tụ v9; chạy lại = no-op; bước 9 rollback nguyên khối; `ON DELETE CASCADE` theo project | phụ lục §G; ladder DR-4 |
| NFR-2 | Performance | recall ≤ `memory.recall_top_k` (5) mục, tổng token ≤ trần `min(max_tokens, memory.recall_max_tokens)` (mặc định 800); FTS5 `unicode61 remove_diacritics 2` tiếng Việt | phụ lục §E/§F |
| NFR-3 | Compatibility | `DEFAULT_SETTING_KEYS=()`; `SHIPPED_SETTING_KEYS` += `MEMORY_SETTING_KEYS`; `context_compression.mode=off`; không thêm dependency runtime | kế hoạch P7 §6; phụ lục §A; server.py |

## Constraints & Data/Permission Boundaries
- **Schema:** `SCHEMA_VERSION=8`; v7 chỉ có 9 cột `project_memories` + FTS `unicode61` ⇒ bước `v8→v9` thêm `status`, `superseded_by`, `expires_at`, `confidence`, `source_id`, `use_count`, `last_used_at`, `ux_pm_active`, `ix_pm_scope`, FTS `unicode61 remove_diacritics 2`; giữ 9 cột v7 + default để INSERT kiểu cũ còn chạy; không sửa bước v1..v8.
- **Phân quyền/dữ liệu:** mọi route sau `_require_settings_token` (401 trước khi đọc body); body đọc có trần (413), không Pydantic body model; cô lập theo `project_id`; `ON DELETE CASCADE`; phụ thuộc sẵn `SecretMasker` (M-003), settings store/registry (M-004), `projects` FK (M-002), `migrations` ladder (M-009/M-029).
- **Footprint dùng chung:** `app/api/server.py`, `app/settings/registry.py`, `app/storage/migrations.py` (+1 bước) và 12 file test pin head `SCHEMA_VERSION == 8` (gồm `test_storage_indexes.py` pin blob sha1 `migrations.py`; `test_scan_scope_opt_in.py` pin `_LADDER.keys() == [1..8]`) phải dời 8→9.

## Open Decisions

| ID | Vấn đề | Chốt của BA (mặc định) | Owner lật |
|---|---|---|---|
| OD-1 | Reuse bảng v7 sẵn có vs MỘT migration `v8→v9` | **MỘT bước `v8→v9`** (F-081 là module duy nhất chạm `migrations.py`; reuse v7-as-is thiếu `status`/`expires_at`/`superseded_by`/`confidence`/`ux_pm_active` nên không đạt TTL/supersede/dedupe); DDL chính xác (ADD COLUMN vs rebuild CHECK kind, rebuild FTS) do designer chốt | engineering-solution-designer (DDL); PM (footprint head-pin) |
| OD-2 | `feedback` + TTL mặc định | `{"helpful": bool}`: true ⇒ `confidence`+1 (≤10), `use_count`+1, `last_used_at`; false ⇒ `confidence`−1 (≥1); `expires_at` NULL = không hết hạn; sweep lười trước list/recall; không có TTL mặc định theo kind (BA default, product owner có thể lật) | product owner / designer |
| OD-3 | Recall nối `AgentRuntime`? thứ tự & chuẩn hoá fingerprint | Không nối trong F-081 (chỉ hàm nội bộ; recall không ghi `use_count`/`last_used_at`); thứ tự relevance FTS → `confidence` DESC → `updated_at` DESC; fingerprint = sha256(content masked, trim; giữ hoa/thường và khoảng trắng giữa — BA default, designer chốt) | product owner / designer |
| OD-4 | Mã lỗi đóng, tên router, scope GET list | `MEMORY_DISABLED` 403, `NOT_FOUND` 404, `CONFLICT` 409, `INVALID_ARGS` 422, `PAYLOAD_TOO_LARGE` 413; router `app/api/memory_router.py`; GET list trả mọi `status` của project | engineering-solution-designer |
