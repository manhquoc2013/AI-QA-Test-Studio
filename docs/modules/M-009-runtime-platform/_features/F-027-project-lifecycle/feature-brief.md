---
id: F-027
name: Project Lifecycle &amp; Migration
slug: project-lifecycle
module-id: M-009
status: implemented
classification: local
priority: medium
created: 2026-12-08T11:45:16Z
last-updated: 2026-12-09T01:47:46Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/app/repository/queue.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/main.py
  - services/agent-orchestrator/tests/test/acceptance/test_f027_project_lifecycle.py
  - services/agent-orchestrator/tests/test/acceptance/test_f027_migration_rollback.py
---
# Feature: Project Lifecycle &amp; Migration

## Description

Hai năng lực bền vững của runtime platform, không thêm bảng mới: (1) vòng đời project trên bảng `projects` có sẵn từ M-002 — `Repository.create_project / get_project / list_projects / update_project / delete_project` ghi qua single-writer queue, đọc thẳng trên connection của caller, id mặc định `P-<uuid4 hex>`, timestamp ISO-8601 UTC dạng `%Y-%m-%dT%H:%M:%SZ`, cập nhật chỉ nhận các cột trong whitelist và giữ nguyên cột không truyền, xoá project kéo theo `execution_runs` và `task_steps` nhờ FK `ON DELETE CASCADE`; (2) bậc migration có thứ tự trên `PRAGMA user_version` (`app/storage/migrations.py`) nâng DB v0 (chỉ có DDL nền M-002) lên v1 với bảng `task_steps`, mỗi bước là một transaction riêng nên crash giữa chừng để DB ở version đã áp dụng trọn vẹn cuối cùng, và `migrate()` trên DB đã ở version hiện tại là no-op.

## Business Intent

Người dùng cần đóng ứng dụng rồi mở lại mà không mất dự án, lịch sử chạy và checkpoint của agent; đồng thời một bản cài cũ (DB v0) phải tự nâng cấp khi khởi động thay vì yêu cầu xoá dữ liệu. Việc ghi đi qua một writer duy nhất giữ cho dữ liệu project không bị chen giữa nhiều agent thread, còn đọc không bị chặn bởi ghi (WAL).

## Flow Summary

Khởi động: `app.main.main()` mở connection tới DB file → `initialize_schema()` (DDL nền M-002) → `migrate()` chạy từng bước `user_version` (v0 → v1 tạo `task_steps`) → chỉ khi xong mới trao `Repository`. Tạo project: validate tên (trim, không rỗng) và id (nếu có, phải đã trim) → sinh `P-<32 hex>` nếu thiếu → ghi qua queue trong transaction → trả bản ghi kèm `created_at`/`updated_at`. Sửa: lọc `**fields` theo whitelist cột, từ chối field lạ và update rỗng, cập nhật `updated_at`, giữ nguyên cột không truyền; project không tồn tại → `KeyError`. Xoá: `DELETE` project, cascade xoá run và step, trả `False`/`KeyError` theo việc bản ghi có tồn tại hay không.

## Acceptance Criteria

- AC-1 (Must): Given `Repository` trên DB mới, when `create_project(name="  Dự án  ", target_url=..., target_framework=...)`, then trả bản ghi có `project_id` khớp `P-[0-9a-f]{32}`, `name` đã trim, `created_at`/`updated_at` khớp ISO-8601 UTC, và `PRAGMA foreign_keys` = 1. (trace: `tests/acceptance/test_f027_project_lifecycle.py::test_create_read_list_update_delete`)
- AC-2 (Must): Given project đã tạo, when `get_project`/`list_projects`/`update_project`/`delete_project`, then `get_project("P-absent")` trả `{}`, `list_projects` trả đủ mọi project, update chỉ đổi field được truyền và bump `updated_at` trong khi `created_at` cùng các cột khác giữ nguyên, delete trả `True` rồi bản ghi biến mất khỏi danh sách. (trace: `::test_create_read_list_update_delete`)
- AC-3 (Must, unhappy — invalid input): Given tham số không hợp lệ, when gọi API, then `create_project(name="   ")`, `create_project(project_id=" P-bad ")`, `update_project(owner="me")`, `update_project()` không field, `update_project(name="  ")` đều ném `ValueError`; `update_project`/`delete_project` trên project không tồn tại ném `KeyError`. (trace: `::test_validation_refuses_empty_name_and_unknown_fields`)
- AC-4 (Must): Given project có `execution_runs` và `task_steps`, when xoá project, then các dòng run và step của nó cũng bị xoá (FK cascade) và `task_steps` còn 0 dòng. (trace: `::test_delete_cascades_runs_and_task_steps`)
- AC-5 (Must, boundary): Given DB file trên đĩa, when đóng connection rồi mở lại (process image mới), then project vẫn đọc được và `migrate()` trả `SCHEMA_VERSION` (1) mà không đổi gì thêm. (trace: `::test_project_survives_reopening_the_file_database`)
- AC-6 (Must, unhappy — migration boundary): Given DB v0 chỉ có DDL nền (chưa có `task_steps`), when `migrate()`, then `user_version` = 1, bảng `task_steps` có đúng 7 cột `run_id, step_index, step_name, state, attempt, checkpoint, updated_at`, khoá chính `(run_id, step_index)` từ chối dòng trùng, FK `run_id` từ chối step mồ côi, và CHECK `state` từ chối `SKIPPED`. (trace: `::test_v0_database_upgrades_to_v1_and_exposes_task_steps`)

