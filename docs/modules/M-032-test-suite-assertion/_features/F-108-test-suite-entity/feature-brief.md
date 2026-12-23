---
id: F-108
name: TestSuite Entity & Suite Runs
slug: test-suite-entity
module-id: M-032
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:01:40Z
last-updated: 2026-12-23T05:53:02Z
locked-fields: []
version: 3
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/suites/router.py
  - services/agent-orchestrator/app/suites/service.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py
  - services/agent-orchestrator/tests/test/test_suites_api.py
---
# Feature: TestSuite Entity & Suite Runs

## Description

Đưa thực thể "bộ test" (TestSuite) lên tầng HTTP: bảng `test_suites` + `suite_cases` và các hàm repository đã có sẵn từ M-002/F-106 (schema v10, `create_suite`/`get_suite`/`list_suites`/`update_suite`/`delete_suite`/`add_suite_case`/`remove_suite_case`/`reorder_suite_cases`); F-108 bọc chúng bằng package `app/suites/` và router `/suites*` mount sau cổng token loopback của `app/api/server.py`: CRUD suite theo project, thêm/gỡ/đổi thứ tự case (`POST /suites/{id}/cases`, `DELETE /suites/{id}/cases/{case_id}`, `PUT /suites/{id}/cases`), và `POST /suites/{id}/run` tạo Campaign `designed` từ đúng danh sách case của suite qua `CampaignService.design` (tái dùng `campaigns/service.py`). Shape `GET /projects/{project_id}/suites` (`{items:[{id, project_id, name, description, criteria_json, created_at, updated_at, case_count, cases:[{case_id, order_no}]}]}`, `case_count == len(cases)`) và `POST /suites/{id}/run` (`campaign_id`, `project_id`, `run_ids: []`) phải khớp consumer M-020/F-121 (AC-26/27/28, design OD-2).

## Business Intent

Cho phép người dùng lưu một "bộ test" tái dùng giữa các lượt chạy thay vì mỗi lần chạy phải chọn lại case, và chạy cả bộ bằng một thao tác tạo campaign ghim đúng tập case đó; đóng nửa đầu khoảng trống mục tiêu 1 của báo cáo rà soát 2026-12-22 mà không đổi schema v10 (F-106) hay vòng đời campaign hiện có.

## Flow Summary

Luồng chính: operator tạo suite (`POST /projects/{project_id}/suites`) → thêm case theo thứ tự (`POST /suites/{id}/cases` body `{project_id, case_ids}`) → `POST /suites/{id}/run` → server đọc suite, gọi `CampaignService.design(project_id, case_ids)` với case theo `order_no`, trả `{campaign_id, project_id, status:"designed", case_count, case_ids, run_ids: []}` → UI F-121 mở campaign đó ở khu vực Runs và luồng campaign hiện có chạy tiếp. Luồng phụ: list suite khi dự án chưa có suite trả `items: []`; gỡ case khỏi suite; `PUT /suites/{id}/cases` đổi thứ tự toàn bộ membership; PATCH đổi tên/mô tả/`criteria_json`. Luồng lỗi: thiếu token ⇒ 401 trước mọi câu SQL; body > 256 KiB ⇒ 413 `payload_too_large` trước parse; suite/case không tồn tại hoặc thuộc project khác ⇒ 404 (0 row đổi); tên trùng trong cùng project hoặc case đã ở suite ⇒ 409; payload sai (field lạ, tên rỗng, `criteria_json` không phải object hoặc quá 16 KiB, `case_ids` rỗng/quá 1000/trùng/khác project, reorder lệch membership) ⇒ 422 typed `{code, message}` + 0 row đổi; suite rỗng khi run ⇒ 409 `empty_suite` + 0 campaign.

## Acceptance Criteria

