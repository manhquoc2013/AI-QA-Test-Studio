---
id: F-081
name: Project Memory
slug: project-memory
module-id: M-023
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:13Z
last-updated: 2026-12-21T08:38:54Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/memory/
  - services/agent-orchestrator/app/api/memory_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_project_memory.py
  - services/agent-orchestrator/tests/test/test_memory_migration_v9.py
  - services/agent-orchestrator/tests/test/test_memory_zero_leak.py
---

# Feature: Project Memory

## Description

F-081 hiện thực phần "bộ nhớ dự án" của M-023: package mới `app/memory/` (store, recall, settings keys, errors), router HTTP loopback `app/api/memory_router.py` (tên file do designer chốt — OD-4), settings `memory.*`, và **một bước migration `v8→v9`** cho `project_memories` + `project_memories_fts` (quyết định BA OD-1; DDL chính xác do `engineering-solution-designer` chốt).

- **Kho:** `project_memories` + chỉ mục FTS5 `project_memories_fts` (tiếng Việt: `unicode61 remove_diacritics 2`).
- **Kind đóng:** `fact | convention | flaky | timing | selector | decision`; `confidence` 1..10 (mặc định 5); provenance `source_kind`/`source_id`/`provenance_json`; TTL `expires_at`; vòng đời `status` `active|superseded|expired` + `superseded_by`; `use_count`/`last_used_at`.
- **Dedupe:** sha256 `fingerprint`, active-unique theo `(project_id, fingerprint)` (`ux_pm_active ... WHERE status = 'active'`).
- **Recall nội bộ:** `recall(project_id, query, max_tokens)` có trần token (`memory.recall_max_tokens`, mặc định `800`) và top-k (`memory.recall_top_k`, mặc định `5`).
- **API:** `GET/POST /projects/{id}/memories` (`?kind=&q=`), `DELETE /memories/{mid}`, `POST /memories/{mid}/feedback`.
- **Opt-in:** `memory.enabled` mặc định `false`; tắt ⇒ lỗi typed `MEMORY_DISABLED` (403), 0 row; không dùng ML/vector DB; không đổi M-017 hay mặc định F-080 (`context_compression.mode=off`).

## Business Intent

Mỗi phiên agent QA phát hiện lại cùng những sự thật bền của dự án (convention, test flaky, timing chờ, selector ổn định, quyết định đã chốt) vì không có chỗ lưu giữa các run. F-081 cho dự án một bộ nhớ cục bộ ngay trong SQLite sẵn có: nội dung có nguồn gốc (provenance), chống trùng bằng SHA-256, có vòng đời (TTL, supersede giữ lịch sử) và gọi lại theo truy vấn với trần token để không đẩy prompt vượt ngân sách. Mặc định tắt để không đổi hành vi hiện có cho tới khi người dùng opt-in; cô lập theo project; zero-leak secret theo ADR-006.

## Flow Summary

