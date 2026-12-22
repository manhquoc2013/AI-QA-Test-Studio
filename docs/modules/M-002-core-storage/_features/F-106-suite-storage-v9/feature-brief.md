---
id: F-106
name: "TestSuite Storage & Schema v10"
slug: suite-storage-v9
module-id: M-002
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:01:26Z"
last-updated: "2026-12-22T12:00:00Z"
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/storage/db.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/app/models/
  - services/agent-orchestrator/app/schemas/sop_models.py
  - services/agent-orchestrator/tests/
---

# Feature: TestSuite Storage & Schema v10

## Description

F-106 hiện thực tầng lưu trữ cho thực thể "bộ test" (TestSuite) của đợt P9: thêm một bước migration additive `v9→v10` vào ladder `app/storage/migrations.py` nâng `SCHEMA_VERSION` từ 9 lên 10 với hai bảng mới `test_suites` (`id`, `project_id`, `name`, `description`, `criteria_json`, `created_at`, `updated_at`) và `suite_cases` (`suite_id`, `case_id`, `order_no`) kèm chỉ mục đọc theo thứ tự, rồi bổ sung lớp repository/model cho CRUD suite và thêm/bỏ/sắp thứ tự case trong suite. F-106 là lane duy nhất sở hữu `migrations.py` trong đợt P9 nên mọi bảng P9 đã chốt được gom vào đúng một bước v10 trước khi M-032 land; toàn bộ test đang pin `SCHEMA_VERSION = 9` (≥8 file) được cập nhật lên 10 trong cùng thay đổi. Slug `suite-storage-v9` được giữ nguyên theo quyết định build lead; tên hiển thị ghi v10 để khớp bước migration thực tế.

## Business Intent

Mỗi lượt chạy hiện phải chọn lại test case thủ công vì chưa có thực thể bộ test hạng nhất; F-106 tạo nền dữ liệu bền vững để M-032 (F-108 TestSuite Entity & Suite Runs, F-109 Assertion Library), M-020/F-121 (workbench) và các luồng sinh suite dùng lại một bộ test giữa các lượt chạy và giữa các dự án. Bước v9→v10 land trước mọi lane P9 cần bảng suite, thay đổi additive theo đúng ladder DR-4 (một transaction cho mỗi bước) nên DB cũ nâng cấp an toàn mà không ảnh hưởng các module đã released.

## Flow Summary

Chính: `migrate()` trên DB fresh (`initialize_schema()` + ladder v1→v10) hoặc DB cũ ở `user_version=9` chạy bước 10 trong một transaction `BEGIN IMMEDIATE` … `PRAGMA user_version=10` … `COMMIT`, tạo `test_suites`, `suite_cases` và index thứ tự; sau đó lớp repository thao tác suite theo project: tạo suite (kèm `criteria_json` bộ lọc nguồn), thêm case vào suite với `order_no`, đọc danh sách suite kèm case đã sắp thứ tự, sửa `name`/`description`/`criteria_json`, gỡ case, xoá suite — mỗi lệnh ghi là một transaction qua single-writer queue (F-005).

Phụ: DB fresh đi v1→v10; DB đã ở v10 thì `migrate()` no-op; thêm case đã có trong suite bị từ chối bởi khóa chính `(suite_id, case_id)`; xoá project cascade xoá suite và membership của project đó; xoá case cascade gỡ membership chứa case đó.

Lỗi: bước 10 ném lỗi giữa chừng ⇒ rollback nguyên khối, `user_version` vẫn 9 và không có bảng/index nào của bước 10 còn lại; thao tác với suite/case không tồn tại hoặc case thuộc project khác ⇒ lỗi typed và 0 row đổi; ghi trùng membership ⇒ `IntegrityError`; `migrate()` trên DB `user_version=11` ⇒ RuntimeError "newer than this build".

## Acceptance Criteria

