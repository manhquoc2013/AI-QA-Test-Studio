---
id: F-092
name: Report Diagrams
slug: report-diagrams
module-id: M-027
status: proposed
classification: local
priority: medium
created: 2026-12-19T02:50:57Z
last-updated: 2026-12-19T04:29:57Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/report.py
  - services/agent-orchestrator/app/evidence/campaign_report.py
  - services/agent-orchestrator/tests/test/test_report_diagram.py
---
# Feature: Report Diagrams

## Description

F-092 thêm sơ đồ **SVG inline tự chứa** vào báo cáo evidence từng case (`report.html` do `render_bundle_report` sinh, `app/evidence/report.py:39-102`) và trang campaign (`campaign-report.html` do `campaign_report.render`/`write` sinh, `app/evidence/campaign_report.py:150-270`) để người đọc thấy ngay tổng quan kết quả (ví dụ phân bố PASS/FAIL/UNKNOWN/SKIPPED, thời lượng các case) mà không cần mở ứng dụng. Sơ đồ chỉ được dùng bốn phần tử `svg`, `rect`, `path`, `text`; mọi nhãn/giá trị nội suy đều escape XML; không `<script>`, không `on*`, không `<foreignObject>`, không `href`/URL ngoài; trang vẫn là một file HTML duy nhất render dưới CSP nền `default-src 'none'`; output là golden snapshot tất định; campaign 50 case render ≤200ms và file ≤200KB. Không dùng Mermaid/CDN.

## Business Intent

Báo cáo QA chỉ hữu ích khi người nhận (QA, CI operator, stakeholder) đọc được kết luận trong vài giây; một bảng số thuần buộc họ tự suy ra bức tranh tổng thể. Đồng thời báo cáo phải mở được offline và không bao giờ trở thành bề mặt thực thi mã hoặc rò rỉ dữ liệu ra ngoài: không asset ngoài, không script, không URL, nhãn lấy từ dữ liệu case không được biến thành markup. Sơ đồ inline giữ trọn các bảo đảm hiện có của M-013/F-047 và F-045 trong khi thêm phần trực quan tức thời.

## Flow Summary

**Main:** `render_bundle_report` (case) hoặc `campaign_report.render` (campaign) nhận dữ liệu bundle/campaign đã xác minh → dựng mô hình sơ đồ thuần từ dữ liệu (vd. counts, danh sách case, failures) → sinh chuỗi `<svg>` chỉ với `svg/rect/path/text`, mọi text/label/attribute escape XML → nhúng inline vào đúng một trang HTML cùng meta CSP `default-src 'none'` → `campaign_report.write` ghi atomic (như hiện tại).
**Alternate:** campaign 0 case hoặc không có dữ liệu để vẽ sơ đồ ⇒ trang vẫn render hợp lệ, bỏ khối sơ đồ, không lỗi; render lặp lại cùng input ⇒ output byte-identical (golden).
**Error:** nhãn/case id chứa `<script>`, `&`, `"`, `'`, `on*`, `href`, URL ngoài ⇒ tất cả thành text đã escape, 0 phần tử/attribute cấm và 0 URL ngoài xuất hiện trong output; `write` vẫn không ném lỗi vào đường hoàn tất campaign (giữ nguyên hành vi hiện có).

## Acceptance Criteria

