---
module: M-010
feature: F-105
stage: engineering-business-analyst
output: lean
verdict: Pass
source: reports/AI-QA-Test-Studio-6748236e4895/ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.2; docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md §2/§3/§4/§5; docs/modules/M-010-page-analysis/ba/00-lean-spec.md; feature-brief.md
features: F-105
depends-on: []
---
# Lean Spec — F-105 Context-aware Crawler & Generated Test Suite (M-010)

## Scope & Non-Goals
- **In scope:** chế độ crawl có ngữ cảnh (opt-in) cho nhánh Web M-010 trong `app/explorer/`: nạp SiteModel mới nhất của project làm ngữ cảnh → tự điền dữ liệu mẫu vào form qua Browser port (`type`/`click`/`form_attributes`/`network`) → bắt `field_rule` (`required`/`pattern`/`maxlength`/`input_type`/`options`) → ghi `edge` khi chuyển trang → capture network ghi `api_op` (tái dùng `api_capture.capture`) → gộp/lưu SiteModel (6 bảng migration 2, upsert theo `site_hash`) → chạy chuỗi sinh hiện có (`build_coverage_matrix` + `generate_all`, không sửa generator) trên SiteModel đã lưu.
- **Non-goals:** không thêm bảng/cột/migration (`SCHEMA_VERSION` không đổi; `migrations.py` thuộc M-002/F-106); không dựng `TestSuite`/`suite_cases`/CRUD/run suite/UI Test Explorer (M-032/F-108, M-020/F-121); không assertion library (M-032/F-109); không coverage-oracle generation (M-011/F-107); không crawler Android/iOS/desktop (M-021/F-122, M-022/F-123, M-025/F-124); không đăng nhập/captcha/auth flow, không LLM planner, không sửa generator/codegen; không copy mã `knowledges/` (D-10).

## Actors & Flows
- **Actors:** local operator/caller (API, agent, CLI — bật cờ + chạy crawl cho project); context-aware crawler trong `app/explorer/`; Browser port (`BrowserBackend`/`PlaywrightMcpBinding`: `navigate`, `click`, `type`, `snapshot`, `network`, `form_attributes`, `close`); `SiteModelStore`; `api_capture.capture`; `build_flow_graph`/`build_element_model`; `build_coverage_matrix`/`generate_all` (M-011); settings registry M-015.
- **Main:** cờ bật → `crawl_context_aware(port, entry_url, project_id, caps)` nạp SiteModel mới nhất làm ngữ cảnh → mỗi trang frontier: snapshot a11y + `form_attributes` → element model kèm ràng buộc → field chưa khám phá: điền mẫu tất định theo ràng buộc, đọc lại ràng buộc (`field_rule`), submit/click, quan sát URL đích (`edge`) và network (`api_op`) → gộp payload tất định → `SiteModelStore.save` (upsert `site_hash`) → `build_coverage_matrix` + `generate_all` trên SiteModel đã lưu.
- **Alternate:** trang/field đã có trong ngữ cảnh → không điền lại, tái dùng định danh element; field ẩn/`type=password` bị loại khỏi tự điền; trang không form → crawl link như F-031; cờ tắt/vắng → đường crawl cũ nguyên vẹn (0 tương tác, 0 network capture).
- **Error:** locator mơ hồ (`review_flag`) hoặc action ném lỗi/timeout hoặc submit HTTP ≥ 400/form không hợp lệ/trang 500 → ghi fact quan sát thật (`state=error`, `status_code`), giữ fact đã bắt, đi tiếp; chạm trần `max_pages`/`max_depth`/ngân sách tương tác → dừng, ghi `truncated_reason`; chu trình không gây lặp vô hạn; lưu SiteModel lỗi giữa chừng → rollback nguyên khối (0 dòng dở dang).

## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-105 | medium | AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12, AC-13 (Must) — crawl lại/context trùng lặp + site đổi (AC-6), field ẩn/password + attribute vắng (AC-7), không đổi URL (AC-8), HTTP ≥ 400 + tài nguyên tĩnh (AC-9), generator/coverage rơi target (AC-10), action lỗi/timeout/HTTP 400/form invalid/trang 500 + chạm trần + rollback (AC-11), cờ tắt tương thích ngược + không migration (AC-12), bất định + LLM/secret + password/cross-origin (AC-13) |

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-1 | Opt-in: cờ context-aware mặc định `false`; tắt/vắng ⇒ crawl/store/sinh cũ byte-identical, 0 tương tác, 0 network capture | 0 lời gọi `type`/`click`/`network` khi tắt; test F-031..F-035, M-011 giữ xanh | P9 §5 "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9." |
| BR-2 | Dữ liệu mẫu là hàm thuần, tất định của ràng buộc field (`pattern`/`maxlength`/`input_type`/`options`/`required`); không điền field ẩn/`type=password`, không submit login, không vượt captcha, không khác origin | cùng input ⇒ cùng chuỗi điền; field password/hidden 0 lần `type`; 0 request cross-origin | report §4.2 "tự điền dữ liệu mẫu vào form"; module-brief "không đăng nhập, không vượt captcha" |
| BR-3 | `field_rule` chỉ ghi ràng buộc quan sát thật vào element hiển thị; attribute vắng không bị bịa; target id `<page_url>#<role>:<name>#<constraint>` khớp M-011/F-036 | mọi target `field_rule` resolve trong `elements`; 0 constraint cho field không khai báo | report §4.2 "bắt `field_rule` (required/pattern/maxlength/options)"; F-032 AC-2; coverage.py |
| BR-4 | `edge` chỉ ghi khi có chuyển trang quan sát thật (full load hoặc đổi route SPA) với trigger resolve được, khử trùng `(from_url, trigger, to_url)`; `api_op` qua `api_capture.capture` (chỉ `xhr`/`fetch`, dedupe `(method, path_template)`, giữ HTTP ≥ 400) | `trigger_element_id` resolve; gọi k lần ⇒ 1 dòng `call_count=k`; 0 tài nguyên tĩnh | report §4.2 "ghi `edge`/`api_op`"; F-033 AC-3..AC-5; F-034 AC-1 |
| BR-5 | Ngữ cảnh = SiteModel mới nhất của đúng `project_id`; lưu upsert idempotent theo `site_hash`; site đổi (`site_hash` mới) thêm bản ghi, giữ lịch sử; không điền lại field đã có trong ngữ cảnh | chạy lại: 1 dòng `site_models`, số dòng con không tăng, 0 lần điền lại | report §4.2 "đọc SiteModel", "một `SiteModel`"; module M-010 OD-3; F-035 AC-3 |
| BR-6 | Lỗi một trang/tương tác không sập crawl; trần `max_pages`/`max_depth`/ngân sách tương tác ghi `truncated_reason`; lưu lỗi giữa chừng rollback nguyên khối | 0 dòng dở dang khi `save` lỗi; crawl kết thúc bình thường trên fixture có trang 500 | module M-010 BR-4, NFR-3; F-031 AC-4, AC-5 |
| BR-7 | Không migration/DDL (`SCHEMA_VERSION`, `_LADDER` không đổi; đúng 6 bảng migration 2); không dependency runtime; crawl path 0 LLM (nếu có: `SecretMasker` + a11y rút gọn, không HTML thô); không copy mã `knowledges/` (D-10) | `SCHEMA_VERSION` không đổi; 0 LLM call trong crawl path; grep không thấy `knowledges` import/mã chép | P9 §5; AGENTS.md ADR-003, KB-006/ADR-006, D-10; migrations.py |
| BR-8 | SiteModel đầu ra là nguồn sinh suite: giữ shape payload (chỉ additive) để `build_coverage_matrix` + `generate_all` chạy không sửa generator; `TestSuite`/run/assertion library thuộc M-032 và M-011 | cùng `generate_all` ra coverage đủ 4 kind + case/script/api test; 0 file generator bị sửa | report §4.2 "Đầu ra chung: mọi luồng quét đổ vào cùng một `SiteModel` → `build_coverage_matrix` → TestArchitect sinh suite theo coverage targets."; phụ lục P9 §2 |
| NFR-1 | Hiệu năng: fixture 20 trang + form chạy dưới trần crawl hiện có | ≤ 120 s wall-clock cho fixture 20 trang, kể cả điền/tương tác trong ngân sách mặc định | module M-010 NFR-1; F-031 AC-1 |
| NFR-2 | Tất định: cùng fixture + caps + cờ ⇒ cùng SiteModel payload, thứ tự, giá trị điền, `site_hash` | 2 lần chạy cho payload giống hệt từng phần tử (0 random/clock) | module M-010 NFR-2; F-031 AC-2 |
| NFR-3 | Tin cậy: lỗi một tương tác/trang không làm sập crawl; caps chặn lặp; rollback khi lưu lỗi | crawl kết thúc bình thường; 0 partial row | module M-010 NFR-3; F-031 AC-4, AC-5 |

