---
module-id: M-032
module-name: "Test Suite & Assertion Library"
stage: engineering-business-analyst
output: lean
verdict: Pass
revision: 3
generated-at: 2026-12-23T00:00:00Z
depends-on: [M-002, M-011, M-020]
features: [F-108, F-109]
sources: [module-brief.md, TRI-1797929801218-4563.json, ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.1, phu-luc-P9 §4, F-106 feature-brief (M-002), F-121 feature-brief + design OD-2 (M-020), design/00-design-plan.md DR-1/DR-2, security/03-threat-model.md, qa/07-qa-report-w1.md, services/agent-orchestrator/app/schemas/test_artifact.py:22]
delta: "QA wave-1 rework: empty_suite 422→409 (khớp F-121 design OD-2); bỏ sub-case AC-4 bất khả đạt do FK CASCADE; thêm NFR-5 độ trễ GET suites; chốt grammar Then step theo DR-2; thêm body cap 256 KiB/413, case_ids ≤1000, ownership trong write_tx, node-check API codegen, run_ids[]; bổ sung project_id trong run response khớp F-121 design OD-2; OD-3 nêu rõ oracle AC-4 còn pin 422; thêm OD-6 nêu oracle AC-11 dùng hint `:` lệch DR-2 (qa-engineer cập nhật)."
---

# Lean Spec — M-032 Test Suite & Assertion Library

## Scope & Non-goals
- In scope: F-108 bọc repository suite của M-002/F-106 (schema v10) bằng `app/suites/` + router `/suites*` (CRUD, membership, `POST /suites/{id}/run` → `CampaignService.design`); F-109 mở rộng `Assertion`/`AssertionKind` và gom codegen `case`/`script`/`api_test`/`pom_codegen` về một thư viện assertion chung.
- Non-goals: schema/migration mới (F-106 sở hữu v10); UI Test Explorer/badge (F-121); `scenario.py`/coverage (F-107); vòng đời campaign/runner (M-012/M-013); thực thi assertion trong runner Rust.

## Actors & Flows
- Actors: operator (API sau loopback token); UI F-121 (consumer `GET /projects/{id}/suites`, `POST /suites/{id}/cases`, `POST /suites/{id}/run`); generator pipeline M-011 (consumer `Assertion`); `CampaignService` (in-process).
- Main: tạo suite → thêm case theo `order_no` → `POST /suites/{id}/run` trả `campaign_id`, `project_id` + `run_ids: []` (`designed`) → luồng campaign hiện có chạy tiếp. Generator sinh `Assertion` → browser (`script.py`/`pom_codegen.py`) hoặc API (`api_test.py`) phát assert từ cùng bảng ánh xạ.
- Alternate: dự án chưa có suite (`items: []`); thêm case append sau max `order_no`; reorder toàn bộ membership (0..n-1); assertion kind cũ (`text`/`status`) vẫn validate/render như cũ.
- Error: thiếu token ⇒ 401 kèm `WWW-Authenticate: Bearer` trước SQL; body > 256 KiB ⇒ 413 `payload_too_large` trước parse; suite/case lạ hoặc khác project ⇒ 404; tên trùng/case đã ở suite ⇒ 409; suite rỗng khi run ⇒ 409 `empty_suite`; payload/case/reorder sai ⇒ 422 typed `{code, message}` (+`field`) + 0 row đổi/0 campaign; kind ngoài enum hoặc `expected` sai dạng ⇒ `ValidationError`/từ chối typed, 0 dòng code.

## Acceptance Index
| Feature | Criteria | Unhappy-path taxonomy |
|---|---|---|
| F-108 TestSuite Entity & Suite Runs | AC-1..AC-6 (Must) | AC-1 not-found/empty; AC-2 conflict→409 + cascade + foreign→404; AC-3 duplicate/invalid/atomic rollback + ownership in-tx; AC-4 `empty_suite`→409/not-found; AC-5 auth 401/body 413/limits/leak; AC-6 regression compat |
| F-109 Reusable Assertion Library | AC-7..AC-12 (Must) | AC-7 invalid kind/legacy compat; AC-8 malformed expected/injection/regex>1024; AC-9 unsupported kind on browser; AC-10 unsupported kind on API/node-check; AC-11 legacy pinned; AC-12 regression compat |

