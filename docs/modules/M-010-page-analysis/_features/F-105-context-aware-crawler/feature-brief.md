---
id: F-105
name: "Context-aware Crawler & Generated Test Suite"
slug: context-aware-crawler
module-id: M-010
status: proposed
classification: local
priority: medium
created: "2026-12-22T08:59:06Z"
last-updated: "2026-12-23T00:00:00Z"
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/crawler.py
  - services/agent-orchestrator/app/explorer/element_model.py
  - services/agent-orchestrator/app/explorer/api_capture.py
  - services/agent-orchestrator/app/explorer/flow_graph.py
  - services/agent-orchestrator/app/explorer/store.py
  - services/agent-orchestrator/tests/explorer
---

# Feature: Context-aware Crawler & Generated Test Suite

## Description

Nâng cấp crawler của M-010 (hiện chỉ đi theo link) thành **crawler có ngữ cảnh** theo mẫu skyvern/browser-use: với mỗi trang hợp lệ trong inventory, đọc element model, tự điền dữ liệu mẫu vào từng field nhìn thấy được theo `field_rule` đã bắt (`required`/`pattern`/`maxlength`/`input_type`/`options`), kích hoạt nút submit/action, quan sát trang mới phát sinh và ghi lại chuyển trang do tương tác thành `flow_edges` (tái dùng hình dạng F-034), đồng thời bắt các request xhr/fetch phát sinh để sinh `api_ops` (tái dùng F-033). Toàn bộ đổ vào cùng một `SiteModel` (lưu qua F-035), rồi chạy chuỗi sinh hiện có (`generate_all` + `build_coverage_matrix`) để ra bộ test và lưu thành `TestSuite`/`suite_cases` (schema v10 đã có từ F-106). Hành vi mới đặt sau cờ opt-in, tắt mặc định.

## Business Intent

Bắt được các trang và API chỉ xuất hiện sau thao tác form (luồng đăng ký/đăng nhập/tìm kiếm/đặt hàng) mà crawler theo link hiện tại bỏ sót, để SiteModel phản ánh đúng luồng người dùng thật và bộ test sinh ra theo coverage targets không còn điểm mù (0 MISSING); đồng thời giữ tương thích ngược cho crawler hiện có và không thêm migration.

## Flow Summary

Entry URL → context-aware crawl (opt-in) BFS theo (depth, canonical URL): mở trang → build element model → lấy `field_rule` → sinh giá trị mẫu hợp lệ → điền form → trigger submit/action → ghi `flow_edges` cho chuyển trang do tương tác (kể cả edge ra ngoài phạm vi: `external=1`, `to_page_id` NULL) → capture network của tương tác → `api_ops` → trang/thành phần mới vào inventory và được xử lý tiếp trong ngân sách (same-origin, `max_depth`, `max_pages`) → SiteModel đầy đủ lưu qua `SiteModelStore` (idempotent theo `site_hash`) → `generate_all` + `build_coverage_matrix` (0 MISSING) → lưu `TestSuite` + `suite_cases` qua Repository.

## Acceptance Criteria

