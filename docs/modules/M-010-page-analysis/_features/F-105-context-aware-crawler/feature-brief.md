---
id: F-105
name: "Context-aware Crawler & Generated Test Suite"
slug: context-aware-crawler
module-id: M-010
status: proposed
classification: local
priority: medium
created: "2026-12-22T08:59:06Z"
last-updated: "2026-12-23T10:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/crawler.py
  - services/agent-orchestrator/app/explorer/element_model.py
  - services/agent-orchestrator/app/explorer/api_capture.py
  - services/agent-orchestrator/app/explorer/flow_graph.py
  - services/agent-orchestrator/app/explorer/store.py
  - services/agent-orchestrator/app/browser/mcp_binding.py
  - services/agent-orchestrator/app/generator/
  - services/agent-orchestrator/tests/explorer/
---

# Feature: Context-aware Crawler & Generated Test Suite

## Description

Bổ sung **crawler có ngữ cảnh** (context-aware crawler) cho nhánh Web của M-010, theo pattern tham khảo từ `skyvern`/`browser-use` (chỉ đọc tham khảo, không copy mã — D-10): thay vì chỉ đi theo link tĩnh như F-031..F-035, crawler đọc SiteModel hiện có của project làm ngữ cảnh, mở từng trang, tự điền dữ liệu mẫu hợp lệ vào form qua Browser port (`type`/`click`/`form_attributes`/`network`), bắt ràng buộc `field_rule` (`required`/`pattern`/`maxlength`/`input_type`/`options`), theo dõi chuyển trang để ghi `edge` (`flow_edges` với trigger element) và thu network trong lúc tương tác để ghi `api_op` (tái dùng `api_capture.capture`). Kết quả được gộp và lưu thành SiteModel hoàn chỉnh (round-trip qua `SiteModelStore`, đúng 6 bảng migration 2, không thêm migration) làm nguồn cho chuỗi sinh bộ test hiện có (`build_coverage_matrix` → `generate_all` sinh feature/scenario/case/script/API test). Chế độ mới là opt-in mặc định tắt; khi tắt, mọi hành vi crawl/store/sinh hiện có giữ nguyên.

## Business Intent

Mục tiêu 2 của lộ trình P9 — "Tự quét/truy cập Web/App/Mobile để tạo bộ test": khép kín vòng "quét trang → SiteModel hoàn chỉnh → sinh bộ test". Crawler hiện tại chỉ thu trang/link tĩnh nên cảm biến thiếu các `field_rule` của form, các `edge` chỉ lộ ra khi tương tác và các `api_op` phát sinh trong phiên tương tác; do đó coverage matrix và generator không sinh được case cho luồng form/API thật. Feature này cung cấp đủ bốn loại coverage target (`field_rule`, `flow_rule`, `edge`, `api_op`) để M-011/M-032 sinh suite phủ đủ.

## Flow Summary

**Luồng chính:** caller bật cờ opt-in context-aware và gọi crawl (`entry_url`, `project_id`, caps) → crawler nạp SiteModel mới nhất của project làm ngữ cảnh → với mỗi trang trong frontier: snapshot a11y + `form_attributes` → dựng element model kèm ràng buộc → với từng field/form chưa khám phá theo ngữ cảnh: điền dữ liệu mẫu tất định hợp lệ (theo `pattern`/`maxlength`/`input_type`/`options`/`required`), đọc lại ràng buộc thành `field_rule`, rồi submit/click và quan sát URL đích (`edge`) cùng network của phiên tương tác (`api_op` qua `api_capture.capture`) → gộp payload theo khoá tất định → lưu SiteModel (upsert idempotent theo `site_hash`) → chạy chuỗi sinh hiện có trên SiteModel đã lưu để ra coverage + test artifacts.

**Nhánh phụ:** trang/field đã có trong ngữ cảnh SiteModel → không điền lại, tái dùng định danh element; field ẩn và field `type=password` bị loại khỏi tự điền; trang không có form → vẫn crawl link như F-031.

**Luồng lỗi:** một tương tác/điều hướng lỗi (locator mơ hồ `review_flag`, action ném lỗi/timeout, submit trả HTTP ≥ 400, form không hợp lệ, trang 500) → ghi trạng thái quan sát thật (`state=error` + `status_code`, `review_flag`), vẫn giữ các fact đã thu và đi tiếp trang khác; chạm trần `max_pages`/`max_depth`/ngân sách tương tác → dừng, ghi `truncated_reason`; lưu SiteModel lỗi giữa chừng → rollback, không để bản ghi dở.

## Acceptance Criteria