1. **Ghi — `POST /projects/{id}/memories`:** token loopback (`_require_settings_token`) → `memory.enabled` (tắt ⇒ 403 `MEMORY_DISABLED`, 0 row) → project tồn tại (404 `NOT_FOUND`) → validate body (`kind` ∈ 6, `content` không rỗng, `confidence` 1..10, `expires_at` ISO-8601 UTC, `source_kind` mặc định `manual`, `source_id`, `provenance` object, `supersedes` tuỳ chọn) → mask content + provenance qua `SecretMasker` → `fingerprint` = sha256 hex của content đã mask (trim đầu/cuối) → trùng row `active` cùng `(project_id, fingerprint)` ⇒ trả row cũ (200, không tạo row/FTS mới); ngược lại insert row `active` + doc FTS (201) → nếu có `supersedes`: row cũ cùng project chuyển `status='superseded'`, `superseded_by=<new id>`, giữ row.
2. **Đọc — `GET /projects/{id}/memories?kind=&q=`:** auth → enabled → project (404) → sweep hết hạn → trả các row của đúng project (mọi `status`, kèm `status`/`provenance_json`/`confidence`/`expires_at`/`use_count`/`last_used_at`), lọc `kind`, lọc `q` qua FTS5 (query được quote an toàn; `q` sai cú pháp ⇒ 422, không 500).
3. **Recall nội bộ — `recall(project_id, query, max_tokens=None)`:** disabled ⇒ trả `[]`, không đọc DB; sweep; FTS trên row `active`, chưa hết hạn, đúng project; thứ tự relevance → `confidence` DESC → `updated_at` DESC; cắt theo `memory.recall_top_k` và trần token hiệu lực `min(max_tokens, memory.recall_max_tokens)`; chỉ nhận nguyên mục (không cắt dở content).
4. **Xoá — `DELETE /memories/{mid}`:** auth → enabled → 404 nếu không có → xoá row + doc FTS (gọi lại ⇒ 404).
5. **Feedback — `POST /memories/{mid}/feedback`:** auth → enabled → 404 nếu không có → body `{"helpful": true|false}` → `helpful=true`: `confidence`+1 (kẹp ≤10), `use_count`+1, `last_used_at`=now; `helpful=false`: `confidence`−1 (kẹp ≥1), `use_count` giữ nguyên; trả row đã cập nhật (chốt BA OD-2: payload `{"helpful": bool}`, ±1 `confidence` kẹp 1..10; product owner có thể lật).
6. **Sweep:** row `active` có `expires_at <= now` → `status='expired'` (giữ row); chạy lười trước list/recall; hàm sweep gọi được trực tiếp trong test.
7. **Migrate:** `migrate()` chạy bước 9 từ DB fresh (v1..v9) hoặc fixture `user_version=8`. Mặc định BA OD-2: không có TTL theo kind; `expires_at` NULL = không hết hạn; product owner có thể lật.
8. **Luồng phụ:** ghi trùng ⇒ trả row cũ; project khác cùng nội dung ⇒ row riêng; row `expired`/`superseded` không vào recall; `supersedes` trỏ id không tồn tại/khác project ⇒ 404 `NOT_FOUND`, trỏ row không `active` ⇒ 409 `CONFLICT`; sau khi row cũ bị supersede, POST lại nội dung cũ tạo row `active` mới (không bị `ux_pm_active` chặn).
9. **Luồng lỗi:** 401 thiếu token (trước khi đọc body); 403 `MEMORY_DISABLED`; 404 `NOT_FOUND`; 409 `CONFLICT`; 422 `INVALID_ARGS`; 413 `PAYLOAD_TOO_LARGE`; mọi lỗi để lại 0 row thay đổi.

## Acceptance Criteria

