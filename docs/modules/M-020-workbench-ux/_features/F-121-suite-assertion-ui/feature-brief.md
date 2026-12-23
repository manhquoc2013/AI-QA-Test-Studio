---
id: F-121
name: "Test Suite & Assertion Workbench UI"
slug: suite-assertion-ui
module-id: M-020
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:03Z"
last-updated: "2026-12-23T02:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - apps/desktop-ui/src/App.tsx
  - apps/desktop-ui/src/components/workbench/TestTree.tsx
  - apps/desktop-ui/src/components/workspace/IsoCaseForm.tsx
  - apps/desktop-ui/src/components/settings/sections.ts
  - apps/desktop-ui/src/components/settings/ConfigurationCenter.tsx
  - apps/desktop-ui/src/api/runs.ts
  - apps/desktop-ui/src/api/models.ts
  - apps/desktop-ui/src/ui/StateView.tsx
---

# Feature: Test Suite & Assertion Workbench UI

## Description

F-121 hoàn thiện mặt giao diện desktop cho "bộ test" và thư viện assertion (mục tiêu 1 của đợt P9) trong `apps/desktop-ui`: (a) node "Bộ test" trong Test Explorer đọc danh sách TestSuite của dự án đang chọn (`GET /projects/{id}/suites`, M-032/F-108) và các case trong suite theo `order_no`; (b) kéo-thả một test case vào suite để thêm case (`POST /suites/{id}/cases`); (c) nút "Run Suite" chạy suite thành Campaign (`POST /suites/{id}/run`) và mở đúng campaign ở khu vực Runs; (d) form ISO 29119 (`IsoCaseForm`) hiển thị badge assertion theo `kind`/số lượng đọc từ `payload_json.assertions` của case (kể cả kind mới do M-032/F-109 thêm); (e) mục "Gợi ý model" trong Configuration Center đọc `GET /models/recommendations` (M-034/F-113) và cho duyệt một cú click qua `PUT /models/bindings` hiện có. Không thêm entity, bảng, route backend hay dependency mới.

## Business Intent

Người dùng cần thấy và thao tác trên bộ test như một đối tượng hạng nhất ngay trên workbench (gom case vào bộ, chạy bộ, xem assertion của case tại chỗ, nhận và duyệt gợi ý đổi model do engine chấm điểm sinh ra) thay vì chỉ có API. Đây là mắt xích UI của mục tiêu 1 và mục tiêu 5 trong đợt tối ưu 2026-12-22, để giá trị của M-032, M-002/F-106 và M-034/F-113 tới được người dùng.

## Flow Summary

Chọn dự án → Test Explorer hiển thị node "Bộ test" liệt kê các suite của dự án (loading/empty/error qua `StateView`) → mở suite thấy case theo `order_no`. Kéo một case từ danh sách case thả vào node suite (hoặc control "Thêm vào bộ test" bằng bàn phím) → gọi `POST /suites/{id}/cases` → tải lại danh sách suite. Chọn suite rồi bấm "Run Suite" → `POST /suites/{id}/run` → nhận Campaign và mở campaign đó ở khu vực Runs. Chọn một case → form ISO 29119 hiện badge assertion theo kind và số lượng từ `payload_json` của case. Mở popup Cấu hình → mục "Gợi ý model" đọc `GET /models/recommendations` → hiển thị câu gợi ý; bấm duyệt → `PUT /models/bindings` với `if_revision` → báo kết quả rõ ràng.

## Acceptance Criteria