- AC-6 (Must): Given fixture site cùng origin nơi trang B chỉ đến được sau khi submit form ở trang vào A (không có link tới B), when context-aware crawl được gọi từ A qua entry mới xuất trong `app/explorer/` (cờ opt-in bật; khi tắt, `crawl()` giữ nguyên hành vi và kết quả F-031), then crawler đọc element model của A, điền mọi field điền được bằng giá trị mẫu, kích hoạt control submit/action, phát hiện B, thêm B vào inventory và ghi chuyển trang do tương tác thành `flow_edges` (from → to, `trigger_element_id` = element submit, đúng hình dạng F-034), rồi tiếp tục khám phá B theo cùng luật. Nguồn: "bổ sung **crawler có ngữ cảnh** (pattern từ `skyvern`/`browser-use`): mở trang → đọc SiteModel → tự điền dữ liệu mẫu vào form → bắt `field_rule` (required/pattern/maxlength/options) → theo dõi chuyển trang ghi `edge` → capture network ghi `api_op`" + "tự điền form, bắt `field_rule` (required/pattern/maxlength/options), ghi `edge`/`api_op`" [derived: tên/kiểu entry function và cờ opt-in do designer chốt; reachability qua function export, không thêm UI/route].
- AC-7 (Must): Given field có ràng buộc đã khai (`required`, `pattern`, `maxlength`, `input_type`, `options`), when crawler điền giá trị mẫu, then giá trị thỏa mãn đồng thời: `options` → thuộc danh sách; `maxlength` → độ dài 1..maxlength; `pattern` → khớp toàn chuỗi (`re.fullmatch`); `input_type` email/number → đúng kiểu; field `required` → khác rỗng. Field vừa lộ ra sau khi chọn option được xử lý tiếp (có ngân sách chống vòng). Khi không sinh được giá trị hợp lệ (pattern không suy được mẫu, field disabled/hidden, locator không resolve), ghi field đó là unfilled kèm reason code và KHÔNG submit form với giá trị bịa/không hợp lệ; element của trang B mang cùng hình dạng + locator ladder như F-032. Nguồn: "tự điền dữ liệu mẫu vào form → bắt `field_rule` (required/pattern/maxlength/options)" [derived: luật thỏa mãn ràng buộc, nhánh skip-có-lý-do, tái dùng ladder F-032].
- AC-8 (Must): Given form submit phát sinh request xhr/fetch, when crawl chạy, then các entry mạng quan sát được trong tương tác đi qua `capture`/`derive_ops` của F-033: gộp theo path đã template (tăng `call_count`, hợp nhất status), bỏ static asset, khớp OpenAPI template trước, báo `har_drift`; chỉ ghi operation thực sự quan sát (không bịa); một trang lỗi adapter/mạng ghi `state=error` và crawl tiếp tục. Nguồn: "capture network ghi `api_op`" + "ghi `edge`/`api_op`" [derived: tái dùng bộ lọc/dedup/drift của F-033 và hành vi không dừng crawl của F-031].
- AC-9 (Must): Given crawl kết thúc với payload (pages, elements kèm field_rule, flows/flow_edges gồm edge do tương tác, api_ops), when lưu qua `SiteModelStore.save` rồi `load`, then đọc lại bằng đúng từng field và `site_hash` ổn định; lưu lần hai cùng crawl là no-op idempotent (số dòng không tăng); site đổi → `site_hash` mới, thêm dòng mới, dòng cũ còn (OD-3 của lean spec M-010). Nguồn: "mọi luồng quét đổ vào cùng một `SiteModel`" [derived: tái dùng hợp đồng F-035 + chính sách lịch sử OD-3].
- AC-10 (Must): Given SiteModel đã lưu từ AC-9, when chuỗi sinh chạy (`generate_all` rồi lưu suite qua Repository `create_suite` + `add_suite_case`), then `build_coverage_matrix` không còn dòng `MISSING` (mọi ràng buộc element, flow edge và api_op target có ≥1 case/scenario phủ), artifact Gherkin/case/script/api được ghi idempotent (chạy lần hai byte-identical), và `TestSuite` đã lưu có `suite_cases` xếp thứ tự trỏ tới các case sinh từ SiteModel đó; chạy lại cùng `site_hash` không tạo trùng suite/case. Nguồn: "mọi luồng quét đổ vào cùng một `SiteModel` → `build_coverage_matrix` → TestArchitect sinh suite theo coverage targets" + "Đầu ra SiteModel hoàn chỉnh làm nguồn sinh suite" + "đổ vào SiteModel → sinh bộ test" [derived: lưu suite qua Repository v10 (F-106 đã ship) thay vì chờ HTTP API M-032; khoá chống trùng suite/case do designer chốt].
- AC-11 (Must): Given form/link trỏ sang origin khác hoặc URL ngoài allowlist, hoặc đã chạm `max_depth`/`max_pages`, when crawler xét action đó, then không đi ra ngoài phạm vi: ghi edge với `to_url` và `external=1`, `to_page_id` NULL (đúng DDL migration 2), không thêm trang ngoài, không ghi network của nó thành `api_op`; chạm ngân sách thì dừng an toàn có `truncated_reason`; giá trị mẫu chỉ là dữ liệu tổng hợp/tất định, không đọc dữ liệu người dùng hay secret; submit cho ra cùng canonical URL/nội dung không đổi bị chặn để không lặp vô hạn. Nguồn: "theo dõi chuyển trang ghi `edge`" + crawl chỉ theo origin của `entry_url` (lean spec M-010) [derived: quy tắc ngân sách, chống vòng và dữ liệu mẫu tổng hợp].
- AC-12 (Should): Given cùng fixture site và cùng cấu hình, when context-aware crawl chạy hai lần, then thứ tự inventory và payload SiteModel (elements, flow_edges, api_ops, `site_hash`) giống hệt nhau (BFS tất định theo (depth, canonical URL), edge/op sắp xếp), và kết quả crawl báo các đếm: số trang, số form đã submit, số field đã điền, số field bị skip kèm reason, số edge, số api_op; crawl lần hai lên site không đổi không thêm dòng. Nguồn: "mở trang → đọc SiteModel → tự điền dữ liệu mẫu vào form → bắt `field_rule` ... → theo dõi chuyển trang ghi `edge` → capture network ghi `api_op`. Đầu ra SiteModel hoàn chỉnh làm nguồn sinh suite." [derived: tính tất định và báo cáo đếm].

## In Scope

- Entry crawler có ngữ cảnh (opt-in) trong `app/explorer/` (sửa `crawler.py`, tái dùng `element_model.py`, `api_capture.py`, `flow_graph.py`, `store.py`) — thêm bước tự điền form mẫu, theo chuyển trang do tương tác, capture network của tương tác.
- Sinh giá trị mẫu tất định từ `field_rule`; skip-có-lý-do khi không sinh được.
- Lắp payload SiteModel đầy đủ (pages, elements kèm field_rule, flows/flow_edges, api_ops) và lưu qua `SiteModelStore`.
- Chạy chuỗi sinh `generate_all` + `build_coverage_matrix` (0 MISSING) và lưu `TestSuite`/`suite_cases` qua Repository (schema v10 đã có).
- Báo cáo đếm của một lần crawl; thứ tự tất định.
- Test pytest cho AC-6..AC-12 trong `tests/explorer/`.

