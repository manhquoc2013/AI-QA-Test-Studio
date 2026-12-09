---
id: F-031
name: Crawler &amp; Page Inventory
slug: crawler-inventory
module-id: M-010
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:06Z
last-updated: 2026-12-09T03:23:08Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/crawler.py
  - services/agent-orchestrator/app/explorer/__init__.py
  - services/agent-orchestrator/tests/test/test_explorer_crawler.py
  - services/agent-orchestrator/tests/explorer/test_crawler_fixture.py
---
# Feature: Crawler &amp; Page Inventory

## Description

`app/explorer/crawler.py` là bộ thu thập đầu tiên của M-010: từ `entry_url` của một project nó duyệt site theo BFS có giới hạn, mở mỗi trang qua adapter F-030, và ghi inventory gồm `url`, `title`, `status_code`, `state` (`ok`/`error`), `depth`, `parent_url` và `content_hash`. Thứ tự duyệt là tất định — depth tăng dần rồi URL đã chuẩn hoá theo alphabet — nên hai lần chạy cùng input cho ra cùng inventory, cùng thứ tự và cùng `site_hash` ở F-035. Dedupe chạy hai lớp: URL chuẩn hoá (bỏ fragment, sắp lại query) và `content_hash` (URL alias cùng nội dung ghi `duplicate_of` thay vì thành trang thứ hai). `max_depth` và `max_pages` cấu hình được (mặc định 3 và 200). Trang trả HTTP ≥ 400 vẫn vào inventory với `state=error` — biến mất khỏi inventory là che giấu lỗi thật của sản phẩm.

## Business Intent

SiteModel chỉ đáng tin nếu danh sách trang là đầy đủ và lặp lại được. Crawl 20 trang ≤ 120 s là điều kiện ra của P1, và "100% trang reachable có inventory" là điều kiện để M-011 tính coverage mà không bỏ sót trang. Trang lỗi 500 phải hiện diện ở `state=error` để Analyzer (P4) nhìn thấy lỗi sản phẩm thay vì một site "sạch" giả tạo.

## Flow Summary

Main: `entry_url` → chuẩn hoá URL → queue BFS (depth 0) → với mỗi trang: F-030 `navigate` + `snapshot` → ghi inventory row (`state=ok`, `status_code`, `content_hash`, `title`) → trích link nội bộ cùng origin → enqueue nếu `depth < max_depth`, URL chưa thấy và `max_pages` chưa đạt. Alternate: URL đã thấy → bỏ qua; nội dung trùng `content_hash` với trang đã thăm → ghi `duplicate_of` và không crawl link của nó. Error: HTTP ≥ 400 hoặc lỗi mạng → row `state=error` + `status_code`, crawl đi tiếp; chạm `max_pages` → dừng an toàn, ghi `truncated_reason=max_pages`; `max_depth` chặn link sâu hơn mà không đánh dấu trang là lỗi.

## Acceptance Criteria

- AC-1 (Must): Given fixture server có đúng 20 trang liên kết được (1 trang trả HTTP 500), when crawl chạy, then lời gọi kết thúc trong ≤ 120 s (đo wall-clock) và inventory chứa đủ 20 dòng. Nguồn: plan §2 P1 F-031 "20 trang ≤120 s"; điều kiện ra "crawl 20 trang ≤120 s; 100% trang reachable có inventory".
- AC-2 (Must): Given cùng một fixture site, when crawl chạy hai lần, then danh sách inventory (url, depth, thứ tự phần tử) giống hệt nhau từng phần tử. Nguồn: "thứ tự xác định".
- AC-3 (Must): Given một URL được hai trang cùng liên kết và một cặp URL khác nhau có cùng `content_hash`, when crawl, then mỗi URL chuẩn hoá chỉ có đúng một dòng inventory và URL trùng nội dung mang `duplicate_of` trỏ về bản ghi gốc, không sinh dòng thứ hai. Nguồn: "dedupe URL+hash" [derived: hai lớp URL và content-hash là cách hiện thực cụm "URL+hash"].
- AC-4 (Must): Given `max_depth=1` và `max_pages=5` trên site 20 trang, when crawl, then số trang được thăm ≤ 5, depth lớn nhất ≤ 1, và lý do dừng được ghi lại (`truncated_reason`). Nguồn: "depth/page cấu hình".
- AC-5 (Must): Given trang fixture trả HTTP 500, when crawl, then dòng của nó có `state=error` và `status_code=500`, crawl kết thúc bình thường và mọi trang reachable còn lại vẫn có inventory. Nguồn: negative control P1 "trang lỗi 500 vẫn vào inventory ở trạng thái `error` (không biến mất, không làm sập crawl)".

