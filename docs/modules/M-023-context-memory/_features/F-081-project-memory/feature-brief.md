---
id: F-081
name: Project Memory
slug: project-memory
module-id: M-023
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:13Z
last-updated: 2026-12-19T02:51:19Z
locked-fields: []
version: 1
consumed_by_modules: []
---
# Feature: Project Memory

## Description

F-081 Project Memory là bộ nhớ dự án bền trong SQLite + FTS5 theo module-brief M-023 Purpose: kind `fact|convention|flaky|timing|selector|decision`, dedupe sha256 active unique, TTL, supersede, provenance, recall có trần token, API CRUD (`/projects/{id}/memories`, `DELETE /memories/{mid}`, `POST /memories/{mid}/feedback`). **Trạng thái trong P7.1: HOÃN (deferred) sang P7.2** — feature phụ thuộc migration v7 (bảng `project_memories`, `project_memories_fts` cùng unique index `ux_pm_active`) do **F-074/M-021 land trước**; đợt P7.1 của M-023 chỉ mở F-080 Context Compression. Brief này là ghi chú phạm vi hoãn, không có cam kết nào cho P7.1.

## Business Intent

Lý do hoãn: M-023 bị chặn bởi một bước migration `v6→v7` duy nhất của P7 do F-074/M-021 sở hữu (`app/storage/migrations.py` không module nào khác được chạm). P7.1 là đợt quick win không cần bảng mới nên chỉ giao F-080; F-081 mở ở P7.2 sau khi F-074 land, tránh hai module cùng sửa `migrations.py` và tránh cam kết schema/API trước khi migration v7 tồn tại. Feature giữ `status: proposed` để projection phản ánh đúng là chưa bắt đầu.

## Flow Summary

Không có luồng thực thi trong P7.1: F-081 giữ `proposed`, không được dispatch design/implementation/acceptance-map. Khi P7.2 mở (sau khi F-074/M-021 land migration v7), luồng dự kiến theo phụ lục P7 §D F-081 và §F: ghi memory có dedupe theo `(project_id, fingerprint)` active unique, TTL/sweep, supersede giữ row cũ, provenance, recall có trần `memory.recall_max_tokens`, API CRUD sau token loopback — các chi tiết này chỉ là tham chiếu nguồn, chưa phải cam kết của P7.1.

## Acceptance Criteria

Không có tiêu chí chấp nhận nào được cam kết trong P7.1 — F-081 hoãn sang P7.2 (chờ migration v7 từ F-074/M-021). Seed 3 tiêu chí ở phụ lục P7 §D F-081 chỉ để tham khảo khi P7.2 mở; không nằm trong acceptance-map P7.1 và không được QA/design/dev tiêu thụ ở đợt này.

## In Scope

- Không có hạng mục thực thi nào trong P7.1. Feature giữ `proposed`.
- Phạm vi dự kiến cho P7.2 (chưa cam kết): `app/memory/` mới; bảng `project_memories` + `project_memories_fts` trong migration v7 (do F-074/M-021 sở hữu); key `memory.enabled` (default `false`), `memory.recall_top_k` (5), `memory.recall_max_tokens` (800); router API `/projects/{id}/memories`.

## Out of Scope

- Toàn bộ P7.1: không acceptance criteria, không acceptance-map, không design/design-plan, không code, không test, không migration/bảng, không settings key, không API route cho F-081 trong đợt này.
- Không chạm `app/storage/migrations.py` (F-074/M-021 sở hữu); không dùng ML/vector DB. F-081 chỉ được xem xét lại ở P7.2 sau khi F-074 land xong migration v7.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| — | none | Chưa áp dụng trong P7.1; feature hoãn P7.2, chưa có actor/quyền nào được cam kết |

## Entities

Không có entity nào có hiệu lực trong P7.1. DDL v7 dự kiến (`project_memories`, `project_memories_fts`, unique index `ux_pm_active`) nằm ở phụ lục P7 §E và thuộc migration v7 do F-074/M-021 land; chỉ chốt khi P7.2 mở.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| — | Không có quy tắc nghiệp vụ nào có hiệu lực trong P7.1; F-081 hoãn sang P7.2, chờ F-074/M-021 land migration v7; mọi rule tương lai chỉ tham chiếu phụ lục P7 §D F-081/§E, chưa cam kết. | F-081 | TRI-1797650030486-a282; kế hoạch P7 §4; phụ lục §C/§D |

## Testing Strategy

Không có test nào trong P7.1 — F-081 hoãn P7.2 (test dự kiến `test_project_memory.py`, `test_memory_migration_v7.py` chỉ khi P7.2 mở).
