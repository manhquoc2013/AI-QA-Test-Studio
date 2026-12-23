---
module: M-020
feature: F-121
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-23T02:00:00Z
sources: [feature-brief.md, docs/intel/_intake/TRI-1797929801218-4563.json, phu-luc-P9 §2 §3 §7, F-106 feature-brief, F-113 feature-brief, F-073 feature-brief, apps/desktop-ui/src/App.tsx, components/workbench/TestTree.tsx, components/workspace/IsoCaseForm.tsx, components/settings/sections.ts, api/runs.ts, api/models.ts, app/schemas/test_artifact.py:22-30]
features: [F-121]
---

## Phạm vi & Non-goals
- **F-121 Test Suite & Assertion Workbench UI (medium, local):** mặt UI desktop trong `apps/desktop-ui` cho mục tiêu 1 và mục tiêu 5 đợt P9: node "Bộ test" trong Test Explorer (`GET /projects/{id}/suites`, case theo `order_no`); kéo-thả case vào suite (`POST /suites/{id}/cases`, có đường bàn phím); nút "Run Suite" (`POST /suites/{id}/run` → Campaign, mở ở Runs); badge assertion trong form ISO 29119 theo kind/số lượng từ `payload_json.assertions`; mục "Gợi ý model" trong Configuration Center (`GET /models/recommendations`, duyệt một click qua `PUT /models/bindings`).
- **Non-goals:** API `/suites*` và chạy suite (M-032/F-108); bảng/repository suite, migration v10 (M-002/F-106); thư viện assertion, `AssertionKind`, codegen (M-032/F-109); engine gợi ý model, ngưỡng `models.recommend.*`, route recommendations (M-034/F-113); CRUD/tạo/xoá/sắp xếp suite bằng tay trên UI (OD-1); xuất tài liệu ISO 29119 (M-033/F-110); sửa shell/token/popup (F-070..F-072); entity/bảng/route backend/dependency mới; gọi LLM từ UI; copy `knowledges/` (D-10).
## Actors & Flows
- **Actors:** operator cục bộ (loopback token, người dùng desktop duy nhất); Test Explorer (left pane `components/workbench/TestTree.tsx` + `App.tsx`); `IsoCaseForm` (form ISO 29119); Configuration Center (popup F-072); API tiêu thụ: M-032/F-108 (`/suites*`), M-034/F-113 (`GET /models/recommendations`), F-059 (`PUT /models/bindings`).
- **Main:** chọn dự án → node "Bộ test" tải suite của dự án, mở suite thấy case theo `order_no` → kéo case thả vào suite (hoặc control "Thêm vào bộ test") → `POST /suites/{id}/cases` → tải lại → chọn suite, bấm "Run Suite" → `POST /suites/{id}/run` → mở campaign ở Runs → chọn case → `IsoCaseForm` hiện badge assertion → mở Cấu hình, mục "Gợi ý model" đọc `GET /models/recommendations`, render câu gợi ý → bấm duyệt → `PUT /models/bindings` (`if_revision`) → báo cập nhật và làm mới mục.
- **Alternate:** dự án chưa có suite ⇒ rỗng kèm hướng dẫn; suite rỗng ⇒ "Run Suite" bị vô hiệu kèm lý do; case không có assertion ⇒ dấu "Chưa có assertion"; `suggestions=[]` ⇒ trạng thái rỗng; case đã ở trong suite ⇒ server từ chối/không nhân bản, UI không tự thêm.
- **Error:** tải suite/case lỗi ⇒ `StateView` error + "Thử lại" gọi lại đúng request; `POST /suites/{id}/cases` 4xx/5xx ⇒ case không xuất hiện trong suite, báo lỗi + thử lại; `POST run` lỗi ⇒ báo lỗi, không tự gửi lại, nút mở lại; `GET /models/recommendations` 401/lỗi ⇒ trạng thái lỗi + thử lại; duyệt gợi ý 409 `stale_revision`/422 ⇒ báo lỗi rõ, không báo đã áp dụng; không có trạng thái màn hình trắng.
## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-121 Test Suite & Assertion Workbench UI | medium | AC-26 (empty dự án; lỗi tải + retry; thứ tự `order_no`); AC-27 (API từ chối 4xx/5xx; case đã trong suite; đường bàn phím); AC-28 (suite rỗng; double-submit; run lỗi); AC-29 (case không assertion; kind mới; đổi case); AC-30 (`suggestions=[]`; 401; lỗi + retry); AC-31 (409 stale_revision; 422); AC-32 (trạng thái tự viết; literal màu; bàn phím/nhãn) |
## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-16 | Node "Bộ test" chỉ đọc từ API suite của dự án đang chọn; không giữ bản sao suite ngoài lần tải từ server | 0 state suite cục bộ ngoài cache tải lại | phu-luc-P9 §2; F-106 |
| BR-17 | Thêm case vào suite chỉ qua `POST /suites/{id}/cases`; UI không thêm lạc quan trước khi API xác nhận | chỉ hiện sau response 2xx | F-106 AC-23 |
| BR-18 | Badge assertion đọc đúng `payload_json.assertions` của case đang chọn; không suy diễn/hard-code kind | 1 badge/kind có mặt; 0 kind bịa | `test_artifact.py:22-30`; F-109 |
| BR-19 | Gợi ý model chỉ cố vấn; chỉ đổi binding khi người dùng duyệt (`PUT /models/bindings`, `if_revision`) | 0 write trước khi bấm duyệt | F-113 AC-10/BR-6; F-072 BR-8 |
| BR-20 | Trạng thái mới dùng `StateView`, control từ `src/ui`, không literal màu, nhãn tiếng Việt, đường bàn phím tương đương kéo-thả | 0 markup trạng thái tự viết; 0 literal màu mới | F-073 AC-19/AC-23; F-070 BR-3; F-071 BR-5 |
| BR-21 | UI không tự ghi settings/bindings, không gọi LLM; mọi thay đổi qua API hiện có (loopback token) | 0 call LLM; 0 ghi ngoài PUT bindings | F-113 BR-6; AGENTS.md |
| NFR-1 | Accessibility — bề mặt mới tới được bằng bàn phím, nhãn tiếng Việt, tương phản đạt | `check-tokens` 0 vi phạm; Tab tới mọi control | F-073 AC-23/AC-24 |
| NFR-2 | Reliability — một yêu cầu chạy suite tối đa một lần đang chờ, mọi nhánh có trạng thái cuối | ≤1 POST pending; 0 màn hình trắng | F-073 BR-12/BR-13 |
| NFR-3 | Compatibility/Performance — không dependency runtime mới, không route backend mới, typecheck sạch | 0 package mới; `tsc --noEmit` exit 0 | AGENTS.md; module-brief |
## Ràng buộc & Ranh giới dữ liệu/Quyền
- Biên sửa: `apps/desktop-ui/src/components/workbench/TestTree.tsx` (hoặc component mới cùng thư mục), `components/workspace/IsoCaseForm.tsx`, `components/settings/{sections.ts,ConfigurationCenter.tsx}` (hoặc component mới), `api/{runs,models}.ts` (+ client suite mới `api/suites.ts`), `App.tsx`, `apps/desktop-ui/tests/**`; không chạm backend Python/Rust, `app/schemas/test_artifact.py` (F-109), `app/storage/migrations.py` (F-106), `app/suites/**` (F-108), `app/llm/**` (F-113), `src/ui/**` (F-070) ngoài import.
- Dữ liệu: 0 bảng/migration/settings key mới; chỉ đọc/ghi qua `GET /projects/{id}/suites`, `POST /suites/{id}/cases`, `POST /suites/{id}/run`, `GET /models/recommendations`, `PUT /models/bindings`; decode `test_cases.payload_json` ở client để lấy `assertions`.
- Quyền: mọi route sau loopback token gate; UI không lưu secret; 401 ⇒ trạng thái lỗi có thử lại; duyệt gợi ý là hành động tường minh của operator.
- Hợp đồng khoá: `TestCaseRow`/`_CASE_KEYS` không đổi; 5 khoá `models.bindings` không đổi; `WS_EVENT_NAMES` không đổi; không sửa module đã phát hành ngoài seam nêu.
## Open Decisions
- **OD-1** — Tạo/đổi tên/xoá suite, xếp lại thứ tự case bằng tay trong UI: phu-luc-P9 §2 chỉ nêu node "Bộ test", kéo-thả case vào suite, nút Run Suite; báo cáo rà soát 2026-12-22 không có trong checkout. Mặc định F-121 không làm (CRUD qua API M-032/F-108). Owner: software-project-manager / product owner.
- **OD-2** — `[CẦN BỔ SUNG: shape HTTP thật của GET /projects/{id}/suites, POST /suites/{id}/cases, POST /suites/{id}/run]` — brief M-032/F-108 còn placeholder; mặc định `{items:[{id,name,description,case_count,cases:[{case_id,order_no}]}]}`, body `{project_id, case_ids:[...]}` (F-106 AC-23), run trả campaign có `run_id`/`campaign_id`. Owner: BA M-032/F-108 + solution designer.
- **OD-3** — `[CẦN BỔ SUNG: danh sách AssertionKind mở rộng của F-109]` — brief F-109 còn placeholder; mặc định UI render mọi `kind` có trong `payload_json.assertions` (kèm `visible/text/url/status/schema` hiện có), không hard-code enum. Owner: BA M-032/F-109 + solution designer.
- **OD-4** — Vị trí/cơ chế nạp mục "Gợi ý model": mặc định thêm mục riêng "Gợi ý model" trong popup Cấu hình (F-072, `sections.ts`), đọc khi mở mục, duyệt bằng `PUT /models/bindings` (F-059) với `if_revision` từ bindings hiện có. Owner: solution designer.