- F-081-AC-1 (Must): Given `memory.enabled=true` và project P chưa có row active với nội dung X, when POST `{"kind":"fact","content":X}` hai lần vào `/projects/P/memories`, then lần 1 trả 201 tạo đúng 1 row `active` + 1 doc FTS, lần 2 trả 200 cùng `id` và không thêm row/FTS (tổng row active của P cho fingerprint đó = 1); when cùng nội dung X được POST vào project Q, then Q có row active riêng và GET/recall của P không trả row của Q (và ngược lại). [nguồn: "dedupe sha256 active unique"; "ghi trùng 2 lần → 1 row active; 2 project không thấy nhau"] [derived: 200 idempotent trả row cũ khi trùng — nguồn chỉ nói "1 row active"]
- F-081-AC-2 (Must): Given `memory.enabled=true` và project P tồn tại, when POST lần lượt với `kind` ∈ {`fact`,`convention`,`flaky`,`timing`,`selector`,`decision`}, then cả 6 được lưu 201 với `kind` đúng; when `kind` thiếu hoặc ngoài tập (ví dụ `note`), then 422 `INVALID_ARGS` và 0 row được tạo. [nguồn: "kind `fact|convention|flaky|timing|selector|decision`"; "kind TEXT NOT NULL CHECK(kind IN ('fact','convention','flaky','timing','selector','decision'))"]
- F-081-AC-3 (Must): Given row active M của project P với `expires_at` đã qua, when sweep chạy (hoặc GET list / recall được gọi), then M chuyển `status='expired'` nhưng row vẫn còn trong `project_memories`, M không xuất hiện trong `recall(P, ...)`; row active có `expires_at` NULL hoặc ở tương lai vẫn `active` và vẫn được recall. [nguồn: "quá `expires_at` bị loại khỏi recall sau sweep"; "TTL"] [derived: trạng thái `expired` + giữ row theo DDL `status ... CHECK(status IN ('active','superseded','expired'))`]
- F-081-AC-4 (Must): Given row active M1 của project P, when POST M2 vào `/projects/P/memories` với `supersedes=M1.id`, then M1 vẫn tồn tại với `status='superseded'`, `superseded_by=M2.id`, M2 `status='active'`, và `recall(P, ...)` trả M2 chứ không trả M1; when `supersedes` trỏ id không tồn tại/khác project → 404 `NOT_FOUND`, trỏ row không `active` → 409 `CONFLICT` (0 row đổi); when POST lại nội dung M1 sau khi M1 đã superseded, then tạo row active mới (không bị `ux_pm_active` chặn). [nguồn: "supersede giữ row cũ"; "CREATE UNIQUE INDEX ux_pm_active ON project_memories(project_id, fingerprint) WHERE status = 'active';"] [derived: trường `supersedes` trong POST body + mã 404/409 — nguồn không nêu API supersede riêng]
- F-081-AC-5 (Must): Given `memory.enabled=true`, when POST memory có `content`/`provenance` chứa secret thuộc 5 lớp placeholder chuẩn của ADR-006 (tiền tố `[REDACTED_` ghép tên lớp `API_KEY`, `JWT`, `PASSWORD`, `CONN_STR`, `PRIVATE_KEY`, đóng bằng `]`), then row lưu `content`, `provenance_json` và doc FTS chỉ chứa placeholder tương ứng, response API chỉ chứa placeholder, và leak-scan chuỗi raw secret trên `project_memories`, `project_memories_fts` và response cho kết quả 0. [nguồn: "pattern secret lưu thành placeholder, raw không có trong DB"] [derived: áp dụng cho cả `provenance_json` và response — ADR-006 zero-leak outbound]
- F-081-AC-6 (Must): Given `create_app()` mặc định (không truyền `settings_keys`), then `DEFAULT_SETTING_KEYS=()` nên không có key memory và mọi route memory trả 403 `MEMORY_DISABLED`, 0 row; when `create_app(settings_keys=SHIPPED_SETTING_KEYS)` (đã gồm `MEMORY_SETTING_KEYS`), then `GET /settings/schema` có `memory.enabled` (bool, default `false`, `secret=false`), `memory.recall_top_k` (int, default `5`), `memory.recall_max_tokens` (int, default `800`, ≥1); cho tới khi `PUT /settings` đặt `memory.enabled=true`, mọi route `/projects/{id}/memories`, `DELETE /memories/{mid}`, `POST /memories/{mid}/feedback` trả 403 `MEMORY_DISABLED` và `recall(...)` trả `[]` mà không đọc DB; sau khi bật, request kế tiếp thành công. [nguồn: "| `memory.enabled` | bool | `false` | opt-in |"; "| `memory.recall_top_k` | int | `5` | |"; "| `memory.recall_max_tokens` | int | `800` | trần inject |"; "thiếu opt-in trả lỗi typed"] [derived: 403 `MEMORY_DISABLED` theo quy ước sibling `TARGET_DISABLED`/`SCAN_DISABLED`; tham số `create_app(settings_keys=...)`]
- F-081-AC-7 (Must): Given `memory.enabled=true` và project P tồn tại, when `POST /projects/P/memories` với `{"kind":"selector","content":"nút Login","source_kind":"run","source_id":"R-1","provenance":{"run_id":"R-1"},"confidence":7,"expires_at":"2099-01-01T00:00:00Z"}`, then 201 trả row đủ trường (id, project_id, kind, content, fingerprint 64 hex sha256, confidence=7, source_kind, source_id, provenance_json, status='active', created_at, updated_at, expires_at, use_count=0, last_used_at=null; `source_kind` mặc định `manual` khi thiếu); `GET /projects/P/memories?kind=selector&q=<term>` trả đúng row của P đã lọc; `DELETE /memories/{mid}` gỡ row và doc FTS (GET/recall không còn thấy; gọi lại 404); thiếu token → 401; project/memory không tồn tại → 404; body sai → 422; body vượt trần → 413; mọi lỗi 0 row đổi. Route là API-only (mount trong `create_app` sau `_require_settings_token`), không có màn hình UI nên không có criterion điều hướng [derived]. [nguồn: "Memory: `GET/POST /projects/{id}/memories` (`?kind=&q=`); `DELETE /memories/{mid}`; `POST /memories/{mid}/feedback`; nội bộ `recall(project_id, query, max_tokens)`."; "provenance"] [derived: 401/404/422/413 theo quy ước router hiện có]
- F-081-AC-8 (Must): Given `memory.enabled=true`, project P có nhiều hơn K row active khớp truy vấn, `memory.recall_top_k=K`, `memory.recall_max_tokens=T`, when `recall(P, query)` (hoặc `recall(P, query, max_tokens=M)`), then chỉ trả row của P `active` và chưa hết hạn, tối đa `K` mục, mỗi mục nguyên văn content, tổng token ước lượng ≤ trần hiệu lực (`T`, hoặc `min(M, T)`), mục nào làm vượt trần bị loại toàn bộ, kết quả tất định theo thứ tự relevance → `confidence` DESC → `updated_at` DESC; query không khớp/không có row ⇒ `[]`; khi `memory.enabled=false` ⇒ `[]` và 0 DB read. [nguồn: "recall có trần token"; "nội bộ `recall(project_id, query, max_tokens)`"; "| `memory.recall_top_k` | int | `5` | |"; "| `memory.recall_max_tokens` | int | `800` | trần inject |"] [derived: trần hiệu lực = `min(M, T)`, thứ tự xếp hạng và loại cả mục — BA OD-3, designer chốt]
- F-081-AC-9 (Must): Given row memory M đang `active` và `memory.enabled=true`, when `POST /memories/{M.id}/feedback` với `{"helpful": true}`, then 200 trả row với `confidence`+1 (kẹp ≤10), `use_count`+1, `last_used_at` khác null; with `{"helpful": false}`, then `confidence`−1 (kẹp ≥1) và `use_count` không đổi; row có `confidence` cao hơn xếp trước trong `recall` khi cùng relevance; mid không tồn tại → 404; payload thiếu/sai kiểu → 422; tắt opt-in → 403 `MEMORY_DISABLED`; mọi lỗi 0 row đổi. [nguồn: "`POST /memories/{mid}/feedback`"; "confidence INTEGER NOT NULL DEFAULT 5 CHECK(confidence BETWEEN 1 AND 10)"] [derived: ngữ nghĩa payload `{"helpful": bool}` và ±1 confidence là chốt BA OD-2; product owner có thể lật]
- F-081-AC-10 (Must): Given một DB fresh và một fixture DB ở `user_version=8` (có `project_memories` 9 cột v7 + `project_memories_fts` tokenize `unicode61`, kèm row v7), when `migrate()` chạy, then `SCHEMA_VERSION=9`, cả hai hội tụ cùng schema: `project_memories` có thêm `status` (default `'active'`, CHECK active/superseded/expired), `superseded_by`, `expires_at`, `confidence` (default 5, CHECK 1..10), `source_id`, `use_count` (default 0), `last_used_at`; có `ux_pm_active` UNIQUE PARTIAL trên `(project_id, fingerprint) WHERE status='active'` và `ix_pm_scope` trên `(project_id, status, kind)`; `project_memories_fts` tokenize `unicode61 remove_diacritics 2` (query không dấu khớp nội dung tiếng Việt có dấu); row v7 cũ còn nguyên với `status='active'`, `confidence=5`, `use_count=0`; INSERT 9 cột kiểu v7 vẫn chạy; chạy `migrate()` lần nữa là no-op; bước 9 lỗi giữa chừng rollback toàn bộ (user_version vẫn 8); xoá project cascade xoá memory của project đó. [nguồn: DDL phụ lục §E ("CREATE UNIQUE INDEX ux_pm_active ON project_memories(project_id, fingerprint) WHERE status = 'active';", "CREATE INDEX ix_pm_scope ON project_memories(project_id, status, kind);", "tokenize='unicode61 remove_diacritics 2'"); "migration `v6→v7` idempotent + `ON DELETE CASCADE`"] [derived: bước 9 `v8→v9` là quyết định BA OD-1 — phụ lục P7 giả định v7 đã đủ cột nhưng `migrations.py` hiện chỉ có 9 cột]
- F-081-AC-11 (Must): Given bản release hiện có của M-023 (F-080) và M-017, when F-081 ship, then `context_compression.mode` vẫn mặc định `off`, `SHIPPED_SETTING_KEYS` chứa cả `CONTEXT_COMPRESSION_SETTING_KEYS` lẫn `MEMORY_SETTING_KEYS`, `create_app()` không truyền keys vẫn boot được, oracle F-080 (`test_context_compression.py`, `test_compression_zero_leak.py`) và bộ test M-017 không đổi và xanh, không thêm dependency runtime ML/vector DB vào `pyproject.toml` và không có bảng/chỉ mục vector. [nguồn: "F-080 defaults (context_compression.mode=off, memory.enabled=false) and M-017 unchanged"; "Không dùng ML/vector DB, không đổi M-017; opt-in memory.enabled=false và context_compression.mode=off mặc định."; "**Không thêm phụ thuộc runtime mới**: stdlib Python + SQLite (WAL/FTS5)"]

