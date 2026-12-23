---
id: F-110
name: ISO 29119 Test Document Export
slug: test-doc-export
module-id: M-033
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:01:42Z
last-updated: 2026-12-23T03:05:15Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/export/__init__.py
  - services/agent-orchestrator/app/export/document.py
  - services/agent-orchestrator/app/export/markdown.py
  - services/agent-orchestrator/app/export/ooxml.py
  - services/agent-orchestrator/app/export/pdf.py
  - services/agent-orchestrator/app/api/exports_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/tests/test/test_export_document.py
  - services/agent-orchestrator/tests/test/test_export_formats.py
  - services/agent-orchestrator/tests/test/test_export_route.py
  - services/agent-orchestrator/tests/test/m033_oracle_support.py
---
# Feature: ISO 29119 Test Document Export

## Description

Khi kỹ sư QA cần bàn giao hồ sơ kiểm thử của một project, feature này xuất toàn bộ dữ liệu test
trong DB — `test_stories`, `test_scenarios`, `test_cases` (payload ISO/IEEE 29119: objective,
test_type, priority, preconditions, steps, postconditions), `last_run_status` và tham chiếu bằng
chứng của lượt chạy gần nhất — thành một tài liệu kiểm thử theo cấu trúc ISO/IEC/IEEE 29119-3 ở
bốn định dạng: Markdown (`.md`), Word (`.docx`), PDF (`.pdf`) và Excel (`.xlsx`). Tài liệu gồm
phần Test Case Specification (story → scenario → từng case kèm bảng bước) và phần Test Execution
Results (trạng thái lần chạy gần nhất + tên file bằng chứng hợp lệ trong bundle), sinh tất định từ
dữ liệu DB qua route xuất có xác thực của orchestrator, không sửa dữ liệu và không gọi dịch vụ ngoài.

## Business Intent

Đội QA phải nộp tài liệu kiểm thử theo chuẩn ISO 29119 cho kiểm toán/khách hàng nhưng dữ liệu hiện
chỉ nằm rải rác trong DB và các bundle bằng chứng trên đĩa. Xuất một lần ra bốn định dạng giúp cùng
một nguồn sự thật trở thành hồ sơ bàn giao (đọc, in, lọc trong Excel) mà không phải soạn lại thủ
công và không lệch với test case đã sinh.

## Flow Summary

Main: kỹ sư QA gọi yêu cầu xuất cho một `project_id` + `format` ∈ {md, docx, pdf, xlsx} qua route
xuất của orchestrator (sau `_require_settings_token`) → bộ xuất đọc story/scenario/case theo thứ
tự ổn định từ DB, lấy `last_run_status` và lượt chạy gần nhất, lọc tên file bằng chứng hợp lệ trong
bundle → dựng mô hình tài liệu chung (metadata + Test Case Specification + Test Execution Results +
bảng tổng hợp) → renderer của từng định dạng sinh byte và trả tệp kèm tên + MIME; không ghi DB.

Alternate: project hợp lệ nhưng chưa có test case → vẫn trả tài liệu hợp lệ với tổng 0 case; case
chưa từng chạy → `last_run_status` PENDING và ghi rõ "no run"; case không có bằng chứng hợp lệ →
ghi rõ "no evidence".

Error: thiếu/sai settings token → 401; `project_id` không tồn tại → 404 `not_found`; `format`
không hỗ trợ → bị từ chối kèm mã lỗi, không trả tệp; text chứa ký tự XML/Markdown đặc biệt →
escape đúng để tài liệu vẫn hợp lệ.

## Acceptance Criteria

- AC-1 (Must): Given project có dữ liệu test trong DB, when gọi xuất với mỗi `format` ∈ `md`,
  `docx`, `pdf`, `xlsx`, then nhận về tệp không rỗng đúng định dạng: `.md` là Markdown UTF-8;
  `.docx` là gói ZIP OOXML có `[Content_Types].xml` và `word/document.xml` well-formed; `.xlsx`
  là gói ZIP OOXML có `[Content_Types].xml` và `xl/workbook.xml` well-formed; `.pdf` bắt đầu
  bằng `%PDF-` và chứa text trích xuất được; phản hồi có `Content-Type` và tên tệp mang đúng đuôi
  định dạng. Nguồn: module-brief "Xuất tài liệu kiểm thử ISO 29119 ... sang Markdown, DOCX, PDF,
  XLSX".