- AC-20 (Must): Given một DB fresh (chạy `initialize_schema()` rồi `migrate()`) và một fixture DB ở `user_version=9` (đã đi hết ladder v1..v9), when `migrate()` chạy tới head, then `migrations.SCHEMA_VERSION == 10`, `_LADDER[10]` tồn tại, cả hai DB hội tụ cùng schema: `test_suites` có các cột `id`, `project_id`, `name`, `description`, `criteria_json`, `created_at`, `updated_at`; `suite_cases` có các cột `suite_id`, `case_id`, `order_no`; `current_version(conn) == 10` và `PRAGMA user_version == 10`; gọi `migrate()` lần thứ hai là no-op (vẫn 10, không lỗi); khi bước 10 ném lỗi giữa chừng (ví dụ object `test_suites` sai shape chặn CREATE), then rollback nguyên khối, `user_version` giữ 9 và không còn bảng/index nào của bước 10. [nguồn: "mọi bảng P9 (tối thiểu `test_suites`, `suite_cases`) phải gom vào **một bước v9→v10** trước khi F-106 land"; "phạm vi = **một bước `v9→v10`, `SCHEMA_VERSION=10`**"; "Migration theo chuẩn một-bước như P6/P7/P8."] [derived: chi tiết cột/PK/FK/index và cơ chế rollback theo ladder DR-4 hiện có của `migrations.py`]
- AC-21 (Must): Given DB đã ở v10 và project P tồn tại, when chèn/đọc `test_suites`, then row có `id` khóa chính, `project_id` NOT NULL FK→`projects(id)` ON DELETE CASCADE, `name` NOT NULL, `description` nullable, `criteria_json` NOT NULL DEFAULT `'{}'`, `created_at`/`updated_at` NOT NULL; hai suite cùng `project_id` trùng `name` bị từ chối (UNIQUE); xoá project P cascade xoá toàn bộ suite của P cùng membership của chúng, còn suite của project khác nguyên vẹn. [nguồn: "bảng mới `test_suites` (`id`, `project_id`, `name`, `description`, `criteria_json` — bộ lọc nguồn)"] [derived: ràng buộc NOT NULL / FK CASCADE / DEFAULT '{}' / UNIQUE(project_id, name) theo quy ước các bảng v7 (`target_profiles`) và DDL hiện có]
- AC-22 (Must): Given DB ở v10 với suite S của project P và các case C1, C2 thuộc P, when ghi `suite_cases`, then khóa chính là `(suite_id, case_id)`, `suite_id` FK→`test_suites(id)` ON DELETE CASCADE, `case_id` FK→`test_cases(id)` ON DELETE CASCADE, `order_no` INTEGER NOT NULL DEFAULT 0; thêm cùng case C1 hai lần vào S bị từ chối (IntegrityError); đọc case của S trả đúng thứ tự `order_no` tăng dần (có index `(suite_id, order_no)`); xoá suite S cascade gỡ mọi membership của S; xoá case C1 cascade gỡ mọi membership chứa C1, membership của case khác còn nguyên. [nguồn: "bảng liên kết `suite_cases` (`suite_id`, `case_id`, `order_no`)"] [derived: PK (suite_id, case_id), FK CASCADE hai chiều, default order_no=0 và index (suite_id, order_no) cho quan hệ N:N có thứ tự]
- AC-23 (Must): Given lớp repository ở M-002 và project P có các case C1, C2, C3 đã lưu, when gọi các thao tác suite — tạo suite (trả `id`, lưu `criteria_json` nguyên object JSON, mặc định `{}`), đọc 1 suite, liệt kê suite của project, sửa `name`/`description`/`criteria_json` (cập nhật `updated_at`), xoá suite, thêm/gỡ case, đổi thứ tự case — then đọc lại suite thấy đúng tập case và thứ tự `order_no` mới; mọi lệnh ghi đi qua single-writer queue, một transaction mỗi lệnh (lỗi ⇒ 0 row đổi); thao tác với suite không tồn tại, case không tồn tại hoặc case thuộc project khác ⇒ lỗi typed và 0 row đổi; model Pydantic `TestSuite`/`SuiteCase` (tên, vị trí file do designer chốt) validate trường bắt buộc, từ chối thiếu `project_id`/`name`, round-trip lossless; model có tên bắt đầu bằng `Test` đặt `__test__ = False` để pytest không thu nhầm, và round-trip của `SopArtifact` hiện có không đổi. [nguồn: "**API:** CRUD suite; `POST /suites/{id}/cases` (thêm/bỏ case, sắp thứ tự)"; "repository + model `test_suites`, `suite_cases`; `app/schemas/sop_models.py` nếu cần"] [derived: tên method, kiểu lỗi typed và vị trí model (`app/models/` hay `app/schemas/sop_models.py`) do designer chốt; ghi qua single-writer queue theo BR-1 của M-002]
- AC-24 (Must): Given nhánh mã nguồn của F-106, when chạy các test hiện pin `SCHEMA_VERSION`/head cũ và toàn bộ gate Python, then mọi pin head `9` được cập nhật thành `10` trong cùng thay đổi — gồm ít nhất các file `services/agent-orchestrator/tests/test/test_active_scan_adapter.py`, `test_agent_profiles.py`, `test_mcp_policy.py`, `test_memory_migration_v9.py`, `test_migration_ladder_projects.py`, `test_prompt_templates.py`, `test_scan_scope_opt_in.py`, `test_storage_indexes.py`, `test_target_adapter_core.py`, `test_target_desktop_evidence.py`, `test_target_mobile_evidence.py`, `test_usage_migration_v8.py`, `test_vision_grounding_guard.py`, `test_vision_policy_budget.py` (không còn assertion `SCHEMA_VERSION == 9`, chuỗi nguồn `"SCHEMA_VERSION = 9"`, danh sách `_LADDER` head cũ, và các pin blob sha1 của `migrations.py` được cập nhật theo head v10); có oracle mới cho bước `v9→v10`; `python -m pytest` trên các file liên quan, `python -m ruff check app tests` và `python scripts/check_layers.py` đều xanh. [nguồn: "cập nhật các test pin version (≥8 file tham chiếu `SCHEMA_VERSION`)"] [derived: danh sách 14 file đo bằng grep `SCHEMA_VERSION` ngày 2026-12-22, gồm pin blob `test_storage_indexes.py:61`]
- AC-25 (Must): Given một DB v9 có dữ liệu cũ (projects, test_cases, project_memories…) và một DB fresh, when nâng lên v10, then định nghĩa object schema của các bước v1..v9 giữ nguyên (không ALTER/DROP bảng cũ, không đổi DDL bước 1..9) và dữ liệu cũ còn nguyên sau migrate; `migrate()` trên DB `user_version=11` ném RuntimeError "database schema v11 is newer than this build (v10)"; v10 chỉ tạo đúng `test_suites`, `suite_cases` và index của chúng — không tạo bảng/cột P9 nào khác, không thêm route API `/suites`, không đổi `app/schemas/test_artifact.py`, generator, assertion, LLM, UI hay campaign service; DB v10 vẫn mở được bởi code không dùng bảng mới (tương thích ngược khi chưa có M-032). [nguồn: "Chỉ một lane được chạm"; "tương thích ngược khi không có settings P9"] [derived: v10 gồm đúng hai bảng P9 được phụ lục nêu tên — quyết định build lead "Scope is F-106 only ... at minimum `test_suites` and `suite_cases`"]
- AC-26 (Should): Given suite S và các case C1, C2, C3 của project P, when repository thêm C1, C2, C3 rồi đổi thứ tự thành C3, C1, C2, then đọc suite trả danh sách case đúng thứ tự mới với `order_no` chuẩn hoá duy nhất tăng dần; khi tạo suite không truyền `criteria_json`, then lưu và trả về `{}` (JSON object) và round-trip object lồng nhau nguyên vẹn; khi liệt kê suite của project Q, then không thấy suite của P. [nguồn: "`criteria_json` — bộ lọc nguồn"; "`POST /suites/{id}/cases` (thêm/bỏ case, sắp thứ tự)"] [derived: chuẩn hoá `order_no` và cô lập project là mặc định BA — designer chốt lại]