## Business Rules & NFRs
- BR-1: Suite thuộc đúng một project; mọi thao tác truyền `project_id` guard, id project khác ⇒ 404 (đóng TM-1 của F-106). Nguồn: F-106 BR-3/AC-23; F-121; SEC-M032-03.
- BR-2: Membership case cùng project, all-or-nothing trong một `write_tx` (xác minh suite + từng case theo project bên trong transaction), append sau max `order_no`; reorder liệt kê đủ membership hiện có đúng 1 lần (0..n-1); xoá case ⇒ FK CASCADE gỡ membership. Nguồn: F-106 AC-22/AC-23; report §4.1; SEC-M032-03.
- BR-3: `POST /suites/{id}/run` chỉ tạo campaign `designed` với case theo `order_no` qua `CampaignService.design`, trả `campaign_id`, `project_id` + `run_ids: []`; suite rỗng ⇒ 409 `empty_suite` (khớp F-121 design OD-2); lặp lại tạo campaign mới. Nguồn: report §4.1; F-121 AC-28/design OD-2.
- BR-4: `Assertion.kind` giữ 5 kind cũ (`visible`,`text`,`url`,`status`,`schema`) + thêm `equals`,`contains`,`status_code`,`json_path`,`count`,`regex`; field vẫn `kind`/`target`/`expected`. Nguồn: report §4.1; `test_artifact.py:22`; DR-2.
- BR-5: Một bảng ánh xạ assertion duy nhất cho mọi codegen; literal escape qua `repr`/`comment_safe` + `ast.parse`/`assert_no_injected_nodes` với import allow-list theo family (browser `{pytest,playwright,pages,re}`, API `{os,httpx,re}`). Nguồn: report §4.1; F-039 AC-22; SEC-M032-04/05.
- BR-6: Grammar Then step (DR-2, trong `then_step.expected`): `equals:<text>`, `contains:<text>`, `regex:<pattern>`, `visible:<label>`, `count=<int>`, `status_code=<n>`/`status=<n>`, `json_path=<path> == <value>`; không prefix ⇒ legacy `url`/`text`. Nguồn: design DR-2; report §4.1.
- NFR-1 Security (confidentiality/validation): route `/suites*` sau `_require_settings_token` (401 trước DB); body ≤ 256 KiB (413 trước parse), `case_ids` ≤ 1000, `criteria_json` ≤ 16 KiB, `name` ≤ 200 ký tự, `description` ≤ 2000 ký tự; lỗi chỉ `{code, message}` (+`field`), không echo `str(exc)`/payload. Nguồn: F-106 TM-1/TM-2; SEC-M032-01/02/07; `runs_router.py`.
- NFR-2 Compatibility (backward): 0 migration/DDL, `SCHEMA_VERSION` giữ 10; case/suite legacy byte-identical; 0 dependency runtime mới. Nguồn: F-106 AC-25; M-011 AC-15.
- NFR-3 Reliability (atomicity): mọi ghi là một transaction qua single-writer queue; lỗi giữa chừng ⇒ 0 row đổi. Nguồn: repository.py; M-002 BR-1.
- NFR-4 Quality gates: `python -m pytest` (cwd `services/agent-orchestrator`), `python -m ruff check app tests`, `python scripts/check_layers.py` xanh. Nguồn: AGENTS.md.
- NFR-5 Performance: `GET /projects/{id}/suites` với ≤ 50 suite / ≤ 500 membership trên SQLite cục bộ (1+N truy vấn repository) phản hồi p95 ≤ 200 ms; vượt ngưỡng ⇒ gộp truy vấn hoặc phân trang. Nguồn: design plan "Risks and open decisions" (BA chốt).

## Constraints & Data/Permission Boundaries
- Bảng `test_suites` (id, project_id, name, description, criteria_json, created_at, updated_at; UNIQUE(project_id,name)) + `suite_cases` (suite_id, case_id, order_no) do F-106 sở hữu (v10); M-032 chỉ đọc/ghi qua repository; FK CASCADE khi xoá case gỡ membership nên không có trạng thái membership chéo project.
- Mọi route ghi `/suites*` cần loopback token (operator); generator thuần tất định không network/DB/clock; không chạm `WS_EVENT_NAMES`, route hiện có hay `knowledges/` (D-10).
- `Assertion` nằm trong `test_cases.payload_json` đã lưu — phải tương thích ngược; assert gắn theo case (một case = một Then step), UI đọc `payload_json.assertions`.

## Open Decisions
- OD-1: `Assertion` giữ field `kind` (không đổi thành `type`) và `text`≡`equals`, `status`≡`status_code` — owner engineering-solution-designer; BA chốt vì tương thích ngược F-121/`payload_json` (khớp DR-2).
- OD-2: `POST /suites/{id}/run` phải trả thêm `run_ids: []` để khớp F-121 design OD-2 (`run_ids[0]` để mở Runs) trong khi DR-1 chưa liệt kê — owner engineering-solution-designer; BA chốt `run_ids: []` vì campaign `designed` chưa spawn run.
- OD-3: DR-1 line 30 còn ghi `empty_suite` 422 và QA oracle AC-4 (`test_m032_suite_entity_api.py:455-461`) còn pin 422 — owner engineering-solution-designer + qa-engineer cập nhật theo 409 đã chốt ở AC-4/BR-3.
- OD-4: "Tái dùng giữa các dự án" (report §4.1) mâu thuẫn ràng buộc F-106 case cùng project — owner business-analyst/F-106; BA chốt suite không chia sẻ membership xuyên project, tái dùng bằng tạo lại/copy theo project.
- OD-5: F-121 design OD-2 trả `POST /suites/{id}/cases` 201 `{suite_id, items}` còn DR-1 trả suite object 200 — owner engineering-solution-designer; BA chấp nhận cả hai trong AC-3 (200/201, có `case_id`/`order_no`) miễn F-121 đọc được danh sách case.
- OD-6: QA oracle AC-11 (`test_m032_assertion_library.py:402-419`) dùng hint `count:3`/`status_code:200`/`json_path:data.id=42` trong khi DR-2 chốt `count=<int>`/`status_code=<n>`/`json_path=<path> == <value>` — owner qa-engineer cập nhật input `_single_then_doc` theo DR-2/AC-11; BA giữ grammar DR-2.