- AC-26 (Must): Given một dự án đang được chọn, when Test Explorer tải xong, then có node "Bộ test" liệt kê các suite của dự án từ `GET /projects/{project_id}/suites`, mỗi suite hiện tên và số case, mở suite thấy case theo thứ tự `order_no`; dự án không có suite hiện trạng thái rỗng kèm hướng dẫn kế tiếp; lỗi tải hiện `StateView` lỗi với nút "Thử lại" gọi lại đúng request. [nguồn: phu-luc-P9 §2 "node \"Bộ test\" trong Test Explorer"; F-073 BR-12/BR-13] [derived: shape response `GET /projects/{id}/suites` — xem OD-2]
- AC-27 (Must): Given một suite và một test case trong Test Explorer, when người dùng kéo-thả case vào suite đó (hoặc dùng control "Thêm vào bộ test" bằng bàn phím), then UI gọi `POST /suites/{suite_id}/cases` để thêm case, rồi tải lại để case xuất hiện trong suite theo thứ tự của server; nếu API từ chối (4xx/5xx) thì case không xuất hiện trong suite và có thông báo lỗi kèm hành động thử lại. [nguồn: phu-luc-P9 §2 "kéo-thả case vào suite"; F-106 AC-23 `POST /suites/{id}/cases`] [derived: body `{project_id, case_ids}` theo F-106 AC-23 — OD-2; đường bàn phím tương đương kéo-thả do F-073 AC-23]
- AC-28 (Must): Given một suite đang được chọn trong Test Explorer, when người dùng bấm "Run Suite", then UI gọi `POST /suites/{suite_id}/run`, nút bị vô hiệu/ở trạng thái đang chạy trong lúc chờ (không gửi trùng), thành công thì hiển thị campaign/run id trả về và mở đúng campaign đó ở khu vực Runs; suite rỗng thì nút bị vô hiệu kèm lý do; lỗi thì hiện thông báo lỗi + thử lại và không tự gửi lại. [nguồn: phu-luc-P9 §2 "nút Run Suite"; F-106 Out of Scope "POST /suites/{id}/run → Campaign"]
- AC-29 (Must): Given một test case đang mở trong form ISO 29119 và payload của case có `assertions`, when form render, then mỗi assertion kind có mặt trong `payload_json.assertions` hiện một badge kèm số lượng (nhãn theo kind, gồm cả kind mới do F-109 thêm); case không có assertion hiện dấu "Chưa có assertion"; badge đổi theo case đang chọn. [nguồn: phu-luc-P9 §2 "badge assertion trong form ISO 29119"; `app/schemas/test_artifact.py:22,25-30`] [derived: đọc từ `payload_json` vì `TestCaseRow` giữ payload dạng text]
- AC-30 (Must): Given popup Cấu hình đang mở, when người dùng chọn mục "Gợi ý model", then mục gọi `GET /models/recommendations` và render mỗi gợi ý theo câu "Gợi ý: chuyển <Role> từ <X> sang <Y> — tiết kiệm ~<Z>%, chất lượng tương đương" kèm lý do; `suggestions=[]` hiện trạng thái rỗng; lỗi/401 hiện trạng thái lỗi với nút "Thử lại" gửi lại request. [nguồn: phu-luc-P9 §2 "mục gợi ý model (mục 5)"; F-113 AC-11, Flow Summary]
- AC-31 (Must): Given một dòng gợi ý trong mục "Gợi ý model", when người dùng bấm duyệt, then UI gọi `PUT /models/bindings` hiện có (`saveBindings` kèm `if_revision`) chỉ đổi binding của role đó sang `to_model`, thành công thì báo đã cập nhật và làm mới mục gợi ý; lệch revision (409) hoặc 422 thì báo lỗi rõ và không hiển thị là đã áp dụng. [nguồn: F-113 AC-10; F-072 BR-8; `apps/desktop-ui/src/api/models.ts`]
- AC-32 (Must): Given mọi bề mặt mới của F-121, when kiểm trạng thái và trợ năng, then loading/empty/error dùng `StateView` (không markup trạng thái tự viết), control lấy từ `src/ui` và không có literal màu ngoài token, node "Bộ test", kéo-thả và mục "Gợi ý model" tới được bằng bàn phím và có nhãn tiếng Việt. [nguồn: F-073 AC-19/AC-23; F-070 BR-3; F-071 BR-5]

## In Scope

- Node "Bộ test" trong Test Explorer: liệt kê suite của dự án đang chọn, mở rộng thấy case theo `order_no`, có trạng thái loading/empty/error.
- Kéo-thả case vào suite để thêm case (kèm control bàn phím tương đương); gọi `POST /suites/{id}/cases`.
- Nút "Run Suite" gọi `POST /suites/{id}/run` → Campaign, điều hướng/mở campaign ở khu vực Runs.
- Badge assertion trong form ISO 29119 theo kind và số lượng, đọc từ `payload_json.assertions` của case đang chọn.
- Mục "Gợi ý model" trong Configuration Center: gọi `GET /models/recommendations`, render câu gợi ý, duyệt một click qua `PUT /models/bindings`, trạng thái rỗng/lỗi.
- Trạng thái, trợ năng, token theo F-070..F-073.

## Out of Scope