- AC-1 (Must): Given project P tồn tại và chưa có suite, when gọi `POST /projects/{project_id}/suites` body `{name, description?, criteria_json?}` rồi `GET /projects/{project_id}/suites` và `GET /suites/{suite_id}`, then tạo trả 201 kèm `{id, project_id, name, description, criteria_json, created_at, updated_at}` (ghi bảng `test_suites`, `criteria_json` mặc định `{}`); list trả `{items:[...]}` mỗi suite có đủ `{id, project_id, name, description, criteria_json, created_at, updated_at, case_count, cases:[{case_id, order_no}]}` (item case có thể kèm `suite_id`), `case_count == len(cases)`, cases sắp theo `order_no, case_id`, thứ tự list theo `created_at, id` (khớp F-121 AC-26 + design OD-2); suite mới có `case_count=0, cases=[]`; project không tồn tại ⇒ 404, project tồn tại nhưng chưa có suite ⇒ 200 `items: []`; suite id không tồn tại hoặc thuộc project khác ⇒ 404. [nguồn: "CRUD suite"; "tổng hợp được case theo bộ test tương ứng, tái dùng giữa các lượt chạy và giữa các dự án."] [derived: mã 201, shape list theo F-121 design OD-2, `case_count == len(cases)`]
- AC-2 (Must): Given suite S của project P, when gọi `PATCH /suites/{id}` body `{project_id, name?, description?, criteria_json?}` hoặc `DELETE /suites/{id}?project_id=P`, then PATCH cập nhật đúng các trường gửi (ít nhất 1 trường), giữ `id`/`project_id`/`created_at`, bump `updated_at`, trả suite sau cập nhật; trùng `name` với suite khác cùng P ⇒ 409 theo UNIQUE `(project_id, name)`, 0 row đổi; DELETE trả 200 kèm `{deleted: suite_id}`, xoá suite + membership (FK CASCADE) nhưng không xoá test case/story/scenario, GET sau đó 404; suite không tồn tại hoặc `project_id` lệch ⇒ 404, 0 row đổi; body rỗng, field lạ, `name` rỗng/toàn khoảng trắng, `criteria_json` không phải object ⇒ 422 typed; mọi lệnh PATCH/DELETE/GET-một-suite luôn truyền `project_id` vào repository (đóng TM-1 của F-106). [nguồn: "CRUD suite"] [derived: route PATCH/DELETE, mã 409/422, luôn truyền project_id guard theo TM-1]
- AC-3 (Must): Given suite S của P có case C1, C2 (`order_no` 0,1) và case C3 của P, when gọi `POST /suites/{id}/cases` body `{project_id, case_ids:[...]}`, `DELETE /suites/{id}/cases/{case_id}?project_id=P` và `PUT /suites/{id}/cases` body `{project_id, case_ids:[...]}`, then POST thêm all-or-nothing theo đúng thứ tự gửi, append sau max `order_no` hiện có, trả 200/201 kèm danh sách case cập nhật (suite object hoặc `{suite_id, items:[...]}`, có `case_id`/`order_no`); mọi kiểm tra ownership của suite và từng `case_id` theo `project_id` nằm trong cùng một transaction `write_tx` (không tin id từ router, SEC-M032-03); trùng case trong request, case đã ở suite, case không tồn tại hoặc thuộc project khác, `case_ids` rỗng/không phải mảng chuỗi/> 1000 phần tử ⇒ 422/409 typed + 0 membership thêm; DELETE gỡ đúng 1 membership, membership không có ⇒ 404; PUT reorder chỉ thành công khi `case_ids` liệt kê đủ mọi case hiện có đúng 1 lần (ghi `order_no` 0..n-1), lệch ⇒ 422 + 0 row đổi; suite lạ hoặc project lệch ⇒ 404. [nguồn: "`POST /suites/{id}/cases` (thêm/bỏ case, sắp thứ tự)"; F-121 AC-27 body `{project_id, case_ids}`] [derived: tách route DELETE/PUT cho gỡ và reorder; append sau max order_no; transaction ownership theo SEC-M032-03; cap `case_ids` 1000]
- AC-4 (Must): Given suite S của P có case theo `order_no` (ví dụ C3, C1, C2) và suite rỗng E, when gọi `POST /suites/{id}/run` body tùy chọn `{project_id}`, then gọi `CampaignService.design(project_id, case_ids)` với đúng danh sách case theo `order_no, case_id`, trả 201 `{campaign_id, project_id, status:"designed", case_count, case_ids, run_ids: []}` (campaign `designed` chưa spawn run nên `run_ids` rỗng; F-121 design OD-2/AC-28 đọc `campaign_id`/`run_ids` để mở ở Runs); campaign ở trạng thái `designed`, không tự `start`, không spawn runner; E ⇒ 409 typed `empty_suite`, 0 campaign; suite lạ hoặc project lệch ⇒ 404, 0 campaign; membership luôn cùng project và tự gỡ khi case bị xoá (FK CASCADE) nên run chỉ đọc case hiện có của suite; gọi lại 2 lần ⇒ 2 campaign khác id. [nguồn: "`POST /suites/{id}/run` → tạo Campaign từ danh sách case của suite (tái dùng `campaigns/service.py`)."; F-121 AC-28 + design OD-2] [derived: chỉ `design` không `start`; 409 `empty_suite` đồng bộ F-121 design OD-2; `run_ids: []`]
- AC-5 (Must): Given router `/suites*` được mount đúng một lần trong `app/api/server.py` sau `_require_settings_token`, when gọi thiếu/sai token hoặc gửi payload vượt biên, then thiếu token ⇒ 401 kèm `WWW-Authenticate: Bearer` trước mọi câu SQL; body > 256 KiB (có hoặc không `Content-Length`) ⇒ 413 `payload_too_large` trước parse, 0 row ghi; mọi lỗi nghiệp vụ là `HTTPException` với `detail` dict đúng `{code, message}` (422 thêm `field`) theo vocabulary `runs_router`/`settings_router`, không stack trace, không echo `str(exc)` hay giá trị `name`/`description`/`criteria_json`/id nước ngoài đã gửi; `criteria_json` serialize > 16 KiB, `name` > 200 ký tự hoặc rỗng, `description` > 2000 ký tự, `case_ids` > 1000 ⇒ 422 typed + 0 row ghi; response/log không lộ secret ngoài dữ liệu operator gửi. [nguồn: F-106 risk TM-1/TM-2; SEC-M032-01/02/07; runs_router.py gate] [derived: cap 16 KiB/200/2000/256 KiB/1000 là mặc định BA + threat model]
- AC-6 (Must): Given nhánh mã nguồn M-032/F-108, when chạy gate Python, then không có DDL/migration mới (`SCHEMA_VERSION` giữ 10, `migrations.py` không đổi), không đổi bảng/cột/route hiện có hay `WS_EVENT_NAMES`, mọi thao tác suite đọc/ghi qua repository F-106 (không SQL rời trong router/service; thêm `add_suite_cases` giao dịch một `write_tx`), 0 dependency runtime mới, 0 mã copy từ `knowledges/` (D-10); `python -m pytest` (gồm test hiện có M-002/M-011/M-020 và test mới F-108), `python -m ruff check app tests`, `python scripts/check_layers.py` đều xanh. [nguồn: AGENTS.md; F-106 AC-25 "không thêm route API `/suites`" thuộc M-032] [derived: gate set và tương thích ngược]

