---
id: F-035
name: SiteModel Store
slug: site-model-store
module-id: M-010
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:08Z
last-updated: 2026-12-09T03:23:10Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/store.py
  - services/agent-orchestrator/app/explorer/site_model_store.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_explorer_site_model_store.py
  - services/agent-orchestrator/tests/explorer/test_site_model_store.py
---
# Feature: SiteModel Store

## Description

F-035 là chỗ duy nhất SiteModel chạm đĩa. Nó bổ sung **migration 2** vào ladder `PRAGMA user_version` của `app/storage/migrations.py:71` — sáu bảng `site_models`, `pages`, `elements`, `flows`, `flow_edges`, `api_ops`, mỗi dòng mang `schema_version` (ở `site_models`) — và lớp đọc/ghi repository tương ứng: ghi một SiteModel (pages + elements + flows + flow_edges + api_ops) trong một transaction, đọc lại thành đối tượng bằng nhau từng trường, và upsert idempotent theo `site_hash` (sha256 của nội dung site đã chuẩn hoá). Cùng `site_hash` ghi lại hai lần để nguyên một dòng `site_models` và đúng bộ dòng con cũ (id không đổi); `site_hash` mới tạo một dòng `site_models` mới và giữ dòng cũ làm lịch sử. Migration chạy sau `initialize_schema` trong `app/main.py:34-35`, và bước mới **không** dùng `CREATE TABLE IF NOT EXISTS` (S-1/R-6 của M-003: CHECK/constraint thêm sau không migrate được DB cũ).

## Business Intent

M-011 chỉ sinh test được nếu SiteModel đọc lại đúng như lúc ghi và không nhân đôi sau mỗi lần crawl. `schema_version` cho phép đọc dữ liệu cũ sau khi schema tiến hoá; idempotent theo `site_hash` biến crawl lại thành thao tác an toàn thay vì sinh rác, và ladder `user_version` giữ cho DB trên đĩa của người dùng nâng cấp được mà không mất dữ liệu (F-027).

## Flow Summary

Main: `SiteModel` (từ F-031..F-034) → tính `site_hash` → `BEGIN` → upsert `site_models` theo `site_hash` → xoá/ghi lại `pages`, `elements`, `flows`, `flow_edges`, `api_ops` của dòng đó → `COMMIT` → `load(site_hash)` dựng lại đối tượng. Alternate: cùng `site_hash` → giữ id, ghi đè nội dung, số dòng con không đổi; `site_hash` khác → chèn `site_models` mới, dòng cũ giữ nguyên. Error: `schema_version` yêu cầu lớn hơn bản hỗ trợ (2) → `SchemaVersionError`, `ROLLBACK` không để lại dòng dở; `site_model_id`/`page_id` không tồn tại → `IntegrityError` do FK; lỗi giữa đường → `ROLLBACK`, DB ở trạng thái trước giao dịch.

## Acceptance Criteria

- AC-1 (Must): Given một `SiteModel` đầy đủ (pages, elements, flows, flow_edges, api_ops), when ghi rồi `load(site_hash)` lại, then đối tượng đọc được bằng đối tượng gốc từng trường và mọi dòng con thuộc đúng cha. Nguồn: plan §2 P1 F-035 "Round-trip".
- AC-2 (Must): Given SiteModel được ghi ở schema hiện hành, when đọc lại, then `schema_version` của dòng `site_models` bằng phiên bản đã ghi và được trả về cùng đối tượng; yêu cầu đọc ở `schema_version` lớn hơn bản hỗ trợ (2) → `SchemaVersionError` và không có dòng nào bị ghi dở. Nguồn: "`schema_version`" [derived: version cao hơn phải từ chối, không đoán].
- AC-3 (Must): Given cùng một site, when ghi hai lần với cùng `site_hash` (kể cả sau một crawl lại), then bảng `site_models` có đúng 1 dòng, id không đổi, và số dòng `pages`/`elements`/`flows`/`flow_edges`/`api_ops` không tăng. Nguồn: "upsert idempotent theo `site_hash`".
- AC-4 (Must): Given DB mới (v0) và DB đang ở `user_version = 1` có dữ liệu M-002, when `migrate` chạy, then `user_version` thành 2, sáu bảng của migration 2 tồn tại, dữ liệu v1 còn nguyên; và bước migration 2 không chứa `CREATE TABLE IF NOT EXISTS`. Nguồn: plan §2 P1 F-035 "migration 2: `site_models/pages/elements/flows/flow_edges/api_ops`"; PHU-LUC-2 §D "**Không** chỉ dùng `CREATE TABLE IF NOT EXISTS` … S-1/R-6".
- AC-5 (Must): Given `foreign_keys=ON`, when chèn `pages` với `site_model_id` không tồn tại (hoặc `elements` với `page_id` không tồn tại), then lệnh bị từ chối bằng lỗi FK và không dòng nào được ghi. Nguồn: điều kiện ra "SiteModel round-trip" + PHU-LUC-2 §D "FK hợp lệ" [derived: FK trong DDL chỉ có nghĩa khi PRAGMA bật].