## In Scope

- Một bước migration `v9→v10` trong `app/storage/migrations.py`: `SCHEMA_VERSION = 10`, `_LADDER[10]`, tạo `test_suites`, `suite_cases` và index thứ tự; re-entrant/idempotent, một transaction nguyên khối.
- Lớp repository (trong `app/repository/repository.py` hoặc helper do designer chốt) cho CRUD suite và thêm/gỡ/sắp thứ tự case theo project.
- Model Pydantic cho `test_suites`/`suite_cases` (vị trí do designer chốt; `app/schemas/sop_models.py` chỉ mở rộng nếu designer đặt ở đó, không phá `SopArtifact`).
- Cập nhật toàn bộ test pin `SCHEMA_VERSION` lên 10 + oracle migration `v9→v10`.
- `app/storage/db.py` chỉ chạm nếu designer cần cho hội tụ fresh DB; mặc định không đổi bộ bảng §4.1.
- Giữ slug `suite-storage-v9`; tên feature hiển thị v10.

## Out of Scope

- API HTTP `/suites*` (CRUD route, `POST /suites/{id}/run` → Campaign) — M-032/F-108.
- Thư viện assertion, `Assertion`/`AssertionKind`, `app/schemas/test_artifact.py`, codegen `app/generator/*` và `app/browser/pom_codegen.py` — M-032/F-109.
- UI desktop node "Bộ test", kéo-thả, nút Run Suite — M-020/F-121.
- Mọi bảng/cột P9 khác ngoài `test_suites`, `suite_cases` (F-113 ledger gợi ý model, F-114 `requirement_ref`, F-118 video manifest, F-119 mở rộng `healing_patches`) — phụ lục P9 không nêu nhu cầu bảng nào khác và sibling briefs còn là placeholder; nếu phát sinh phải đi qua bước migration mới do M-002 sở hữu, không sửa v10 đã ship.
- Logic sinh suite/quét target, LLM/provider/model routing, self-learning, xuất tài liệu test, campaign wiring.
- Settings key mới, UI, auth/RBAC (§13 Q-04 single local user).
- Sửa các bước ladder v1..v9 hoặc thay đổi bảng/cột hiện có.
- Copy mã từ `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Repository caller (M-032 suite service / API sau này) | writer/reader | CRUD suite + membership qua Repository, project-scoped; F-106 chưa mở API route |
| `migrate()` ladder owner (`app/storage/migrations.py`) | writer | Chỉ thêm bước 10; không sửa bước 1..9 |
| Suite / case rows | — | Cô lập theo `project_id`; FK ON DELETE CASCADE; không có quyền cross-project |
| End user | none | Single local user, không auth/RBAC (§13 Q-04) |

## Entities

| Entity | Trường | Ghi chú |
|---|---|---|
| `test_suites` | `id TEXT PRIMARY KEY`; `project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE`; `name TEXT NOT NULL`; `description TEXT`; `criteria_json TEXT NOT NULL DEFAULT '{}'`; `created_at TEXT NOT NULL`; `updated_at TEXT NOT NULL`; `UNIQUE(project_id, name)` | Nguồn: report §4.1 (`id`, `project_id`, `name`, `description`, `criteria_json`); các ràng buộc NOT NULL/FK/DEFAULT/UNIQUE là mặc định BA, designer chốt |
| `suite_cases` | `suite_id TEXT NOT NULL REFERENCES test_suites(id) ON DELETE CASCADE`; `case_id TEXT NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE`; `order_no INTEGER NOT NULL DEFAULT 0`; `PRIMARY KEY(suite_id, case_id)` | Bảng liên kết N:N có thứ tự (report §4.1) |
| Index | `idx_suite_cases_order` ON `suite_cases(suite_id, order_no)` | Phục vụ đọc theo thứ tự (mặc định BA) |
| Models | `TestSuite` (`id`, `project_id`, `name`, `description`, `criteria_json`, `created_at`, `updated_at`); `SuiteCase` (`suite_id`, `case_id`, `order_no`) | Pydantic v2; tên/vị trí do designer chốt; lớp bắt đầu bằng `Test` đặt `__test__ = False` |
| Migration step | `_LADDER[10]` → `_v10_*`; `SCHEMA_VERSION = 10` | Một bước additive duy nhất (v9→v10) |
| State machine | Không có | Entity CRUD, không có vòng đời trạng thái |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-106-BR-1 | Migration ladder: thêm đúng một bước `v9→v10` additive, `SCHEMA_VERSION=10`, `_LADDER[10]`; không sửa bước 1..9; chạy lại `migrate()` = no-op; lỗi giữa bước rollback nguyên khối (`user_version` giữ 9). | `migrations.py` | P9 §4, §6.1; `migrations.py` DR-4 |
| F-106-BR-2 | Single owner `migrations.py`: F-106 là lane duy nhất chạm; v10 chỉ chứa bảng P9 đã chốt hiện có bằng chứng (`test_suites`, `suite_cases`); nhu cầu bảng/cột khác đi qua bước mới do M-002 sở hữu. | `migrations.py` | P9 §4 |
| F-106-BR-3 | Cô lập project: mọi suite thuộc đúng một project qua `project_id`; case thêm vào suite phải thuộc cùng project (kiểm ở repository trong cùng transaction). | `test_suites`, `suite_cases` | report §4.1; M-002 BR-5 |
| F-106-BR-4 | Membership: PK `(suite_id, case_id)` — một case tối đa một lần trong một suite; `order_no` xác định thứ tự đọc; xoá suite hoặc case cascade gỡ membership. | `suite_cases` | report §4.1 |
| F-106-BR-5 | Ghi dữ liệu: mọi thao tác ghi qua Repository/single-writer queue của F-005, một transaction mỗi lệnh, SQL tham số hoá; lỗi ⇒ 0 row đổi. | repository layer | M-002 BR-1; §13 |
| F-106-BR-6 | Định danh: giữ slug `suite-storage-v9`; tên hiển thị dùng v10; cập nhật mọi test pin `SCHEMA_VERSION` lên 10 trong cùng thay đổi. | toàn feature | Build lead decision; P9 §6.1 |
| F-106-BR-7 | Scope freeze: không thêm route `/suites`, không campaign wiring, không UI, không đổi `test_artifact.py`/generator/assertion/LLM. | toàn feature | P9 §2; build lead decision |

## Testing Strategy

Oracle đề xuất (pytest, cwd `services/agent-orchestrator`, SQLite tạm, không mạng; QA chốt danh sách cuối):

- `services/agent-orchestrator/tests/test/test_suite_migration_v10.py` (mới) — AC-20, AC-25: fresh DB và fixture `user_version=9` hội tụ v10, `SCHEMA_VERSION == 10`, `_LADDER[10]`, idempotent, rollback bước 10 về 9, object schema v1..v9 không đổi, `user_version=11` bị từ chối.
- `services/agent-orchestrator/tests/test/test_suite_storage.py` (mới) — AC-21, AC-22, AC-23, AC-26: cột/PK/FK/CASCADE/UNIQUE/default của `test_suites`/`suite_cases`, thứ tự theo `order_no`, CRUD + thêm/gỡ/đổi thứ tự case qua repository, cô lập project, lỗi typed 0 row đổi, Pydantic model round-trip.
- Cập nhật các test pin `SCHEMA_VERSION`/head — AC-24: 14 file nêu ở AC-24 (đặc biệt `test_memory_migration_v9.py`, `test_usage_migration_v8.py`, `test_target_adapter_core.py`, `test_storage_indexes.py` vốn pin blob sha1 `migrations.py` và chuỗi nguồn `SCHEMA_VERSION = 9`).
- Regression/gates: `python -m pytest` các file liên quan; `python -m ruff check app tests`; `python scripts/check_layers.py`; mọi AC không cần UI/Rust.