- AC-6 (Must): Given project đã có SiteModel lưu cho cùng `site_hash` (từ crawl F-031..F-035) và một fixture site có form chưa từng được tương tác, when chạy context-aware crawl (`entry_url`, `project_id`), then crawler nạp SiteModel mới nhất của project làm ngữ cảnh (biết trang/phần tử đã khám phá, báo cáo phần tái dùng/tổng số) và payload hợp nhất gồm cả fact cũ lẫn khám phá mới; gọi lại crawl lần hai trên cùng fixture cho cùng `site_hash` thì `SiteModelStore` upsert idempotent (đúng 1 dòng `site_models`, id không đổi, số dòng `pages`/`elements`/`flows`/`flow_edges`/`api_ops` không tăng, không điền lại field đã khám phá); khi site đổi (`site_hash` mới) thì bản ghi mới được thêm và bản cũ còn nguyên. [nguồn: "mở trang → đọc SiteModel"; "một SiteModel" cho mọi luồng quét; module M-010 OD-3; F-035 AC-3] [derived: cơ chế báo "tái dùng ngữ cảnh" và việc không điền lại field đã khám phá là mặc định BA]
- AC-7 (Must): Given fixture form có textbox `required` + `pattern` (ví dụ `^[A-Z]{2}-\d{4}$`) + `maxlength`, input `type=email`/`number`, combobox có `options`, và field ẩn/`type=password`, when context-aware crawl viếng trang, then với mọi field hiển thị không phải password crawler điền dữ liệu mẫu tất định qua Browser port (`type`/`click`) thỏa từng ràng buộc quan sát được (giá trị khớp regex `pattern`, độ dài ≤ `maxlength`, đúng kiểu `input_type`, là một phần tử của `options`), rồi đọc `form_attributes` và lưu các ràng buộc `required`/`pattern`/`maxlength`/`input_type`/`options` lên element trong SiteModel (thuộc tính vắng mặt không bị bịa) sao cho coverage target ids `field_rule` (`<page_url>#<role>:<name>#<constraint>`) tồn tại cho từng ràng buộc; field ẩn/`type=password` không được điền. [nguồn: "tự điền dữ liệu mẫu vào form → bắt `field_rule` (required/pattern/maxlength/options)"] [derived: không điền field ẩn/password theo ràng buộc "không đăng nhập, không vượt captcha" của module; dạng id `<page_url>#<role>:<name>#<constraint>` theo M-011/F-036]
- AC-8 (Must): Given một trang A có nút submit / phần tử kích hoạt điều hướng sang URL B (full page load hoặc đổi route SPA), when context-aware crawler thực hiện tương tác với dữ liệu mẫu đã điền, then nó ghi một `flow_edge` từ A sang B có `trigger` trỏ tới element kích hoạt tồn tại trên A (trigger resolve được trong `elements` nên dòng coverage `edge` có `element_resolves=true`), gộp/khử trùng theo `(from_url, trigger, to_url)` để chạy lại không sinh edge trùng; tương tác không đổi URL thì không thêm edge. [nguồn: "theo dõi chuyển trang ghi `edge`"] [derived: khoá khử trùng edge và việc đổi route SPA tính là chuyển trang là mặc định BA — designer chốt lại]
- AC-9 (Must): Given tương tác/submit phát sinh request `xhr`/`fetch`, when context-aware crawler bọc tương tác bằng `network()` của Browser port và đưa entry vào `api_capture.capture` hiện có (chỉ giữ `xhr`/`fetch`, gom tham số thành path template, khử trùng theo `(method, path_template)`, bỏ tài nguyên tĩnh), then các `api_ops` thu được được gộp vào cùng SiteModel và lưu qua `SiteModelStore`: cùng một operation gọi k lần → đúng 1 dòng với `call_count=k`; endpoint trả HTTP ≥ 400 vẫn có mặt với `statuses` chứa mã lỗi; tài nguyên document/css/image/font không vào `api_ops`. [nguồn: "capture network ghi `api_op`"; F-033 AC-3, AC-4, AC-5]
- AC-10 (Must): Given một fixture site được crawl context-aware đầu-cuối, when payload được lưu qua `SiteModelStore` rồi load lại, then pages/elements/flow_edges/api_ops round-trip từng trường (gồm cả ràng buộc `field_rule`), và chạy chuỗi sinh hiện có (`build_coverage_matrix` rồi `generate_all`) trên SiteModel đã load cho ra dòng coverage với `kind ∈ {field_rule, flow_rule, edge, api_op}` cho mọi mục đã bắt (không mục nào bị rơi, mỗi dòng `edge` resolve trigger element) cùng feature/scenario/case/script/API test sinh từ SiteModel đó mà không sửa generator; thực thể `TestSuite`/run suite vẫn là hợp đồng của M-032 tiêu thụ SiteModel này. [nguồn: "Đầu ra SiteModel hoàn chỉnh làm nguồn sinh suite."; "mọi luồng quét đổ vào cùng một `SiteModel` → `build_coverage_matrix` → TestArchitect sinh suite theo coverage targets."; phụ lục P9 §2 F-105 "đổ vào SiteModel → sinh bộ test"] [derived: đọc "sinh bộ test" là handoff sang chuỗi sinh M-011 hiện có + coverage matrix; phần `TestSuite` entity/run thuộc M-032/F-108]
- AC-11 (Must): Given trong lúc crawl có một tương tác/điều hướng lỗi (element mơ hồ `ambiguous=true`, action ném lỗi/timeout, submit trả HTTP ≥ 400, form không hợp lệ, trang 500) hoặc chạm trần `max_pages`/`max_depth`/ngân sách tương tác, when context-aware crawler xử lý, then nó ghi fact quan sát thật (page `state=error` + `status_code`, element `review_flag=true`), vẫn giữ các `field_rule`/`edge`/`api_op` đã bắt, đi tiếp các trang còn lại, dừng an toàn tại trần và ghi `truncated_reason`, không lặp vô hạn trên chu trình; nếu bước lưu SiteModel ném lỗi giữa chừng thì rollback toàn khối (0 dòng `site_models`/bảng con dở dang). [nguồn: "không biến mất, không làm sập crawl" (F-031 AC-5); module M-010 BR-4, NFR-3] [derived: các mode lỗi tương tác/atomic rollback theo nguyên tắc hiện có của module]
- AC-12 (Must): Given cờ opt-in context-aware vắng hoặc `false` (giá trị mặc định), when chạy crawl/store/sinh hiện có (F-031..F-035, `generate_all`), then hành vi, payload, thứ tự và kết quả giống hệt trước khi có feature (0 tương tác điền/click, 0 network capture, 0 thay đổi SiteModel); khi bật, feature không thêm migration/DDL (`SCHEMA_VERSION` và `_LADDER` không đổi; dùng đúng 6 bảng migration 2), không thêm dependency runtime, không thêm route/UI mới, và không có mã nào copy từ `knowledges/` (D-10). [nguồn: "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9."; "D-10 chỉ đọc `knowledges/` (testsigma, skyvern/browser-use, orca/dify, langgraph, awesome-harness-engineering — không copy mã)"; AGENTS.md D-10] [derived: chọn tên cờ cụ thể (ví dụ `explorer.context_aware.enabled`) là mặc định BA — designer chốt]
- AC-13 (Must): Given cùng fixture, cùng cấu hình caps và cùng cờ bật, when chạy context-aware crawl hai lần, then payload SiteModel (thứ tự pages/elements/flow_edges/api_ops, giá trị điền mẫu, `site_hash`) giống hệt từng phần tử — dữ liệu mẫu là hàm thuần của ràng buộc field (0 random/clock); crawl path không phát sinh lời gọi LLM (nếu tương lai dùng LLM thì phải qua `SecretMasker` và chỉ gửi cây a11y rút gọn, không HTML thô — ADR-003/ADR-006); crawler không điền field `type=password`, không submit form đăng nhập, không vượt captcha và không điều hướng sang origin khác. [nguồn: module M-010 NFR-2 "thứ tự xác định"; F-031 AC-2; "không đăng nhập, không vượt captcha" (module-brief); AGENTS.md ADR-003, KB-006/ADR-006] [derived: tất định của dữ liệu điền mẫu và giới hạn same-origin là mặc định BA]