## In Scope

- Router mới + package `app/suites/` (tên file/hàm do solution designer chốt): CRUD suite, membership, run-suite; mount một lần trong `app/api/server.py` sau loopback token gate.
- Shape API khớp consumer F-121: `GET /projects/{project_id}/suites`, `POST /suites/{id}/cases` body `{project_id, case_ids}`, `POST /suites/{id}/run` trả `campaign_id`, `project_id` + `run_ids` rỗng.
- Validation biên: `criteria_json` object, cap kích thước (TM-2), bounded body read 256 KiB/413 (SEC-M032-02), `project_id` guard nhất quán (TM-1), vocabulary lỗi `{code, message}`.
- Gọi `CampaignService.design` của `campaigns/service.py` (chỉ đọc/tiêu thụ, không sửa).

## Out of Scope

- Schema/migration/bảng `test_suites`/`suite_cases` và repository methods — M-002/F-106 sở hữu (v10 đã có).
- UI Test Explorer, node "Bộ test", kéo-thả, nút "Run Suite", badge assertion — M-020/F-121 sở hữu.
- Vòng đời campaign (`design`/`start`/`resume`/runner) và CLI `campaign_run` — M-012/M-013 sở hữu; F-108 chỉ gọi `design`.
- Thư viện assertion, `Assertion`/`AssertionKind`, codegen — M-032/F-109.
- Chia sẻ membership suite giữa nhiều project (schema F-106 giới hạn suite một project và case cùng project).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator (người dùng cục bộ) | write | Qua API sau loopback token gate; tạo/sửa/xoá suite, quản lý case trong suite, chạy suite thành campaign |
| Workbench UI (M-020/F-121) | consumer | Gọi `GET /projects/{id}/suites`, `POST /suites/{id}/cases`, `POST /suites/{id}/run`; đọc shape `items`/`cases`/`campaign_id`/`run_ids` |
| CampaignService (M-012) | in-process collaborator | Nhận `design(project_id, case_ids)`; F-108 không sửa trạng thái campaign trực tiếp |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|

