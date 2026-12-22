---
module: M-002
feature: F-106
stage: engineering-business-analyst
output: lean
source: docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md §2, §4, §5, §6.1; ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.1
features: F-106
---

# Lean Spec — F-106 TestSuite Storage & Schema v10 (M-002, slug suite-storage-v9)

## Scope & Non-Goals

Scope: một bước migration `v9→v10` (`SCHEMA_VERSION=10`, `_LADDER[10]`) tạo `test_suites` + `suite_cases` (+ index `(suite_id, order_no)`); repository/model layer cho CRUD suite và thêm/gỡ/sắp thứ tự case; cập nhật toàn bộ test pin `SCHEMA_VERSION` 9→10 (14 file) + oracle migration mới.
Non-goals: API `/suites*` và `POST /suites/{id}/run` → Campaign (M-032/F-108); assertion library, `app/schemas/test_artifact.py`, codegen (M-032/F-109); UI "Bộ test" (M-020/F-121); mọi bảng/cột P9 khác (chưa có nhu cầu được nêu trong phụ lục); logic sinh suite/LLM/self-learning/export tài liệu; settings key, auth/RBAC, UI; sửa ladder v1..v9.

## Actors & Flows

Actors: repository caller (M-032 suite service / API tương lai), `migrate()` ladder owner; một end user cục bộ, không phân quyền (§13 Q-04).
Main: DB fresh hoặc `user_version=9` → `migrate()` chạy bước 10 trong một transaction → tạo `test_suites`, `suite_cases`, index → repository tạo suite (project-scoped), thêm/sắp/gỡ case, đọc lại đúng thứ tự `order_no`.
Alternate: DB đã v10 ⇒ `migrate()` no-op; tạo suite không truyền `criteria_json` ⇒ `{}`; xoá project/case ⇒ cascade gỡ suite/membership.
Error: bước 10 lỗi giữa chừng ⇒ rollback, `user_version` giữ 9; suite/case không tồn tại hoặc khác project ⇒ lỗi typed, 0 row đổi; trùng membership ⇒ IntegrityError; DB `user_version=11` ⇒ RuntimeError "newer than this build".

## Acceptance Index

F-106 TestSuite Storage & Schema v10 — AC-20 (Must, migration/rollback), AC-21 (Must, data-integrity/cascade), AC-22 (Must, data-integrity/duplicate), AC-23 (Must, main/error-atomicity), AC-24 (Must, config/regression), AC-25 (Must, compatibility/error-version), AC-26 (Should, main/isolation).

## Cross-feature Business Rules

BR-1: ladder thêm đúng một bước `v9→v10` additive, `SCHEMA_VERSION=10`, `_LADDER[10]`; không sửa bước 1..9; chạy lại `migrate()` = no-op; lỗi rollback nguyên khối. Source P9 §4, §6.1; `migrations.py` DR-4.
BR-2: F-106 là lane duy nhất chạm `migrations.py`; v10 chỉ chứa `test_suites`, `suite_cases`; nhu cầu bảng/cột khác đi qua bước mới do M-002 sở hữu. Source P9 §4.
BR-3: mọi suite/membership cô lập theo `project_id`; case trong suite phải cùng project (kiểm ở repository, cùng transaction). Source report §4.1; M-002 BR-5.
BR-4: `suite_cases` PK `(suite_id, case_id)` — một case tối đa một lần trong suite; `order_no` quyết định thứ tự; xoá suite/case cascade gỡ membership. Source report §4.1.
BR-5: mọi ghi qua Repository/single-writer queue (F-005), một transaction mỗi lệnh, SQL tham số hoá; lỗi ⇒ 0 row đổi. Source M-002 BR-1, §13.
BR-6: giữ slug `suite-storage-v9`, tên hiển thị v10; cập nhật mọi test pin `SCHEMA_VERSION` lên 10 cùng thay đổi. Source build lead decision, P9 §6.1.
BR-7: scope freeze — không route `/suites`, không campaign wiring, không UI, không đổi `test_artifact.py`/generator/assertion/LLM. Source P9 §2, build lead decision.

## NFRs

NFR-1 Reliability/atomicity: bước 10 là một transaction `BEGIN IMMEDIATE` … `PRAGMA user_version=10` … `COMMIT`; lỗi giữa chừng để `user_version=9` và 0 object P9. Source P9 §6.1; `migrations.py` DR-4.
NFR-2 Maintainability/regression: 0 test còn pin `SCHEMA_VERSION == 9`; `python -m pytest` (file liên quan), `python -m ruff check app tests`, `python scripts/check_layers.py` xanh. Source P9 §6.1, §5.
NFR-3 Compatibility: additive-only — dữ liệu và object v1..v9 không đổi sau nâng cấp; code cũ mở DB v10 được. Source P9 §5.

## Constraints & Data/Permission Boundaries

- Chỉ ghi: `app/storage/migrations.py`, repository/model layer, `app/schemas/sop_models.py` nếu cần, test pin version; `db.py` chỉ nếu designer cần. Không sửa `app/schemas/test_artifact.py` (M-032/F-109), `app/generator/*`, `app/llm/*`, UI, campaign.
- Dữ liệu cô lập theo `project_id` FK chain; FK `ON DELETE CASCADE`; SQL tham số hoá; không lưu secret trong suite/criteria.
- Single local user, không auth/RBAC (§13 Q-04). D-10: không copy mã `knowledges/`.
- BA stage chỉ ghi tài liệu trong feature folder; không sửa mã nguồn/`docs/intel/**`.

## Open Decisions

- Assertion library có cần bảng DB không: phụ lục P9 chỉ nêu tên `test_suites`, `suite_cases` và F-109 chỉ chạm `app/schemas/test_artifact.py`; mặc định không thêm bảng — owner M-032/F-109 design (nếu cần phải qua bước mới do M-002 sở hữu).
- Nhu cầu bảng/cột của các feature P9 khác (F-113, F-114, F-118, F-119): sibling briefs còn placeholder, chưa có bằng chứng — owner BA/design M-032..M-035 & build lead.
- `UNIQUE(project_id, name)`, tên index `idx_suite_cases_order`, default `order_no=0` và vị trí model là mặc định BA — owner engineering-solution-designer.
