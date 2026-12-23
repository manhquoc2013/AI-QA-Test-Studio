---
module-id: M-032
module-name: "Test Suite & Assertion Library"
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
depends-on: [M-002, M-011, M-020]
features: [F-108, F-109]
sources: [module-brief.md, TRI-1797929801218-4563.json, ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.1, phu-luc-P9 §4, F-106 feature-brief (M-002), F-121 feature-brief (M-020), services/agent-orchestrator/app/schemas/test_artifact.py:22]
---

# Lean Spec — M-032 Test Suite & Assertion Library

## Scope & Non-goals
- In scope: F-108 bọc repository suite của M-002/F-106 (schema v10) bằng `app/suites/` + router `/suites*` (CRUD, membership, `POST /suites/{id}/run` → `CampaignService.design`); F-109 mở rộng `Assertion`/`AssertionKind` và gom codegen `case`/`script`/`api_test`/`pom_codegen` về một thư viện assertion chung.
- Non-goals: schema/migration mới (F-106 sở hữu v10); UI Test Explorer/badge (F-121); `scenario.py`/coverage (F-107); vòng đời campaign/runner (M-012/M-013); thực thi assertion trong runner Rust.

## Actors & Flows
- Actors: operator (API sau loopback token); UI F-121 (consumer `GET /projects/{id}/suites`, `POST /suites/{id}/cases`, `POST /suites/{id}/run`); generator pipeline M-011 (consumer `Assertion`); `CampaignService` (in-process).
- Main: tạo suite → thêm case theo `order_no` → `POST /suites/{id}/run` trả `campaign_id` (`designed`) → luồng campaign hiện có chạy tiếp. Generator sinh `Assertion` → browser (`script.py`/`pom_codegen.py`) hoặc API (`api_test.py`) phát assert từ cùng bảng ánh xạ.
- Alternate: dự án chưa có suite (`items: []`); thêm case append sau max `order_no`; reorder toàn bộ membership (0..n-1); assertion kind cũ (`text`/`status`) vẫn validate/render như cũ.
- Error: thiếu token ⇒ 401 trước SQL; suite/case lạ hoặc khác project ⇒ 404; tên trùng ⇒ 409; payload/case/reorder/suite-rỗng sai ⇒ 422 typed `{code,...}` + 0 row đổi/0 campaign; kind ngoài enum hoặc `expected` sai dạng ⇒ `ValidationError`/từ chối typed, 0 dòng code.

## Acceptance Index
| Feature | Criteria | Unhappy-path taxonomy |
|---|---|---|
| F-108 TestSuite Entity & Suite Runs | AC-1..AC-6 (Must) | AC-1 not-found/empty; AC-2 conflict→409 + cascade + foreign→404; AC-3 duplicate/invalid/atomic rollback; AC-4 `empty_suite`/not-found; AC-5 auth 401/limits/leak; AC-6 regression compat |
| F-109 Reusable Assertion Library | AC-7..AC-12 (Must) | AC-7 invalid kind/legacy compat; AC-8 malformed expected/injection; AC-9 unsupported kind on browser; AC-10 unsupported kind on API; AC-11 legacy pinned; AC-12 regression compat |

## Business Rules & NFRs
- BR-1: Suite thuộc đúng một project; mọi thao tác truyền `project_id` guard, id project khác ⇒ 404 (đóng TM-1 của F-106). Nguồn: F-106 BR-3/AC-23; F-121.
- BR-2: Membership case cùng project, all-or-nothing, append sau max `order_no`; reorder liệt kê đủ membership hiện có đúng 1 lần (0..n-1). Nguồn: F-106 AC-22/AC-23; report §4.1.
- BR-3: `POST /suites/{id}/run` chỉ tạo campaign `designed` với case theo `order_no` qua `CampaignService.design`; suite rỗng ⇒ 422 `empty_suite`; lặp lại tạo campaign mới. Nguồn: report §4.1; F-121 AC-28.
- BR-4: `Assertion.kind` giữ 5 kind cũ (`visible`,`text`,`url`,`status`,`schema`) + thêm `equals`,`contains`,`status_code`,`json_path`,`count`,`regex`; field vẫn `kind`/`target`/`expected`. Nguồn: report §4.1; `test_artifact.py:22`.
- BR-5: Một bảng ánh xạ assertion duy nhất cho mọi codegen; literal escape qua `repr`/`comment_safe` + `ast.parse`/`assert_no_injected_nodes` (D6). Nguồn: report §4.1; F-039 AC-22.
- NFR-1 Security (confidentiality/validation): route `/suites*` sau `_require_settings_token` (401 trước DB); `criteria_json` ≤ 16 KiB, `name` ≤ 200 ký tự, `description` ≤ 2000 ký tự; không echo/log payload. Nguồn: F-106 TM-1/TM-2; `runs_router.py`.
- NFR-2 Compatibility (backward): 0 migration/DDL, `SCHEMA_VERSION` giữ 10; case/suite legacy byte-identical; 0 dependency runtime mới. Nguồn: F-106 AC-25; M-011 AC-15.
- NFR-3 Reliability (atomicity): mọi ghi là một transaction qua single-writer queue; lỗi giữa chừng ⇒ 0 row đổi. Nguồn: repository.py; M-002 BR-1.
- NFR-4 Quality gates: `python -m pytest` (cwd `services/agent-orchestrator`), `python -m ruff check app tests`, `python scripts/check_layers.py` xanh. Nguồn: AGENTS.md.

## Constraints & Data/Permission Boundaries
- Bảng `test_suites` (id, project_id, name, description, criteria_json, created_at, updated_at; UNIQUE(project_id,name)) + `suite_cases` (suite_id, case_id, order_no) do F-106 sở hữu (v10); M-032 chỉ đọc/ghi qua repository.
- Mọi route ghi `/suites*` cần loopback token (operator); generator thuần tất định không network/DB/clock; không chạm `WS_EVENT_NAMES`, route hiện có hay `knowledges/` (D-10).
- `Assertion` nằm trong `test_cases.payload_json` đã lưu — phải tương thích ngược; assert gắn theo case (một case = một Then step), UI đọc `payload_json.assertions`.

## Open Decisions
- OD-1: Tên field `kind` (giữ, không đổi thành `type`) và việc `text`≡`equals`, `status`≡`status_code` — owner engineering-solution-designer; BA chốt vì tương thích ngược F-121/`payload_json`.
- OD-2: Route bổ sung `PATCH/DELETE /suites/{id}`, `PUT/DELETE /suites/{id}/cases` và shape body run — owner engineering-solution-designer; phải giữ `GET /projects/{id}/suites`, `POST /suites/{id}/cases` `{project_id,case_ids}`, `POST /suites/{id}/run` `campaign_id` khớp F-121.
- OD-3: Định dạng gợi ý kiểu assertion trên Then step cho `case.py` — owner engineering-solution-designer; BA đề xuất hàm phân loại thuần từ `text`/`element_id`/`expected`, giữ nguyên output legacy.
- OD-4: Tên module/hàm của thư viện assertion chung và mã lỗi typed cho từ chối — owner engineering-solution-designer.
- OD-5: "Tái dùng giữa các dự án" (report §4.1) mâu thuẫn ràng buộc F-106 case cùng project — owner business-analyst/F-106; BA chốt suite không chia sẻ membership xuyên project, tái dùng bằng tạo lại/copy theo project.