## In Scope

- Migration 2 trong `app/storage/migrations.py` (append sau `initialize_schema`/`migrate` của `app/main.py:34-35`): 6 bảng theo DDL PHU-LUC-2 §D.
- Repository đọc/ghi/upsert SiteModel theo `site_hash`, transaction nguyên tử, `SchemaVersionError`.
- Test round-trip, idempotent, ladder v1→v2, FK.

## Out of Scope

- Sinh/crawl nội dung SiteModel — F-030..F-034 (store chỉ nhận dữ liệu đã dựng).
- Bảng của M-011..M-014 (migration 3, 4) — mỗi module tự thêm bước ladder của mình.
- Sửa `_state.md`, `_evidence.json` hay `docs/intel/**`.
- UI xem SiteModel; export/import JSON SiteModel.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| F-031..F-034 | producer | Cấp dữ liệu pages/elements/flows/api_ops |
| F-035 repository | writer | Người ghi duy nhất vào 6 bảng SiteModel |
| M-011 (F-036..F-040) | consumer | Đọc SiteModel theo `site_hash` |
| Migration ladder (M-008 F-027) | owner | Sở hữu cơ chế `user_version`; M-010 chỉ append bước 2 |
| QA/CI | verifier | `test_site_model_store.py` + test ladder |

## Entities

- `SiteModel {id, project_id, entry_url, schema_version, site_hash, created_at}`.
- `Page {id, site_model_id, url, title, l0_abstract, l1_overview}`; `Element {id, page_id, role, name, locator_json, stable}`.
- `Flow {id, site_model_id, name, entry_page_id}`; `FlowEdge {id, flow_id, from_page_id, to_page_id, trigger_element_id}`; `ApiOp {id, site_model_id, method, path, request_schema, response_schema, source}`.
- Ràng buộc: `site_models.site_hash` UNIQUE; `pages (site_model_id, url)` UNIQUE; FK tới `projects`, `site_models`, `pages`, `flows`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-035-BR-1 | Mọi thay đổi schema đi qua ladder `PRAGMA user_version`; bước mới append, không `CREATE TABLE IF NOT EXISTS` | `app/storage/migrations.py` | PHU-LUC-2 §D; `migrations.py:71` |
| F-035-BR-2 | Ghi SiteModel là một transaction nguyên tử: không có SiteModel dở dang | repository | [derived: round-trip chỉ đúng khi ghi trọn] |
| F-035-BR-3 | `site_hash` là khoá idempotent: cùng hash → một dòng; hash mới → dòng mới, giữ lịch sử | repository | plan §2 P1 F-035 |
| F-035-BR-4 | `schema_version` được lưu cùng dữ liệu; version không hỗ trợ bị từ chối, không đọc mò | repository | plan §2 P1 F-035 |
| F-035-BR-5 | `foreign_keys=ON` cho mọi kết nối; không tắt PRAGMA để né lỗi | repository / connection | AGENTS.md; PHU-LUC-2 §D |

## Testing Strategy

Cổng: `python -m pytest services/agent-orchestrator/tests/explorer/test_site_model_store.py -q` — round-trip, idempotent hai lần ghi, `SchemaVersionError`, ladder v0→2 và v1→2 (DB v1 dựng bằng `initialize_schema` + dữ liệu mẫu), FK. Negative control: bỏ `site_hash` khỏi UNIQUE → AC-3 fail; thay migration 2 bằng `CREATE TABLE IF NOT EXISTS` → AC-4 fail; chèn page mồ côi → AC-5 fail. 0 `pytest.skip`: DB test dùng `tmp_path`/`:memory:`, không có lý do skip. Đề xuất của BA; QA wave 1 chốt.
