---
id: F-033
name: API Capture
slug: api-capture
module-id: M-010
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:07Z
last-updated: 2026-12-09T03:23:09Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/api_capture.py
  - services/agent-orchestrator/tests/test/test_explorer_api_capture.py
  - services/agent-orchestrator/tests/explorer/test_api_capture_har.py
---
# Feature: API Capture

## Description

`app/explorer/api_capture.py` gom lưu lượng mạng mà adapter F-030 bắt được trong suốt crawl — lọc bỏ document/image/stylesheet/font — rồi quy mỗi XHR/fetch về một `api_op` duy nhất theo operation (method + path template), kèm `call_count`, `status` đã thấy và schema request/response suy ra từ mẫu thực. Khi project có đặc tả OpenAPI 3, module hợp nhất schema chính thức vào cùng operation (khớp theo `operationId`, nếu không có thì theo method + path) thay vì tạo bản ghi thứ hai; `source` ghi `har`/`openapi`/`merged` để truy vết nguồn. Cổng của tính năng là so khớp HAR chuẩn: tập operation bắt được phải bằng tập operation trong HAR của cùng phiên crawl.

## Business Intent

M-011 sinh test API từ `api_ops`; nếu capture thiếu operation thì test API bỏ sót endpoint, nếu thừa (mỗi lần gọi một bản ghi) thì coverage bị thổi phồng. Bắt đủ và gộp đúng theo operation cho ra danh sách endpoint đúng bằng sự thật quan sát được, đồng thời giữ schema để assertion có cơ sở.

## Flow Summary

Main: `NetworkEntry[]` từ F-030 trong lúc crawl → lọc `resource_type` thuộc {xhr, fetch} → chuẩn hoá URL về path template (`/users/42` → `/users/{id}`, query theo tên) → gom theo (method, path template) → dựng `api_op` (`call_count`, `statuses[]`, request/response schema mẫu). Alternate: có OpenAPI 3 → khớp operation và hợp nhất schema, giữ `source=merged`; cùng operation đã có → tăng `call_count`, không thêm dòng. Error: response body vượt trần (mặc định 1 MiB) → lưu phần đầu + `truncated=true` thay vì bỏ; API trả 5xx vẫn được ghi với `statuses` chứa 500.

## Acceptance Criteria

- AC-1 (Must): Given một phiên crawl trên fixture site kèm HAR chuẩn, when capture chạy, then tập operation `(method, path template)` bắt được bằng đúng tập operation trong HAR (không thiếu, không thừa) và mỗi operation có `status` khớp HAR. Nguồn: plan §2 P1 F-033 "Bắt đủ XHR/fetch so với HAR"; cổng "so khớp HAR".
- AC-2 (Must): Given project có OpenAPI 3 mô tả 3 endpoint cùng tồn tại trong HAR, when capture, then mỗi endpoint còn đúng một `api_op` với `source=merged` và schema lấy từ OpenAPI, không sinh bản ghi trùng. Nguồn: "hợp nhất OpenAPI 3 nếu có".
- AC-3 (Must): Given cùng một endpoint được gọi 5 lần với 5 id khác nhau, when capture, then chỉ có một `api_op` với `call_count=5` và path template đã gom tham số. Nguồn: "dedupe theo operation".
- AC-4 (Must): Given lưu lượng gồm document, stylesheet, image và font, when capture, then không tài nguyên nào trong số đó xuất hiện trong `api_ops`. Nguồn: [derived: "XHR/fetch" loại trừ tài nguyên tĩnh].
- AC-5 (Must): Given một endpoint trả HTTP 500 trong phiên crawl, when capture, then operation của nó vẫn có mặt với `statuses` chứa 500 (không bị coi là lỗi capture và bị bỏ). Nguồn: negative control P1 "trang lỗi 500 vẫn vào inventory ở trạng thái `error`" [derived: cùng nguyên tắc không che giấu lỗi].

## In Scope

- `app/explorer/api_capture.py`: lọc XHR/fetch, chuẩn hoá path template, gộp theo operation, `call_count`, schema mẫu.
- Hợp nhất OpenAPI 3 (`operationId` hoặc method + path) với `source` truy vết.
- Fixture site + HAR chuẩn dùng làm cổng.

## Out of Scope

- Gọi API trực tiếp để kiểm thử (M-011 F-040 sinh test API).
- Suy schema đầy đủ từ N mẫu (chỉ mẫu + optional fields) và validate JSON Schema nâng cao.
- GraphQL, WebSocket, gRPC — chỉ XHR/fetch theo plan.
- Sửa/ghi đè đặc tả OpenAPI của project.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Adapter F-030 | provider | Cấp `NetworkEntry[]` trong phiên crawl |
| Crawler F-031 | caller | Điều khiển phiên crawl mà capture chạy trong đó |
| F-035 SiteModel store | consumer | Lưu `api_ops` |
| M-011 (F-036, F-040) | consumer | Đọc `api_ops` để sinh test API |
| QA/CI | verifier | So khớp với HAR và fixture OpenAPI |

## Entities

- `ApiOp {method, path_template, statuses[], call_count, request_schema, response_schema, source, truncated}`.
- `NetworkTrace {entries[], har_ref}` — đầu vào quan sát được.
- `CaptureResult {ops[], ignored_count, har_drift[]}`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-033-BR-1 | Tập operation bắt được phải bằng tập operation trong HAR của cùng phiên | api capture | plan §2 P1 F-033 (cổng "so khớp HAR") |
| F-033-BR-2 | Một operation = một `api_op`; gọi lặp chỉ tăng `call_count` | api capture | plan §2 P1 F-033 |
| F-033-BR-3 | OpenAPI 3 là nguồn schema ưu tiên khi có; không tạo bản ghi song song | api capture | plan §2 P1 F-033 |
| F-033-BR-4 | Tài nguyên tĩnh không vào `api_ops` | api capture | [derived: chỉ XHR/fetch] |
| F-033-BR-5 | API lỗi 5xx vẫn được ghi với status thật | api capture | [derived: nguyên tắc negative control P1] |

## Testing Strategy

Cổng: `python -m pytest services/agent-orchestrator/tests/explorer/test_api_capture_har.py -q` — replay trace của fixture site rồi so tập operation với `tests/fixtures/api/site.har`; case OpenAPI dùng `tests/fixtures/api/openapi.json`. Negative control: bỏ một operation khỏi trace → AC-1 fail; thêm stylesheet vào trace → AC-4 fail; gọi 5 id khác nhau → AC-3 fail nếu sinh 5 dòng. 0 `pytest.skip`: HAR và OpenAPI là fixture tĩnh, không cần mạng. Đề xuất của BA; QA wave 1 chốt.