- API HTTP `/suites*` (CRUD, thêm/gỡ/sắp thứ tự case, `POST /suites/{id}/run` → Campaign) — M-032/F-108.
- Bảng/repository `test_suites`/`suite_cases` và migration v10 — M-002/F-106.
- Thư viện assertion, `Assertion`/`AssertionKind`, codegen `app/generator/*`, `app/browser/pom_codegen.py` — M-032/F-109.
- Engine chấm điểm/gợi ý model, ngưỡng `models.recommend.*` và route `GET /models/recommendations` — M-034/F-113.
- Tạo/đổi tên/xoá suite và xếp lại thứ tự case trong suite bằng tay trong UI — phu-luc-P9 §2 không nêu (xem OD-1).
- Xuất tài liệu kiểm thử ISO 29119 (M-033/F-110); sửa shell/token/popup Cấu hình (F-070..F-072).
- Thêm entity, bảng, migration, route backend, dependency runtime; gọi LLM từ UI.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator (người dùng desktop cục bộ, loopback token) | read/write | Xem/chạy bộ test, thêm case vào suite, duyệt gợi ý model (`PUT /models/bindings`) |
| Configuration Center (client UI) | read | Chỉ gọi `GET /models/recommendations`; không tự ghi settings/bindings khi chưa có thao tác duyệt |
| Reviewer / anonymous | none | Route nằm sau loopback token gate; UI không có đăng nhập riêng, lỗi 401 hiện trạng thái lỗi |

## Entities

Không có entity mới trong F-121; UI đọc/ghi qua các entity đã định nghĩa ở nơi khác:

- `TestSuite` (M-002/F-106): `id, project_id, name, description, created_at` (+ `criteria_json`, `updated_at` trong store); `suite_cases`: `(suite_id, case_id, order_no)`.
- `Assertion` (M-032/F-109, mở rộng `app/schemas/test_artifact.py:22-30`): `{kind, target, expected}` nằm trong `test_cases.payload_json.assertions`.
- `Suggestion` (M-034/F-113): `{role, from_model, to_model, reason, estimated_saving_pct, quality_comparable, calls}`.
- `Campaign`/run trả về từ `POST /suites/{id}/run` (M-032/F-108).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-16 | Node "Bộ test" chỉ đọc từ API suite của dự án đang chọn; không giữ bản sao suite ngoài lần tải từ server | Test Explorer | phu-luc-P9 §2; F-106 |
| BR-17 | Thêm case vào suite chỉ qua `POST /suites/{id}/cases`; UI không tự thêm case vào danh sách cục bộ trước khi API xác nhận | Kéo-thả | F-106 AC-23 |
| BR-18 | Badge assertion đọc đúng `payload_json.assertions` của case đang chọn; không suy diễn kind ngoài payload, không hard-code danh sách kind | IsoCaseForm | `test_artifact.py:22-30`; F-109 |
| BR-19 | Gợi ý model chỉ cố vấn; chỉ đổi binding khi người dùng bấm duyệt (`PUT /models/bindings` với `if_revision`) | Mục "Gợi ý model" | F-113 AC-10/BR-6; F-072 BR-8 |
| BR-20 | Trạng thái mới dùng `StateView`, control lấy từ `src/ui`, không literal màu, nhãn tiếng Việt, và có đường bàn phím tương đương kéo-thả | Toàn bộ bề mặt F-121 | F-073 AC-19/AC-23; F-070 BR-3; F-071 BR-5 |
| BR-21 | UI không tự ghi settings/bindings, không gọi LLM; mọi thay đổi đi qua API hiện có (loopback token) | UI F-121 | F-113 BR-6; F-073; AGENTS.md |

## Testing Strategy

Oracle đề xuất (UI `node --test`, cwd `apps/desktop-ui`, mock fetch; QA chốt danh sách cuối):

- `apps/desktop-ui/tests/suite_workbench.test.ts` (mới) — AC-26, AC-27, AC-28, AC-32: node "Bộ test" (loading/empty/error + retry), thứ tự case theo `order_no`, kéo-thả/control bàn phím gọi `POST /suites/{id}/cases`, "Run Suite" gọi `POST /suites/{id}/run` (khoá khi đang chạy, suite rỗng vô hiệu, lỗi + thử lại), dùng `StateView`/`src/ui`.
- `apps/desktop-ui/tests/assertion_badge.test.ts` (mới) — AC-29: badge theo kind/count từ `payload_json.assertions` (gồm kind mới), case không assertion hiện "Chưa có assertion", đổi theo case đang chọn.
- `apps/desktop-ui/tests/model_recommendations.test.ts` (mới) — AC-30, AC-31: gọi `GET /models/recommendations`, câu gợi ý + lý do, `suggestions=[]` rỗng, lỗi/401 + thử lại, duyệt gọi `PUT /models/bindings` với `if_revision`, 409/422 không báo đã áp dụng.
- Regression/gates: `npx tsc --noEmit` và `node --test` (các file trên) trong `apps/desktop-ui`; `node scripts/check-tokens.mjs`; mọi AC không cần Rust/pytest backend.
