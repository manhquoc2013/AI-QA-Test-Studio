---
id: F-051
name: Permissions & Audit
slug: permissions-audit
module-id: M-014
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:47Z
last-updated: 2026-12-09T12:53:35Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/extensions/permissions.py
  - services/agent-orchestrator/app/extensions/audit.py
  - services/agent-orchestrator/app/extensions/hooks.py
  - services/agent-orchestrator/app/main.py
  - services/agent-orchestrator/app/generator/__init__.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_ext_permissions.py
  - services/agent-orchestrator/tests/test/test_ext_audit.py
  - services/agent-orchestrator/tests/test/test_ext_migration_v4.py
  - services/agent-orchestrator/tests/test/test_ext_hooks.py
  - services/agent-orchestrator/tests/test/test_ext_builtin_samples.py
  - services/agent-orchestrator/tests/test/test_account_lease.py
  - docs/intel/_gates.json
---
# Feature: Permissions & Audit

## Description

F-051 là hai lớp bảo vệ của extension platform. Lớp thứ nhất là mô hình quyền khai báo: mỗi plugin manifest phải khai `permissions` gồm phạm vi `fs` (thư mục/gốc được đọc-ghi) và `network` (danh sách host được phép), mặc định là **rỗng** — plugin không khai thì không có quyền. Mọi truy cập đi qua một lớp cưỡng chế tại biên: đường dẫn được chuẩn hoá trước khi so (chặn `..`, symlink thoát gốc), host được so với allowlist trước khi mở kết nối; ngoài phạm vi thì hành động bị từ chối, không có tác dụng phụ trên đích. Lớp thứ hai là audit **append-only**: bảng `plugin_audit` được thêm bằng bậc migration 4 (sau `SCHEMA_VERSION=3` hiện có), mỗi quyết định nạp/ghi đè/từ chối/chặn quyền/restart ghi đúng một dòng, và `UPDATE`/`DELETE` trên bảng bị trigger từ chối — lịch sử chỉ đọc thêm, không sửa được kể cả bởi mã sản phẩm.

## Business Intent

Extension là mã và dữ liệu do người dùng thêm vào; nếu không có biên quyền, một plugin sai có thể ghi ra ngoài dự án hoặc gọi mạng tuỳ ý, và khi sự cố xảy ra thì không có cách nào trả lời "ai đã làm gì". Mô hình quyền khai báo biến phạm vi tác động thành thứ kiểm chứng được trước khi hành động, còn audit append-only biến lịch sử thành bằng chứng không thể sửa — hai thứ cần thiết để mở sản phẩm cho extension mà vẫn giữ được niềm tin của chủ dự án.

## Flow Summary

Nạp manifest → validate khối `permissions` (thiếu ⇒ mặc định rỗng; sai kiểu ⇒ plugin `rejected`) → dựng `PermissionScope` theo cấp hiệu lực của plugin → khi plugin yêu cầu một hành động có rủi ro: chuẩn hoá đường dẫn (`resolve` + kiểm gốc) hoặc host đích, so với scope → trong phạm vi thì cho qua và ghi audit `allow` (nếu bật mức ghi chi tiết), ngoài phạm vi thì chặn, trả lỗi quyền nêu `plugin_id`/loại quyền/đích và ghi audit `deny` → mọi sự kiện nạp/ghi đè/restart cũng đi qua cùng một cửa ghi audit → audit ghi bằng `INSERT` trong transaction riêng; trigger `BEFORE UPDATE`/`BEFORE DELETE` trên `plugin_audit` ném lỗi nên không đường nào sửa/xoá được dòng đã ghi → nếu ghi audit thất bại thì hành động đang xét bị từ chối (fail closed).

## Acceptance Criteria

- AC-F051-1 (Must): Given plugin `P` khai `fs.write` chỉ trong `<project>/tests`, when `P` ghi `<project>/src/x.py`, hoặc một đường dẫn `../`/symlink trỏ ra ngoài gốc đã khai, then hành động bị từ chối với lỗi quyền nêu `P`, loại quyền và đích, nội dung file đích không đổi (hash trước = hash sau) và có đúng một audit row `deny`. (nguồn: "fs/network permissions outside the declared scope are blocked")
- AC-F051-2 (Must): Given plugin `P` khai `network` chỉ gồm `api.internal`, when `P` mở kết nối tới host khác allowlist, then kết nối không được phát ra (không có socket tới host đó), lỗi quyền được trả và audit `deny` ghi host đích; cùng lời gọi tới `api.internal` thì được phép. (nguồn: "fs/network permissions outside the declared scope are blocked")
- AC-F051-3 (Must): Given bảng `plugin_audit` đã có N dòng, when chạy `UPDATE` hoặc `DELETE` trên bảng (qua kết nối ứng dụng lẫn SQL trực tiếp), then cả hai bị từ chối bởi trigger với lỗi rõ ràng, số dòng vẫn là N và mọi cột không đổi từng byte; `INSERT` dòng mới vẫn thành công. (nguồn: "audit is append-only")
- AC-F051-4 (Must): Given một hành động bị chặn hoặc một lần ghi đè cấp, when hoàn tất, then có đúng một dòng audit với `plugin_id`, `event` ∈ đóng {`loaded`,`rejected`,`override`,`deny`,`restart`,`failed`}, `target`, `decision`, `at`; và nếu ghi audit lỗi thì hành động đang xét bị từ chối, không có "chạy mà không ghi". [derived: điều kiện nghiệm thu chỉ yêu cầu audit append-only; danh sách sự kiện và fail-closed là hệ quả của "audit là bằng chứng" và BR-F051-3]
- AC-F051-5 (Must, boundary — migration): Given một DB đang ở `PRAGMA user_version=3`, when chạy `migrate()`, then bậc 4 áp dụng trong một transaction `BEGIN IMMEDIATE` duy nhất, `user_version=4` và `plugin_audit` + trigger tồn tại; chạy lại `migrate()` ở v4 là no-op không đổi dữ liệu; mở cùng DB bằng build `SCHEMA_VERSION=3` thì bị từ chối với lỗi "newer than this build". [derived: ràng buộc từ seam `app/storage/migrations.py:280` và luật bậc migration một transaction mỗi bước]

