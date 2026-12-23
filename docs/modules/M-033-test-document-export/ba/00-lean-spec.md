---
module: M-033
features: F-110, F-111
stage: engineering-business-analyst
output: lean
source: "docs/modules/M-033-test-document-export/module-brief.md §Purpose; Phụ lục P9 dòng M-033 (F-110, F-111) + §6.1-6.2; MASTER_SPECIFICATION §1/§4.2, Q-07; M-013/F-047 AC-52; M-013/F-118 AC-55..AC-60, BR-17..BR-20"
depends-on: "M-011; M-013 (F-047, F-118); M-015; M-020"
rework: 2
rework-note: "Rework round 1 (QA wave-1 report verdict Pass; no finding against AC/BR of BA): NFR-5 bỏ 'mã typed cho lỗi render' → khớp hợp đồng design đã chốt (401/404/422 typed; lỗi render/bằng chứng hỏng không raise); đóng hai marker theo OD-1/OD-2 đã được design chốt (stdlib-only; Summary + Test Case Specification + Test Execution Results); cập nhật 'Tệp chạm' theo anchor đã verify (`app/repository/repository.py`, `app/api/exports_router.py`); OD-3..OD-5 giữ default trùng design. Round 2: re-land đúng rework 1 bằng write_artifact sau khi shared-worktree sweep đưa file về bytes trước rework tại HEAD 71eff5b90 (QA §7 observation). Stamp Changes-requested là blocker COMMIT_PERMISSION_DENIED của qa/07-qa-report-w1.md thuộc QA — cần seat có quyền git-write commit, ngoài phạm vi BA. AC-1..AC-11, BR-1..BR-8 và hai feature brief không đổi."
---
## Scope & Non-Goals
In: F-110 xuất tài liệu kiểm thử ISO/IEC/IEEE 29119-3 cho một project từ `test_stories`/`test_scenarios`/`test_cases` + `last_run_status` + tham chiếu evidence (lượt chạy gần nhất) sang Markdown/DOCX/PDF/XLSX qua route xuất có xác thực của orchestrator; F-111 nhúng `<video>` + link tải dự phòng vào `report.html` per-case và đánh dấu/link video trong ô Bằng chứng của `campaign-report.html` khi bundle có entry `video` hợp lệ.
Out: nút/màn hình xuất trên desktop UI (M-020); thu video `evidence.video.enabled`/`record_video_dir`/ghi `.webm` (M-013/F-118); video cho desktop/mobile/process; xuất theo suite (M-032/F-109) hay campaign; bộ 29119-3 đầy đủ (Test Policy/Test Plan/Incident Report), ký số, phiên bản tài liệu; bảng DB/migration mới (F-106 v10 không cần đóng góp); CLI verb `qa-studio export`; đổi `manifest.json` v2, `campaign-summary.json` hay hợp đồng tool Rust; gửi dữ liệu/video cho LLM.
## Actors & Flows
Actors: kỹ sư QA (Q-04, người dùng cục bộ); route xuất orchestrator sau `_require_settings_token`; bộ sinh tài liệu mới (đề xuất `app/export/`); `EvidenceStore.verify_bundle_dir`; `report.py`/`campaign_report.py`.
Main (F-110): yêu cầu xuất (`project_id`, `format` ∈ {md, docx, pdf, xlsx}) → đọc story/scenario/case theo thứ tự ổn định + `last_run_status` + lượt chạy gần nhất → lọc tên file bằng chứng hợp lệ → dựng mô hình tài liệu chung (metadata, Test Case Specification, Test Execution Results, tổng hợp) → renderer định dạng trả byte + MIME + tên tệp; không ghi DB.
Main (F-111): `render_report` gọi `verify_bundle` → entry `video` hợp lệ ⇒ mục Video (`<video controls>`, `<source type>` theo đuôi, link tải, CSP nới `media-src` cục bộ) → `campaign_report.write` thấy bundle case có video hợp lệ ⇒ link video trong ô Bằng chứng.
Alternate: project 0 case ⇒ tài liệu hợp lệ ghi 0 case; case chưa chạy/chưa có bằng chứng ⇒ ghi rõ "no run"/"no evidence"; bundle không có `video` (cờ tắt, không phải case trình duyệt) ⇒ không có mục Video/thẻ `<video>`/link video, báo cáo giữ nguyên.
Error: thiếu/sai settings token ⇒ 401; `project_id` lạ ⇒ 404 typed; `format` lạ ⇒ từ chối có mã lỗi, không trả tệp; text chứa `& < > ]]> |` ⇒ escape, OOXML/PDF/MD vẫn hợp lệ; entry `video` thiếu file/hash lệch/tên thoát case dir ⇒ coi như không có video, không sinh `<video>`/href hỏng, render không crash.
## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng | Unhappy-path · edge |
|---|---|---|---|---|
| F-110 ISO 29119 Test Document Export | AC-1..AC-6 (Must) | package mới `app/export/` (document/markdown/ooxml/pdf), `app/api/exports_router.py`, `app/api/server.py`, `app/repository/repository.py` (đọc), `app/evidence/store.py` (đọc) | 4 tệp hợp lệ (OOXML ZIP/XML well-formed, `%PDF-`), nội dung ISO + kết quả khớp DB, 4 định dạng nhất quán | auth (401), invalid-input (404 project, format lạ), empty/absent (0 case, chưa chạy, không evidence), injection/encoding (ký tự XML/Markdown), read-only |
| F-111 Video Evidence Report Embedding | AC-7..AC-11 (Must) | `app/evidence/report.py`, `app/evidence/campaign_report.py`, `app/evidence/store.py` (đọc, `verify_bundle_dir`) | `report.html` có `<video>` phát được offline; `campaign-report.html` link video đúng case; không video ⇒ không thẻ | absent (không entry/cờ tắt/case non-browser), tampered (file thiếu/rỗng/hash lệch), link-escape (tên `..`/tuyệt đối/symlink ra ngoài bundle), offline/no-network |
## Cross-Feature Business Rules
| ID | Rule | AC | Source |
|---|---|---|---|
| BR-1 | Xuất tài liệu chỉ đọc DB + bundle; không ghi bảng, không sửa file bằng chứng; không cần migration/bảng mới | F-110 AC-1, AC-5 | module-brief; Phụ lục P9 §6.1 |
| BR-2 | Bốn định dạng dùng chung một mô hình tài liệu: cùng tập case, thứ tự story → scenario → case, cùng số đếm trạng thái; chỉ khác cách render | F-110 AC-2, AC-4 | module-brief [derived] |
| BR-3 | Bằng chứng trong tài liệu là tham chiếu tên file tương đối đã verify trong bundle; không đường dẫn tuyệt đối, không nội dung file, không file ngoài root | F-110 AC-3, F-111 AC-11 | Q-07; `app/evidence/store.py` |
| BR-4 | Mọi text từ dữ liệu project được escape theo định dạng đích (XML cho DOCX/XLSX, Markdown, text PDF); không script/thẻ lạ | F-110 AC-6 | [derived] |
| BR-5 | Chỉ hiển thị video khi entry `video` trong manifest đã verify (`sha256` + `size` khớp, tên một segment trong case dir); ngược lại coi như không có video | F-111 AC-9, AC-11 | `app/evidence/store.py` (SEC-M13-03); Q-07 |
| BR-6 | Báo cáo HTML tự chứa, mở offline; CSP chặn script + mọi nguồn từ xa, chỉ nới đúng mức cho media cục bộ trong bundle | F-111 AC-7, AC-8 | F-047 AC-52; review §4.4 |
| BR-7 | Nhúng video chỉ dựa vào entry manifest đã verify, không đọc cờ `evidence.video.enabled` (cờ chỉ điều khiển thu video ở F-118) [derived] | F-111 AC-7, AC-9 | module-brief; F-118 BR-17 |
| BR-8 | MIME của `<source>` suy từ đuôi file (`.webm` → `video/webm`, `.mp4` → `video/mp4`); đuôi khác bỏ thuộc tính `type` [derived] | F-111 AC-7 | `app/api/runs_router.py` (`.webm`/`.mp4` → video) |
## NFRs
| ID | Quality characteristic | Requirement | Target | Source |
|---|---|---|---|---|
| NFR-1 | Performance | Xuất một project tới 1.000 test case mỗi định dạng không quá 10 giây trên máy dev | ≤ 10 s/định dạng với 1.000 case | [derived — nguồn không nêu số; chủ: engineering-solution-designer] |
| NFR-2 | Security | Route xuất nằm sau settings token; tài liệu/báo cáo không chứa secret, env hay đường dẫn tuyệt đối ngoài dữ liệu project; không gọi mạng | 0 secret/path tuyệt đối; 0 request mạng; 401 khi thiếu token | Q-04; Q-07; ADR-006; F-047 AC-52 |
| NFR-3 | Compatibility | Không thêm dependency bắt buộc mới theo mặc định (stdlib: `zipfile`/XML cho DOCX/XLSX, PDF tối giản); tệp mở được bởi trình đọc chuẩn | 0 dependency mới; DOCX/XLSX `[Content_Types].xml` well-formed; PDF `%PDF-` | Phụ lục P9 §6.2; OD-1 chốt stdlib-only theo design D-1..D-3 (overturn: build lead/owner) |
| NFR-4 | Determinism / Auditability | Cùng snapshot DB ⇒ cùng nội dung tài liệu (bỏ qua timestamp); tài liệu ghi rõ project, thời điểm sinh, chuẩn ISO/IEC/IEEE 29119-3 | 2 lần xuất cùng nội dung; 100% case có mã + trạng thái | module-brief [derived] |
| NFR-5 | Reliability | Lỗi render một định dạng hoặc entry bằng chứng hỏng không làm crash route/báo cáo (AC-9/AC-10/AC-11); lỗi đầu vào trả mã typed 401/404/422 (AC-5), không đặt mã 500 riêng | 0 unhandled exception trên biên AC-5/AC-9/AC-10/AC-11; 401/404/422 typed | [derived]; design §Seams; qa/07-qa-report-w1.md §6.3 |
## Constraints & Data / Permission Boundaries
- Một người dùng cục bộ (Q-04), không RBAC; route xuất dùng `_require_settings_token` như các router khác (`app/api/server.py`).
- Không migration, không bảng mới: đọc `test_stories`, `test_scenarios`, `test_cases` (`payload_json` ISO 29119: objective, test_type, priority, preconditions, steps, postconditions), `execution_runs`, `projects.evidence_root_dir`; không đóng góp bảng cho F-106 v10 (P9 §6.1).
- Bố cục bằng chứng Q-07 giữ nguyên `<evidence_root>/<project_id>/<run_id>/<case_id>/`; chỉ đọc manifest v2 đã verify; file ngoài bundle không bao giờ được tham chiếu.
- Không sửa `app/evidence/store.py` ngoài tái sử dụng `verify_bundle_dir`; không đổi `manifest.json` v2, `campaign-summary.json`, hợp đồng tool Rust; không gửi dữ liệu cho LLM.
- Tập tài liệu chốt theo OD-2/design: Summary + Test Case Specification + Test Execution Results (ISO/IEC/IEEE 29119-3; không bịa Test Plan); overturn owner: product owner.
## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Thư viện xuất DOCX/PDF/XLSX: thêm dependency có pin (`python-docx`/`reportlab`/`openpyxl`/`weasyprint`, cần mạng, ảnh hưởng supply chain/gate) hay tự sinh OOXML (ZIP+XML) + PDF tối giản bằng stdlib? | Stdlib-only, 0 dependency mới (DOCX/XLSX = OOXML tối giản, PDF tối giản) [assumption] | build lead/owner (P9 §6.2) |
| OD-2 | Tập tài liệu trong một bản xuất: chỉ Test Case Specification + Test Execution Results, hay thêm Test Plan/Test Design/Test Procedure? | Test Case Specification + Test Execution Results + bảng tổng hợp (đúng dữ liệu sẵn có) | product owner / kỹ sư QA |
| OD-3 | Route xuất cụ thể (path, tên file tải, `format` ở path hay query) và vị trí package `app/export/` | `GET /projects/{project_id}/exports/{format}` trả tệp; package mới `app/export/` gắn trong `app/api/server.py` sau settings token | engineering-solution-designer |
| OD-4 | Cách CSP cho phép phát video cục bộ offline: `media-src` cho scheme file cục bộ hay nhúng data: URI (base64) | Tham chiếu file tương đối + `media-src` cho phép media cục bộ của bundle (không base64, tránh phình report) | engineering-solution-designer |
| OD-5 | Hình thức link video ở `campaign-report.html` (mở mục Video của `report.html` hay link trực tiếp file video) | Link tới `report.html` (mục Video) của case, kèm link trực tiếp file tương đối | engineering-solution-designer |