## In Scope

- Package mới `app/memory/` (store, recall, settings keys, errors) + router `app/api/memory_router.py` (tên do designer chốt OD-6) mount sau `_require_settings_token`.
- Settings `memory.enabled` (bool, default `false`), `memory.recall_top_k` (int, default `5`), `memory.recall_max_tokens` (int, default `800`) — tuple `MEMORY_SETTING_KEYS`, gộp vào `SHIPPED_SETTING_KEYS`; `DEFAULT_SETTING_KEYS` giữ `()`.
- API `GET/POST /projects/{id}/memories` (`?kind=&q=`), `DELETE /memories/{mid}`, `POST /memories/{mid}/feedback`; hàm nội bộ `recall(project_id, query, max_tokens=None)`.
- Một bước migration `v8→v9` cho `project_memories` + `project_memories_fts` + index (DDL chi tiết do designer chốt).
- Dedupe sha256 active-unique, TTL + sweep, supersede giữ row cũ, provenance round-trip, mask secret trước khi lưu/FTS/trả response.

## Out of Scope

- Không ML/embedding/vector DB (kể cả sqlite-vec), không reranker, không tóm tắt bằng LLM.
- Không nối `recall` vào prompt/`AgentRuntime` hay `context_compression` trong F-081 [chốt BA OD-3: không nối recall vào AgentRuntime trong F-081; product owner có thể lật]; không đổi thứ tự mask → nén → budget (ADR-020).
- Không đổi hành vi/mặc định F-080 (`context_compression.mode=off`) và M-017 (reasoning, charge gate); không sửa feature brief F-080.
- Không UI desktop cho memory, không route ngoài token loopback/public API, không đồng bộ nhiều máy.
- Không sửa các bước ladder v1..v8 đã ship; bước v9 chỉ chứa thay đổi của F-081, không land bảng module khác.
- Không copy mã từ `knowledges/` (D-10).