## In Scope

- `app/explorer/crawler.py`: BFS có giới hạn, chuẩn hoá URL, dedupe URL + `content_hash`, inventory row cho cả trang lỗi.
- Cấu hình `max_depth`, `max_pages`, `timeout` toàn crawl; lý do dừng được ghi lại.
- Fixture site tĩnh 20 trang (1 trang lỗi 500) phục vụ test trên 127.0.0.1.

## Out of Scope

- Trích element/form (F-032), bắt API (F-033), dựng flow graph (F-034) — crawler chỉ giao inventory + snapshot thô.
- Đăng nhập, captcha, session "record once" — open decision OD-1 của module.
- Crawl song song nhiều worker và crawl site ngoài phạm vi origin của `entry_url`.
- Sinh test hay coverage — M-011.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng QA (local) | caller | Chọn project + `entry_url`, chạy crawl, xem inventory |
| Adapter F-030 | provider | Cung cấp `navigate`/`snapshot`/`network` cho từng trang |
| F-032 / F-033 / F-034 / F-035 | consumer | Nhận inventory làm đầu vào |
| QA/CI | verifier | Chạy cổng `test_crawler_fixture.py` trên fixture site |

## Entities

- `PageInventoryRow {url, canonical_url, title, status_code, state, depth, parent_url, content_hash, duplicate_of, truncated_reason}`.
- `CrawlConfig {entry_url, max_depth, max_pages, timeout_ms}`.
- `CrawlResult {rows[], visited_count, elapsed_ms, truncated_reason}`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-031-BR-1 | Thứ tự duyệt tất định: depth tăng dần, rồi URL chuẩn hoá theo alphabet | crawler | plan §2 P1 F-031 |
| F-031-BR-2 | Dedupe theo URL chuẩn hoá và `content_hash`; không bao giờ hai dòng cho cùng nội dung | crawler | plan §2 P1 F-031 |
| F-031-BR-3 | Trang HTTP ≥ 400 vẫn vào inventory với `state=error`; crawl không dừng vì một trang lỗi | crawler | negative control P1 |
| F-031-BR-4 | `max_depth`/`max_pages` chặn cứng; chạm trần phải ghi `truncated_reason` thay vì im lặng | crawler | plan §2 P1 F-031 |
| F-031-BR-5 | Chỉ theo link cùng origin với `entry_url` | crawler | [derived: giữ crawl trong phạm vi một site, khớp `site_models.entry_url`] |

## Testing Strategy

Cổng: `python -m pytest services/agent-orchestrator/tests/explorer/test_crawler_fixture.py -q` trên fixture site tĩnh 20 trang (1 trang 500) phục vụ ở 127.0.0.1. Negative control: bỏ một dòng inventory → AC-1 fail; bỏ sort → AC-2 fail; crawl lại toàn bộ thay vì dedupe → AC-3 fail; đổi sang `state=ok` cho trang 500 → AC-5 fail. 0 `pytest.skip`: fixture site là tất định, không có lý do skip — test skip làm cổng đỏ. Đề xuất của BA; QA wave 1 chốt.