- AC-2 (Must): Given project có ≥ 1 story → scenario → test case với payload ISO 29119, when xuất
  ở bất kỳ định dạng nào trong bốn định dạng, then tài liệu chứa đủ cho từng case: mã/id case, tiêu
  đề, objective, `test_type`, `priority`, preconditions, các bước đúng thứ tự (action + expected
  result), postconditions, cùng ngữ cảnh story/scenario; phân nhóm theo cấu trúc Test Case
  Specification của ISO/IEC/IEEE 29119-3, thứ tự ổn định story → scenario → case; text Unicode/tiếng
  Việt giữ nguyên không mojibake. Nguồn: module-brief "từ dữ liệu test case/scenario/evidence";
  MASTER_SPECIFICATION §1 "sinh Test Story → Test Scenario → Test Case (ISO/IEEE 29119)".
- AC-3 (Must): Given case đã có lượt chạy + bundle bằng chứng (F-047) hoặc chưa từng chạy, when
  xuất tài liệu, then phần Test Execution Results nêu cho từng case `last_run_status`, id/thời điểm
  lượt chạy gần nhất và danh sách tên file bằng chứng hợp lệ trong bundle (screenshot/video/trace/
  log) — chỉ tên file tương đối, không đường dẫn tuyệt đối và không nội dung file; case chưa chạy
  hoặc chưa có bằng chứng ghi rõ "no run"/"no evidence"; số đếm tổng hợp theo trạng thái khớp DB.
  Nguồn: Phụ lục P9 dòng M-033 "từ `test_cases`/`test_scenarios`/last_run_status/evidence"; Q-07.
- AC-4 (Must): Given cùng một snapshot DB, when xuất lần lượt cả bốn định dạng (và xuất lại cùng
  định dạng hai lần), then bốn tài liệu có cùng tập case, cùng thứ tự và cùng bảng số đếm trạng
  thái; hai lần xuất cùng định dạng cho cùng nội dung (bỏ qua thời điểm sinh tài liệu).
  [derived: nguồn không nêu tính nhất quán giữa các định dạng — cần để hồ sơ bàn giao không lệch]
- AC-5 (Must): Given yêu cầu xuất với biên đầu vào không hợp lệ, when gọi xuất, then: thiếu/sai
  settings token → 401 không có tệp; `project_id` không tồn tại → 404 với mã lỗi typed và không tạo
  tệp; `format` ngoài bốn định dạng → bị từ chối kèm mã lỗi (không trả tệp hỏng) và không ghi gì
  vào DB; project hợp lệ nhưng 0 test case → không lỗi, trả tài liệu hợp lệ ghi tổng 0 case.
  Nguồn: quy ước `app/api/runs_router.py` (401/404 `not_found`); module-brief "xuất tài liệu kiểm
  thử ... từ dữ liệu test case".
- AC-6 (Must): Given tiêu đề/mô tả/bước của case chứa ký tự đặc biệt (`&`, `<`, `>`, `</w:t>`,
  `]]>`, `|`, xuống dòng, emoji), when xuất ra bốn định dạng, then các phần OOXML vẫn well-formed
  XML, PDF/Markdown không vỡ cấu trúc bảng/heading, và chuỗi gốc hiển thị đúng nguyên văn (đã
  escape khi cần) — dữ liệu người dùng không thể chèn thêm phần tử XML/thẻ HTML vào tài liệu; tài
  liệu không chứa giá trị môi trường hay secret ngoài dữ liệu project. [derived: biên an toàn bắt
  buộc khi tệp được mở bằng Word/Excel/trình duyệt; nguồn không nêu]