## In Scope

- Khối `permissions` trong manifest plugin: `fs` (read/write roots), `network` (host allowlist), mặc định rỗng.
- Lớp cưỡng chế tại biên: chuẩn hoá đường dẫn (chặn `..`/symlink escape), so host trước khi kết nối, lỗi quyền có cấu trúc.
- Bảng append-only `plugin_audit` ở bậc migration 4 + trigger chặn `UPDATE`/`DELETE`.
- Ghi audit cho: loaded, rejected, override, deny, restart, failed; fail closed khi ghi audit lỗi.
- Tra cứu audit (đọc) cho operator.

## Out of Scope

- Rule/skill/MCP resolve và cổng rule (F-048, F-049, F-050) — F-051 chỉ cưỡng chế quyền và ghi audit.
- Sandbox OS-level (container, syscall filter) hay chặn tuyệt đối mã độc: phạm vi là cưỡng chế ở biên API của platform.
- UI xem/duyệt audit thuộc M-007; xuất báo cáo audit ngoài miền đọc của `Repository`.
- Xác thực/phân quyền người dùng (Q-04: một người dùng cục bộ, không auth).
- Sửa bảng/trigger của migration 1–3 và mã M-009 ngoài seam bậc migration.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Extension author | writer (khai báo) | Khai `permissions` trong manifest; khai càng hẹp càng tốt, không được tự nới sau khi plugin đã nạp. |
| Permission Enforcer (in-process) | gatekeeper | Cho qua/từ chối mọi hành động fs/network của plugin; không được cache quyết định vượt phạm vi manifest. |
| Audit Writer (in-process) | append-only writer | Chỉ `INSERT` vào `plugin_audit`; `UPDATE`/`DELETE` bị trigger từ chối ở mọi đường. |
| Operator/QA | reader | Đọc audit để trả lời "ai làm gì, khi nào"; không sửa được dòng đã ghi. |
| `Repository` (M-009) | dependency | Đường ghi DB duy nhất (single-writer queue); F-051 ghi qua đó. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `PermissionScope` | `plugin_id`, `fs_read: [path root]`, `fs_write: [path root]`, `network: [host]`; mặc định cả ba rỗng. |
| `PermissionDecision` | `allow`/`deny`, `kind` (`fs_read`/`fs_write`/`network`), `target` (đường dẫn đã chuẩn hoá hoặc host), `reason`. |
| `PluginAuditRow` | `id` (tự tăng), `plugin_id`, `event`, `target`, `decision`, `detail_json`, `at`; chỉ ghi thêm. |
| `AuditEvent` | Enum đóng `loaded`, `rejected`, `override`, `deny`, `restart`, `failed`. |
| `MigrationStep4` | Bậc `user_version` 3 → 4: `CREATE TABLE plugin_audit` + 2 trigger `BEFORE UPDATE`/`BEFORE DELETE`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F051-1 | Quyền mặc định là rỗng; plugin chỉ có đúng phạm vi đã khai trong manifest cấp hiệu lực của nó. | scope | "fs/network permissions outside the declared scope are blocked" |
| BR-F051-2 | So khớp sau khi chuẩn hoá: đường dẫn resolve + kiểm gốc, host so chính xác; không so khớp chuỗi thô để tránh `..`/tiền tố giả. | enforcement | AC-F051-1, AC-F051-2 |
| BR-F051-3 | `plugin_audit` là append-only: chỉ `INSERT`; `UPDATE`/`DELETE` bị trigger từ chối, không có cờ "admin được sửa". | audit | "audit is append-only" |
| BR-F051-4 | Ghi audit lỗi ⇒ hành động bị từ chối (fail closed); không có hành động nào của plugin hoàn tất mà thiếu dòng audit. | audit | AC-F051-4 |
| BR-F051-5 | Bậc migration 4 là bước duy nhất thêm bảng; mỗi bước một transaction `BEGIN IMMEDIATE` + bump `user_version`, không `CREATE TABLE IF NOT EXISTS`. | schema | `app/storage/migrations.py:1-20,274-284`; module-brief "audit append-only" |
| BR-F051-6 | Mọi ghi DB đi qua `Repository`/single-writer queue của M-009; F-051 không mở kết nối ghi riêng. | boundary | M-011 BR-1; `app/evidence/store.py` (mẫu ghi qua store) |

## Testing Strategy

(populated by qa stage)