## Ràng buộc & Ranh giới dữ liệu/Quyền
- **Seam dự kiến:** `app/explorer/{crawler,element_model,api_capture,flow_graph,store}.py` + điểm vào mới trong `app/explorer/` (ví dụ `crawl_context_aware`) tái dùng `BrowserBackend`/`PlaywrightMcpBinding` (không sửa hợp đồng port), `SiteModelStore` (6 bảng migration 2), `api_capture.capture`, `build_flow_graph`, `build_element_model`; cờ opt-in đăng ký theo pattern settings M-015 (`SHIPPED_SETTING_KEYS`, `DEFAULT_SETTING_KEYS` vẫn `()`); test `services/agent-orchestrator/tests/explorer/`.
- **Đọc-only (seam có sẵn):** `app/browser/mcp_binding.py` (`type`/`click`/`snapshot`/`network`/`form_attributes`), `app/storage/migrations.py` (migration 2), `app/generator/{coverage,scenario,case,script,api_test}.py` + `generate_all`, `app/security/secret_masker.py`.
- **Không chạm & sở hữu:** `app/storage/migrations.py` (M-002/F-106 — không DDL), `app/generator/*` (M-011), `app/suites/*` (M-032/F-108), `app/schemas/test_artifact.py` (M-032), `_state.md` (orchestrator), `docs/intel/**`, `docs/JOURNAL.md`; không mã nguồn/test ở stage BA; không copy mã `knowledges/` (D-10).
- **Ranh giới dữ liệu/quyền:** SiteModel chỉ đọc/ghi trong `project_id`; crawler là khách ẩn danh same-origin (không đăng nhập, không captcha, không điền password); không lưu raw HTML vào LLM (ADR-003); không thêm quyền/route/token mới.
- **Triage:** `TRI-1797929801218-4563` (route direct; P9 đợt 2 theo phụ lục §3 — sau M-032 "sinh bộ test").

## Open Decisions
- **OD-1** — Tên cờ opt-in và schema cấu hình caps (mặc định `explorer.context_aware.enabled = false`; `max_interactions_per_page`, ngân sách tổng kế thừa `CrawlConfig.max_pages`/`max_depth`). Owner: solution designer (+ product owner nếu đổi tên khoá).
- **OD-2** — Entry point & tên module (`app/explorer/context_crawler.py` với `crawl_context_aware(...)` vs mở rộng `crawler.py`); khớp nối "sinh bộ test": handoff sang `build_coverage_matrix` + `generate_all` hiện có (M-032/F-108 tiêu thụ SiteModel sau). Owner: solution designer.
- **OD-3** — Bộ sinh dữ liệu mẫu tất định cho từng kiểu field (`pattern` → chuỗi khớp regex; `input_type` email/number/date; `options` → phần tử đầu; field không ràng buộc → giá trị mặc định theo role). Owner: solution designer.
- **OD-4** — Mức ghi nhận ngữ cảnh: chỉ bỏ qua field đã khám phá hay crawl lại toàn bộ trang và merge theo khoá; định dạng báo cáo "tái dùng ngữ cảnh". Owner: solution designer.
- **OD-5** — Cách phát hiện chuyển trang SPA (so URL sau action, chờ ổn định) và phạm vi network capture quanh mỗi tương tác. Owner: solution designer.