## In Scope

- Package sinh tài liệu mới (đề xuất `app/export/`): mô hình tài liệu chung + 4 renderer Markdown,
  DOCX (OOXML), PDF, XLSX (OOXML), dùng dữ liệu đọc từ DB và bundle bằng chứng.
- Route xuất trên orchestrator (gắn trong `app/api/server.py`, sau `_require_settings_token`) trả
  tệp kèm `Content-Type` và tên tệp theo định dạng.
- Đọc `test_stories`/`test_scenarios`/`test_cases`/`execution_runs` và bundle bằng chứng qua
  `verify_bundle_dir` (`app/evidence/store.py`); tổng hợp trạng thái theo case.
- Test Python tại `services/agent-orchestrator/tests/test/` (feature test file do QA wave 1 viết
  test-first).

## Out of Scope

- Nút xuất / màn hình trên desktop UI (workbench) — thuộc M-020; feature này chỉ mở route API.
- Thu video (`evidence.video.enabled`, `record_video_dir`) — M-013/F-118; nhúng `<video>` vào HTML
  report — M-033/F-111.
- Xuất theo suite/suite-case riêng (M-032/F-109) hoặc theo campaign.
- Lưu lịch sử bản xuất vào DB, bảng mới hay migration schema — F-106 v10 không cần đóng góp M-033.
- Bộ tài liệu 29119-3 đầy đủ (Test Policy, Test Plan, Incident Report), ký số/watermark, quản lý
  phiên bản tài liệu.
- CLI verb `qa-studio export`.
- Gửi dữ liệu project cho LLM; đổi hợp đồng tool Rust (`qa-runner-mcp`) hay `ipc.schema.json`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng cục bộ (Q-04) — kỹ sư QA | owner | Gọi xuất tài liệu cho project của mình; không RBAC nhiều người |
| Route xuất orchestrator (`_require_settings_token`) | read | Chỉ đọc DB + bundle bằng chứng; anonymous bị từ chối 401 |
| Bộ xuất tài liệu (đề xuất `app/export/`) | read | Sinh byte trong bộ nhớ; không ghi DB, không sửa bundle |
| Model/LLM | none | Không gọi LLM; xuất tất định từ dữ liệu DB |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| Project | `projects.id` | id/tên project đưa vào metadata đầu tài liệu |
| Test Story / Scenario / Test Case | `test_stories.id` → `test_scenarios.id` → `test_cases.id` | `code`, `title`, `payload_json` (objective, test_type, priority, preconditions, steps, postconditions), `last_run_status` |
| Lượt chạy gần nhất | `execution_runs` theo `case_id`, mới nhất theo `created_at` | `id`, trạng thái, thời điểm |
| Entry bằng chứng hợp lệ | `manifest.json` trong case dir | tên file tương đối theo kind (screenshot/video/trace/log) |
| Tài liệu xuất (tạm) | `(project_id, format)` | byte tệp + tên + MIME; không lưu DB |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Xuất tài liệu chỉ đọc DB + bundle; không tạo/sửa bản ghi DB hay file bằng chứng; không cần bảng/migration mới | AC-1, AC-5 | module-brief; Phụ lục P9 §6.1 |
| BR-2 | Bốn định dạng dùng chung một mô hình tài liệu: cùng tập case, thứ tự story → scenario → case, cùng số đếm trạng thái; chỉ khác cách render | AC-2, AC-4 | module-brief [derived] |
| BR-3 | Bằng chứng trong tài liệu chỉ là tham chiếu: tên file tương đối đã verify trong bundle; không đường dẫn tuyệt đối, không nội dung file, không file ngoài bundle | AC-3 | Q-07; `app/evidence/store.py` |
| BR-4 | Mọi text từ dữ liệu project được escape theo định dạng đích (XML cho DOCX/XLSX, Markdown, text PDF); không có script/thẻ lạ trong tài liệu | AC-6 | [derived] |

## Testing Strategy

(populated by qa stage)