- AC-6 (Must): Given một evidence bundle hoặc một campaign summary, when render `report.html` (`render_bundle_report`) và `campaign-report.html` (`campaign_report.render`/`write`), then output là đúng 1 file HTML tự chứa (style và SVG inline, ảnh screenshot vẫn là `data:` URI như hiện có), chứa 0 URL ngoài (không `http://`/`https://`/`//host`/asset CDN trong HTML hay SVG), và meta CSP giữ nền `default-src 'none'` không thêm directive nào cho phép script hoặc origin từ xa (xem OD-5 về các directive `img-src data:`/`style-src 'unsafe-inline'` hiện có). [nguồn: phu-luc-P7 §D F-092: "1 file HTML, 0 URL ngoài, render dưới CSP `default-src 'none'`"; module-brief §Purpose "CSP default-src 'none'"; services/agent-orchestrator/app/evidence/report.py:18,55; services/agent-orchestrator/app/evidence/campaign_report.py:196-209]
- AC-7 (Must): Given dữ liệu case/campaign có nhãn độc hại (chứa `<script>alert(1)</script>`, `&`, `"`, `'`, `onclick=`, `href=`, URL ngoài), when render sơ đồ SVG, then markup sinh ra chỉ dùng bốn phần tử `svg`/`rect`/`path`/`text`, có 0 `<script>`, 0 attribute `on*`, 0 `<foreignObject>`, 0 `href`/`xlink:href`; mọi text/label/attribute được escape XML nên payload chỉ xuất hiện dưới dạng text literal, không thành thẻ hay attribute. [nguồn: phu-luc-P7 §D F-092: "0 `<script>`/`on*`/`<foreignObject>`/`href`, golden snapshot tất định"; module-brief §Purpose "chỉ svg/rect/path/text, escape XML"]
- AC-8 (Must): Given cùng một input HTML/campaign (kể cả 50 case), when render sơ đồ hai lần (kể cả sau khi đổi thứ tự khoá dict đầu vào), then output là golden snapshot tất định — byte-identical giữa hai lần render và khớp file golden đã chốt trong test (không timestamp/random/id ngẫu nhiên trong SVG). [nguồn: phu-luc-P7 §D F-092: "golden snapshot tất định"; module-brief §Purpose "golden"; ke-hoach-nang-cap-P7 §G "test_report_diagram.py"]
- AC-9 (Must): Given một campaign có 50 case, when render trang campaign kèm sơ đồ, then thời gian render ≤200ms (đo trên phần render thuần, không tính I/O đĩa), và kích thước `campaign-report.html` ≤200KB (≤204800 byte). [nguồn: phu-luc-P7 §D F-092: "campaign 50 case ≤200ms, file ≤200KB"]
- AC-10 (Must): Given campaign/summary rỗng (0 case) hoặc thiếu dữ liệu để vẽ sơ đồ, when render và `campaign_report.write`, then trang vẫn là HTML hợp lệ và giữ nguyên nội dung hiện có (bảng case, counts, mục case lỗi), không ném ngoại lệ, không có SVG hỏng; `write` vẫn ghi atomic qua file tạm rồi `os.replace` và không ném lỗi vào đường hoàn tất campaign (hành vi hiện có được giữ nguyên). [derived: đường biên/negative control cho input rỗng, giữ bất biến ở services/agent-orchestrator/app/evidence/campaign_report.py:10-12,138-147,230-270]

## In Scope

- Sinh SVG inline thuần server-side (chỉ `svg`/`rect`/`path`/`text`) cho `render_bundle_report` (`app/evidence/report.py:39-102`) và `campaign_report.render`/`write` (`app/evidence/campaign_report.py:150-270`)
- Escape XML mọi text/label/attribute; bảng màu, toạ độ, thứ tự phần tử tất định
- Giữ 1 file HTML tự chứa, CSP nền `default-src 'none'`, không thêm script/URL/asset ngoài
- Golden snapshot test tất định + ngân sách hiệu năng/kích thước (50 case ≤200ms, file ≤200KB)
- Seam đọc/ghi (chỉ hai file): `app/evidence/report.py:39-102`, `app/evidence/campaign_report.py:150-270`

## Out of Scope