## In Scope

- CRUD project trên bảng `projects` của M-002 (0 DDL mới): tạo, đọc, liệt kê, cập nhật theo whitelist cột, xoá có cascade.
- Validation: tên project trim + không rỗng; id do caller cấp phải đã trim + không rỗng; field lạ bị từ chối; update rỗng bị từ chối; ISO-8601 UTC cho timestamp.
- Bậc migration `PRAGMA user_version` v0 → v1 (bảng `task_steps`: PK `(run_id, step_index)`, FK `run_id → execution_runs`, CHECK state), atomic theo từng bước, idempotent.
- Ghi qua single-writer queue (`app/repository/queue.py`): một worker thread sở hữu mọi ghi, lỗi op được nhốt vào `Future`, không retry; đọc không xếp hàng.
- Boot order trong `app/main.py`: `initialize_schema()` rồi `migrate()` trước khi trao `Repository`.

## Out of Scope

- Di trú dữ liệu/đổi kiểu cột đã có (backfill, rename) — ladder P0 chỉ thêm `task_steps`; không có bước nào sửa bảng `projects`.
- Xoá mềm/khôi phục project, thùng rác, audit trail ai xoá — delete là xoá cứng có cascade.
- Đồng bộ nhiều tiến trình/máy ghi cùng một DB file, khoá phân tán — chỉ một writer thread trong một tiến trình.
- API REST/WS cho project (route, DTO cho UI) — F-026 chỉ giao `/healthz` và `/ws`.
- Mô hình quyền người dùng trên project (owner/member) — `owner` là field lạ và bị AC-3 từ chối.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Orchestrator / agent runtime (in-process) | writer | Quyền tạo/sửa/xoá project qua `Repository`, luôn đi qua single-writer queue. |
| Desktop UI / caller đọc | reader | Chỉ đọc trên connection của mình (`get_project`, `list_projects`), không xếp hàng chờ writer. |
| Process owner (khởi động service) | operator | Chọn đường dẫn DB (CLI arg hoặc `QA_DB_PATH`); migration chạy dưới quyền của tiến trình đó, không có role DB riêng. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `Project` | `project_id` (P-<32 hex>), `name` (trim, non-empty), `target_url`, `target_framework`, `workspace_path`, `evidence_root_dir`, `created_at`, `updated_at` (ISO-8601 UTC). |
| `TaskStep` (v1) | `run_id`, `step_index`, `step_name`, `state` ∈ {PENDING, RUNNING, DONE, FAILED, CANCELLED}, `attempt`, `checkpoint`, `updated_at`; PK `(run_id, step_index)`; FK `run_id → execution_runs`. |
| `SchemaVersion` | `PRAGMA user_version`; `SCHEMA_VERSION = 1`; `current_version()` đọc, `migrate()` nâng. |
| `WriteQueue` | Hàng đợi FIFO một worker thread; `submit()` trả `Future`; lỗi op nằm trong Future, worker tiếp tục phục vụ. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Mọi ghi project/step đi qua single-writer queue; đọc dùng connection của caller và không bao giờ xếp hàng; một op lỗi không làm chết worker và không retry. | Repository, WriteQueue | `app/repository/queue.py:1-6` |
| BR-2 | `app.main` chạy `initialize_schema()` rồi `migrate()` trước khi trao `Repository`; DB mặc định là file, `:memory:` chỉ khi được chỉ định tường minh. | boot | `app/main.py:1-45` |
| BR-3 | Timestamp luôn sinh ở UTC, format `%Y-%m-%dT%H:%M:%SZ`; `created_at` bất biến sau khi tạo, `updated_at` đổi ở mỗi lần update thành công. | Project | `repository.py:29-30, 689-707` |
| BR-4 | Update chỉ nhận cột trong whitelist `PROJECT_MUTABLE_FIELDS`; field lạ hoặc update rỗng → `ValueError`; project không tồn tại → `KeyError` (không upsert ngầm). | update/delete | `repository.py:689-724` |
| BR-5 | Mỗi bước migration là một transaction gồm DDL + bump `user_version`; crash giữa bước để DB ở version áp dụng trọn vẹn cuối cùng; chạy lại trên version hiện tại là no-op. | migrations | `app/storage/migrations.py:1-77` |

## Testing Strategy

(populated by qa stage)