## In Scope

- Mở rộng `app/explorer/` (crawler, element_model, api_capture, flow_graph, store) + điểm vào context-aware crawl: nạp SiteModel làm ngữ cảnh, điền mẫu qua Browser port hiện có (`type`/`click`/`form_attributes`/`network`), ghi `field_rule`, `edge`, `api_op`, gộp và lưu SiteModel.
- Cờ opt-in (mặc định tắt) đăng ký theo pattern settings M-015 hiện có; tắt cờ ⇒ 0 thay đổi hành vi cũ.
- Handoff sang chuỗi sinh hiện có trên SiteModel đã lưu (`build_coverage_matrix`, `generate_all`) — chỉ gọi, không sửa generator.
- Test dưới `services/agent-orchestrator/tests/explorer/` cho các AC-6..AC-13.

## Out of Scope

- Thực thể `TestSuite`/`suite_cases`, CRUD/run suite, UI Test Explorer (M-032/F-108, M-002/F-106, M-020/F-121).
- Thư viện assertion dùng chung (M-032/F-109); coverage-oracle constrained generation (M-011/F-107).
- Crawler Android/iOS/desktop và target adapter core (M-021/F-122, M-022/F-123, M-025/F-124).
- Đăng nhập/luồng auth, vượt captcha, LLM planner/self-healing cho crawler, thêm migration/schema, sửa generator/codegen/UI.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local operator / caller (API, agent, CLI) | execute | Bật cờ opt-in và chạy context-aware crawl cho project; dùng token/route hiện có, không thêm quyền mới |
| Project owner | own | SiteModel chỉ đọc/ghi trong phạm vi `project_id` của mình; không thấy SiteModel project khác |
| Crawler (tiến trình) | system | Chỉ tương tác same-origin như khách ẩn danh: không đăng nhập, không vượt captcha, không điền field `type=password` |