## Out of Scope

- Dịch vụ suite/API/suite run của M-032/F-108, assertion library F-109 (`app/suites/`) — lane anh em; F-105 chỉ tiêu thụ storage v10 đã ship.
- Bộ luật coverage oracle chặt hơn (≥1 happy + N negative...) của M-011/F-107.
- Các lane quét khác: M-021/F-122 (Android), M-022/F-123 (iOS), M-025/F-124 (vision/hybrid).
- Định tuyến provider/model (M-034), harness tự học (M-035), evidence ảnh/video (M-013/F-118), xuất tài liệu (M-033).
- Điền form bằng LLM/suy luận ngữ nghĩa; đăng nhập thật, credential, captcha, khu vực sau đăng nhập.
- Migration mới (schema giữ `SCHEMA_VERSION=10`; migration 2 đã đủ cột và `flow_edges`), thay đổi UI/route HTTP, thay đổi Rust, copy mã từ `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng QA (local, một người — Q-04) | owner/reader | Chạy crawl có ngữ cảnh + sinh suite cho project của mình; không auth/RBAC |
| Context-aware crawler (F-105) | writer trong phạm vi project | Chỉ ghi qua `SiteModelStore` và Repository (`create_suite`/`add_suite_case`), project-scoped |
| Browser port (M-009) | boundary | Mọi thao tác trang (navigate/type/click/form_attributes/network) đi qua port; không gọi mạng trực tiếp |
| LLM | none | F-105 không gọi LLM; giá trị mẫu tất định |

## Entities

- **Sample value** (transient): giá trị suy từ `field_rule` (options/pattern/maxlength/input_type/required), tất định, không lưu DB, không chứa secret.
- **Element.field_rule**: các cột đã có trên `elements` (migration 2) — `required`, `pattern`, `maxlength`, `input_type`, `options`; F-105 chỉ đọc/ghi qua hình dạng F-032.
- **FlowEdge** (do tương tác): bảng `flow_edges` (migration 2) — `from_page_id`, `to_page_id` (nullable), `to_url`, `trigger_element_id`, `external`, `flow_id`; unique `(flow_id, from_page_id, trigger_element_id, to_url)`.
- **ApiOp**: bảng `api_ops` (migration 2), điền qua F-033.
- **SiteModel payload**: pages/elements/flows/flow_edges/api_ops, `site_hash` + `schema_version` (F-035).
- **TestSuite / SuiteCase**: bảng `test_suites`/`suite_cases` (v10, F-106) — suite sinh từ SiteModel.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Hành vi mới nằm sau cờ opt-in tắt mặc định; tắt cờ thì `crawl()` giữ nguyên kết quả/test F-031 | AC-6 | P9 §5 "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9" |
| BR-2 | Chỉ đi trong cùng origin/allowlist và ngân sách (`max_depth`, `max_pages`); chuyển trang ra ngoài ghi `edge` với `external=1`, `to_page_id` NULL, không mở rộng, không capture network | AC-11 | lean spec M-010 + DDL migration 2 `flow_edges` |
| BR-3 | Giá trị mẫu là dữ liệu tổng hợp tất định suy từ `field_rule`; không đọc secret/dữ liệu người dùng; không suy được mẫu hợp lệ thì skip kèm reason, không submit giá trị bịa | AC-7, AC-11 | report §4.2 "tự điền dữ liệu mẫu" |
| BR-4 | Không thêm migration: dùng bảng migration 2 (`elements` đủ cột, `flow_edges`, `api_ops`) và v10 (`test_suites`/`suite_cases`); `SCHEMA_VERSION` giữ 10 | AC-9, AC-10 | `migrations.py` SCHEMA_VERSION=10; P9 §6.1 |
| BR-5 | Mọi nguồn quét đổ vào một `SiteModel` duy nhất; sinh test chỉ qua `build_coverage_matrix`/`generate_all`, không tạo mô hình song song | AC-10 | report §4.2 "Đầu ra chung" |
| BR-6 | Tất định + idempotent: cùng site → cùng thứ tự, `site_hash`, payload; lưu lại không tăng dòng; site đổi → dòng mới, giữ lịch sử | AC-9, AC-12 | lean spec M-010 NFR-2, OD-3 |
| BR-7 | Tái dùng hợp đồng F-032 (locator ladder), F-033 (template path/dedup/`har_drift`), F-034 (edge/flow), F-035 (round-trip) — không fork ngữ nghĩa | AC-7, AC-8, AC-9 | lean spec M-010 Acceptance Index |
| BR-8 | Chống lặp: một submit cho ra cùng canonical URL/nội dung không đổi không được submit lại; có ngân sách tương tác mỗi form | AC-7, AC-11 | report §4.2 (crawler có ngữ cảnh) |

## Testing Strategy

(populated by qa stage)