| `TestSuite` (F-106) | `{id, project_id, name, description, criteria_json, created_at, updated_at}` — `criteria_json` là bộ lọc nguồn dạng JSON object |
| `SuiteCase` (F-106) | `{suite_id, case_id, order_no}` — membership N:N có thứ tự, `order_no` 0..n-1 sau reorder |
| Suite response (API) | `TestSuite` + `case_count` + `cases:[{case_id, order_no}]` (có thể kèm `suite_id`), `case_count == len(cases)` |
| Run response | `{campaign_id, project_id, status:"designed", case_count, case_ids, run_ids: []}` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|

| BR-1 | Suite thuộc đúng một project; mọi thao tác truyền `project_id` guard, id thuộc project khác trả 404 | AC-1, AC-2, AC-3 | F-106 BR-3; TM-1; SEC-M032-03 |
| BR-2 | Membership all-or-nothing trong một `write_tx` (xác minh suite + từng case theo project bên trong transaction), append sau max `order_no`; reorder phải liệt kê đủ membership hiện có đúng 1 lần (0..n-1); xoá case ⇒ FK CASCADE gỡ membership | AC-3 | F-106 AC-22/AC-23; report §4.1; SEC-M032-03 |
| BR-3 | Run suite chỉ tạo campaign `designed` với case theo `order_no` qua `CampaignService.design`; suite rỗng ⇒ 409 `empty_suite` (đồng bộ F-121 design OD-2); lặp lại tạo campaign mới; trả `project_id` + `run_ids: []` | AC-4 | report §4.1; F-121 AC-28/design OD-2 |
| BR-4 | `criteria_json` ≤ 16 KiB, `name` ≤ 200 ký tự, `description` ≤ 2000 ký tự, `case_ids` ≤ 1000, body ≤ 256 KiB (413 trước parse); vi phạm ⇒ 422/413 typed, 0 row ghi | AC-5 | F-106 TM-2; SEC-M032-02 (derived cap) |
| BR-5 | Không DDL/migration mới; mọi ghi qua single-writer queue của repository F-106; lỗi chỉ trả `{code, message}` (+`field`), không echo giá trị gửi/`str(exc)` | AC-5, AC-6 | F-106 AC-25; M-002 BR-1; SEC-M032-07 |

## Testing Strategy

(populated by qa stage)