## Entities

- **SiteModel** — tái dùng đúng 6 bảng migration 2 (`site_models`, `pages`, `elements`, `flows`, `flow_edges`, `api_ops`); không thêm bảng/cột. Quan hệ: SiteModel 1-N Page; Page 1-N Element; Flow 1-N FlowEdge (trigger trỏ Element); SiteModel 1-N ApiOp.
- **`field_rule`** — ràng buộc quan sát được (`required`, `pattern`, `maxlength`, `input_type`, `options`) lưu trên Element; là coverage target suy ra (`<page_url>#<role>:<name>#<constraint>`), không phải bảng mới.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Cờ context-aware mặc định tắt (opt-in); cờ tắt ⇒ hành vi crawl/store/sinh cũ giữ nguyên, 0 tương tác, 0 network capture | AC-12 | P9 §5 "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9" |
| BR-2 | Dữ liệu mẫu điền vào field là hàm thuần, tất định của ràng buộc quan sát được; không điền field ẩn/`type=password`, không submit form đăng nhập, không vượt captcha, không điều hướng khác origin | AC-7, AC-13 | report §4.2 "tự điền dữ liệu mẫu vào form"; module-brief "không đăng nhập, không vượt captcha" |
| BR-3 | `field_rule` chỉ ghi ràng buộc quan sát thật (`required`/`pattern`/`maxlength`/`input_type`/`options`) trên element hiển thị; attribute vắng không bị bịa | AC-7 | report §4.2 "bắt `field_rule` (required/pattern/maxlength/options)"; F-032 AC-2 |
| BR-4 | `edge` chỉ ghi khi quan sát chuyển trang thật và trigger resolve được tới element tồn tại; `api_op` đi qua `api_capture.capture` (chỉ `xhr`/`fetch`, dedupe `(method, path_template)`, giữ HTTP ≥ 400) | AC-8, AC-9 | report §4.2 "ghi `edge` … ghi `api_op`"; F-033 AC-3/AC-4/AC-5; F-034 AC-1 |
| BR-5 | Lưu SiteModel theo `site_hash` là idempotent; crawl lại cùng site không nhân dòng; site đổi (`site_hash` mới) thêm bản ghi mới, giữ lịch sử; ngữ cảnh luôn là bản mới nhất của đúng `project_id` | AC-6 | module M-010 OD-3; F-035 AC-3 |
| BR-6 | Lỗi một trang/tương tác không làm sập crawl; tôn trọng trần `max_pages`/`max_depth`/ngân sách tương tác, ghi `truncated_reason`; lưu lỗi giữa chừng ⇒ rollback nguyên khối | AC-11 | module M-010 BR-4, NFR-3; F-031 AC-4, AC-5 |
| BR-7 | Không thêm migration/entity (`SCHEMA_VERSION` không đổi, 6 bảng migration 2); crawl path không gọi LLM (nếu có phải qua `SecretMasker` + a11y rút gọn, không HTML thô); không copy mã `knowledges/` (D-10) | AC-12, AC-13 | P9 §5; AGENTS.md ADR-003, KB-006/ADR-006, D-10 |
| BR-8 | SiteModel đầu ra là nguồn sinh suite: giữ shape payload (chỉ additive nếu cần) để `build_coverage_matrix` + `generate_all` chạy không sửa generator; `TestSuite` entity/run/codegen assertion thuộc M-032/M-011 | AC-10 | report §4.2 "Đầu ra chung: mọi luồng quét đổ vào cùng một `SiteModel` → `build_coverage_matrix` → TestArchitect sinh suite theo coverage targets."; phụ lục P9 §2 F-105 |

## Testing Strategy

(populated by qa stage)