## Roles + Permissions

| Actor | Permission |
|---|---|
| Caller HTTP loopback (desktop/shell, token `_require_settings_token`) | Gọi 4 route memory khi `memory.enabled=true`; thiếu token → 401 trước khi đọc body; chỉ đọc/ghi dữ liệu project đích và row theo `mid`. |
| Operator settings (`PUT /settings`) | Bật/tắt `memory.enabled`, chỉnh `memory.recall_top_k`, `memory.recall_max_tokens` theo scope global→project; cả 3 key non-secret. |
| Caller nội bộ (`app/memory` `recall(...)`) | Đọc row `active`, chưa hết hạn của đúng project khi enabled; trả `[]` khi tắt. |
| `migrate()` (owner ladder) | Chỉ thêm bước 9 idempotent; không sửa bước cũ. |
| Memory rows | Cô lập theo `project_id`; FK `ON DELETE CASCADE` theo project; không có quyền cross-project. |

## Entities

| Entity | Trường | Ghi chú |
|---|---|---|
| `project_memories` | `id TEXT PK`; `project_id TEXT NOT NULL FK→projects(id) ON DELETE CASCADE`; `kind TEXT NOT NULL CHECK(kind IN ('fact','convention','flaky','timing','selector','decision'))`; `content TEXT NOT NULL`; `fingerprint TEXT NOT NULL` (sha256 hex content đã mask); `confidence INTEGER NOT NULL DEFAULT 5 CHECK(confidence BETWEEN 1 AND 10)`; `source_kind TEXT NOT NULL` (default `'manual'` khi POST thiếu); `source_id TEXT`; `provenance_json TEXT NOT NULL` (object JSON đã mask, default `'{}'`); `status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','superseded','expired'))`; `superseded_by TEXT REFERENCES project_memories(id)`; `created_at TEXT NOT NULL`; `updated_at TEXT NOT NULL`; `last_used_at TEXT`; `use_count INTEGER NOT NULL DEFAULT 0`; `expires_at TEXT` (ISO-8601 UTC; NULL = không hết hạn) | 9 cột đầu có trong v7; 7 cột sau `updated_at` chưa có ⇒ bước v9 (OD-1). Mặc định BA: `provenance_json` là object JSON tuỳ ý đã mask, mặc định `{}`; designer chốt. |
| Index | `ux_pm_active` UNIQUE `(project_id, fingerprint) WHERE status='active'`; `ix_pm_scope` `(project_id, status, kind)` | phụ lục §E |
| `project_memories_fts` | `memory_id UNINDEXED, project_id UNINDEXED, content`, `tokenize='unicode61 remove_diacritics 2'` | đồng bộ với row `project_memories`; DELETE gỡ doc FTS; tokenizer hiện tại của v7 là `unicode61` (thiếu `remove_diacritics 2`) |
| Settings keys | `memory.enabled` bool=false; `memory.recall_top_k` int=5; `memory.recall_max_tokens` int=800 | non-secret, mọi scope |
| State machine `status` | `active → superseded` (POST `supersedes` trỏ tới nó), `active → expired` (sweep khi `expires_at <= now`); `superseded`/`expired` là trạng thái cuối; mọi trạng thái → deleted qua DELETE cứng | supersede/expire giữ row, DELETE bỏ row |