- Không Mermaid, không CDN, không external font/CSS/JS/ảnh/SVG ngoài, không `<script>`, `on*`, `<foreignObject>`, `href`, không URL ngoài
- Không sửa `app/evidence/store.py`, `app/campaigns/service.py`, `app/extensions/**`, `app/skills/**`, `app/agents/**`, `app/storage/migrations.py`, `app/targets/**`, `app/browser/a11y_snapshot.py`, `app/cli/**`, `app/ingestion/**`
- Không thêm HTTP route mới, không đổi `V2_KINDS`/evidence kind/verdict machine, không đổi cấu trúc `campaign-summary.json`
- Không copy mã từ `knowledges/` (D-10); không thêm dependency runtime mới
- Không chạm module M-026 đã phát hành; không đổi hành vi báo cáo ngoài việc thêm khối sơ đồ inline

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator / QA reader / stakeholder | reader | Mở `report.html` / `campaign-report.html` offline (file://) dưới CSP nền `default-src 'none'`; không cần mạng |
| Report renderer (M-013 evidence report, F-045 campaign report) | pure writer | Sinh HTML+SVG từ dữ liệu đã xác minh; không đọc file lạ, không gọi mạng, không spawn process |
| Browser / HTML consumer | none (active content) | 0 script/URL ngoài; SVG chỉ gồm hình học và text |
| Anonymous network caller | none | Báo cáo là file tĩnh; F-092 không mở bề mặt HTTP nào |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| Evidence report HTML (`report.html`) | Một file tự chứa (`render_bundle_report`); thêm khối `<svg>` inline; CSP nền `default-src 'none'` |
| Campaign report HTML (`campaign-report.html`) | Một file (`campaign_report.render`/`write`); bảng case hiện có + sơ đồ SVG inline; ≤200KB với 50 case |
| Diagram model (đầu vào thuần) | Dữ liệu tổng hợp từ counts/cases/failures của bundle/campaign; schema chính xác do design chốt (OD-4) |
| Golden snapshot | Chuỗi HTML/SVG kỳ vọng cố định trong test, byte-identical mỗi lần render |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-6 | SVG chỉ dùng `svg`/`rect`/`path`/`text`; escape XML mọi text/label/attribute; cấm `<script>`, `on*`, `<foreignObject>`, `href` | diagram | module-brief §Purpose; phu-luc-P7 §D F-092(2) |
| BR-7 | Báo cáo là 1 file HTML tự chứa, 0 URL ngoài, CSP nền `default-src 'none'`, không nới cho script/remote | report/campaign HTML | module-brief §Purpose; phu-luc-P7 §D F-092(1); report.py:18,55; campaign_report.py:200 |
| BR-8 | Golden snapshot tất định: cùng input → cùng byte, không timestamp/random | diagram | phu-luc-P7 §D F-092(2); plan §G |
| BR-9 | Hiệu năng/kích thước: campaign 50 case render ≤200ms, `campaign-report.html` ≤200KB | campaign report | phu-luc-P7 §D F-092(3) |
| BR-10 | Giữ nguyên nội dung báo cáo hiện có, `campaign_report.write` atomic và không ném lỗi vào đường hoàn tất campaign | report/campaign HTML | campaign_report.py:10-12,138-147,230-270 |

## Testing Strategy

Test bắt buộc: `services/agent-orchestrator/tests/test/test_report_diagram.py`; lệnh chạy chính xác (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_report_diagram.py -q`. Chạy cặp theo triage: `python -m pytest tests/test/test_skill_catalog_budget.py tests/test/test_report_diagram.py -q`; cổng lint `python -m ruff check app tests` (cwd `services/agent-orchestrator`), bất biến `python scripts/check_layers.py` (cwd `.`), gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Fixture đề xuất: summary 50 case (đo ≤200ms và file ≤200KB); nhãn/case id chứa `<script>`, `&`, `"`, `onclick=`, `href=`, URL ngoài (assert whitelist phần tử + 0 URL ngoài + escape); campaign rỗng 0 case; golden snapshot so byte-identical 2 lần render; assertion CSP và không có `<script>`/`on*`/`<foreignObject>`/`href` trong output cả `report.html` lẫn `campaign-report.html`. Không gọi mạng, không trình duyệt thật.