## Business Rules

| ID | Quy tắc | Nguồn |
|---|---|---|
| BR-1 | Opt-in: `memory.enabled` mặc định `false`, non-secret; tắt/không đăng ký ⇒ mọi route memory 403 `MEMORY_DISABLED` + 0 row, `recall` trả `[]` không đọc DB; bật qua settings API. | Phụ lục P7 §A/§F; kế hoạch P7 §6.5 |
| BR-2 | `kind` thuộc đúng 6 giá trị đóng; thiếu/ngoài tập ⇒ 422 `INVALID_ARGS`, 0 row. | Seed brief; phụ lục §E |
| BR-3 | `fingerprint` = sha256 hex (64 ký tự thường) của content sau `SecretMasker` + trim đầu/cuối; dedupe active-unique theo `(project_id, fingerprint)`; trùng active ⇒ trả row cũ 200, 0 row/FTS mới; row không `active` cùng fingerprint không chặn row active mới. Chuẩn hoá mặc định BA OD-3: chỉ trim đầu/cuối, giữ nguyên hoa/thường và khoảng trắng bên trong; designer chốt. | Module brief; phụ lục §D/§E |
| BR-4 | `content` và `provenance_json` đi qua `SecretMasker` trước khi tính fingerprint/lưu/FTS/trả response; placeholder chuẩn `[REDACTED_*]` cho 5 lớp `API_KEY`, `JWT`, `PASSWORD`, `CONN_STR`, `PRIVATE_KEY` (KB-006/ADR-006); 0 raw secret trong DB/FTS/response. | Phụ lục §D; KB-006/ADR-006 |
| BR-5 | Vòng đời: chỉ row `active` và chưa hết hạn vào `recall`; sweep biến row `active` quá `expires_at` thành `expired` (giữ row); supersede giữ row cũ với `superseded_by` = id mới; GET list trả mọi `status` của project; `expires_at` NULL = không hết hạn; mặc định BA OD-2: không có TTL mặc định theo kind; designer chốt. | Phụ lục §D/§E; BA OD-2 |
| BR-6 | Provenance: `source_kind` mặc định `'manual'`, `source_id` tuỳ chọn, `provenance_json` lưu nguyên object JSON (đã mask, mặc định `{}`), round-trip qua POST/GET. | Seed brief; phụ lục §E |
| BR-7 | Recall: thứ tự relevance FTS → `confidence` DESC → `updated_at` DESC; tối đa `memory.recall_top_k` (5); trần token hiệu lực `min(max_tokens truyền vào, memory.recall_max_tokens)` (mặc định 800); mục vượt trần bị loại nguyên mục; query rỗng/không khớp ⇒ `[]`; recall không ghi DB; thứ tự trên là mặc định BA OD-3, designer chốt. | Phụ lục §F; BA OD-3 |
| BR-8 | Feedback `{"helpful": bool}`: `true` ⇒ `confidence`+1 (≤10), `use_count`+1, `last_used_at`=now; `false` ⇒ `confidence`−1 (≥1), `use_count` giữ nguyên; trả row cập nhật; lỗi payload 422, mid thiếu 404; hợp đồng trên là mặc định BA OD-2, product owner/designer chốt. | Phụ lục §F; DDL §E; BA OD-2 |
| BR-9 | `DELETE /memories/{mid}` gỡ row + doc FTS; id không tồn tại ⇒ 404; gọi lại ⇒ 404. | Phụ lục §F; BA OD-4 |
| BR-10 | Migration: một bước `v8→v9` additive, `SCHEMA_VERSION=9`, giữ 9 cột v7 + default để INSERT 9 cột cũ còn chạy; `ux_pm_active`, `ix_pm_scope`; FTS `unicode61 remove_diacritics 2`; `ON DELETE CASCADE`; không sửa bước 1..8; chạy lại `migrate()` = no-op; bước 9 rollback nguyên khối khi lỗi. | Phụ lục §E/§G; `migrations.py`; BA OD-1 |
| BR-11 | Không ML/vector DB, không thêm dependency runtime; không đổi F-080 defaults (`context_compression.mode=off`) hay M-017; `SHIPPED_SETTING_KEYS` thêm `MEMORY_SETTING_KEYS`, `DEFAULT_SETTING_KEYS=()`. | Module brief; kế hoạch P7 §3/§6; phụ lục §A |

## Testing Strategy

Oracle đề xuất (pytest, cwd `services/agent-orchestrator`, SQLite tạm, không mạng; chạy qua `python -m pytest tests/test/test_project_memory.py tests/test/test_memory_zero_leak.py tests/test/test_memory_migration_v9.py -q`):

- `services/agent-orchestrator/tests/test/test_project_memory.py` — AC-1, AC-2, AC-3, AC-4, AC-6, AC-7, AC-8, AC-9, AC-11: store + API qua FastAPI `TestClient` với `create_app(settings_keys=SHIPPED_SETTING_KEYS)` + token loopback, `recall` gọi trực tiếp; negative control `memory.enabled=false` (403 `MEMORY_DISABLED`, 0 row, recall `[]`).
- `services/agent-orchestrator/tests/test/test_memory_zero_leak.py` — AC-5: leak-scan 5 lớp secret trên bảng `project_memories`, `project_memories_fts`, file DB và payload response (đếm placeholder, grep 0 chuỗi raw).
- `services/agent-orchestrator/tests/test/test_memory_migration_v9.py` — AC-10: fresh DB và fixture `user_version=8` hội tụ v9, idempotent, rollback bước 9, `ON DELETE CASCADE`, INSERT 9 cột kiểu v7 còn hợp lệ, FTS `unicode61 remove_diacritics 2` tìm tiếng Việt không dấu.
- Regression/gates: `python -m pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q` (F-080 xanh, không sửa); `python -m ruff check app tests`; `python scripts/check_layers.py`; `test_memory_*` không import ngoài stdlib + pytest.
- Lưu ý head-pin (OD-1): 12 file test hiện pin `SCHEMA_VERSION == 8` (`test_target_adapter_core.py`, `test_agent_profiles.py`, `test_active_scan_adapter.py`, `test_mcp_policy.py`, `test_migration_ladder_projects.py`, `test_prompt_templates.py`, `test_scan_scope_opt_in.py`, `test_storage_indexes.py`, `test_target_mobile_evidence.py`, `test_usage_migration_v8.py`, `test_vision_grounding_guard.py`, `test_vision_policy_budget.py`; `test_scan_scope_opt_in.py` còn pin `_LADDER.keys() == [1..8]`, `test_storage_indexes.py` pin blob sha1 của `migrations.py`) — bước v9 buộc dời các pin này 8→9 (PM/designer điều phối work order).
- Không có test UI/Rust nào cho F-081 (API-only).
