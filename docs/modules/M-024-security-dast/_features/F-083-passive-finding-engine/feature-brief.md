---
id: F-083
name: Passive Finding Engine
slug: passive-finding-engine
module-id: M-024
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:22Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/api_capture.py
  - services/agent-orchestrator/app/explorer/store.py
  - services/agent-orchestrator/app/browser/mcp_binding.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/security/secret_masker.py
  - services/agent-orchestrator/tests/test/test_passive_finding_engine.py
---
# Feature: Passive Finding Engine

## Description

F-083 là engine phát hiện finding **thụ động** của module DAST: chỉ đọc dữ liệu đã quan sát được (bản ghi `api_ops` trong SiteModel và entry network đã chuẩn hoá từ `normalize_network`/`api_capture`: `method`, `url`/`path_template`, `status`, `resource_type`, header/cookie metadata) để sinh finding có `rule_id`, `title`, `severity` (`low|medium|high|critical`), `confidence` (`low|medium|high`), `target_url` (đã mask) và `dedupe_key`, ghi vào bảng v7 `security_findings` cùng row `scan_runs` (`mode='passive'`). Engine không bao giờ gửi request, không mở socket, không spawn tiến trình, không gọi LLM; nó không chạy ngoài phạm vi scope `opt_in=1` + include/exclude (F-082), khử trùng theo `dedupe_key`, tôn trọng `budget` của run và không bao giờ phát tán secret thô.

## Business Intent

Giảm rủi ro bảo mật web mà không phải chạy công cụ quét chủ động hay proxy MITM: tận dụng lưu lượng/API đã có của đường khám phá (api_ops + network) để chỉ ra cấu hình yếu (thiếu header bảo mật, lộ banner, cookie không cờ, HTTP thay vì HTTPS, tham số nhạy cảm trong URL…) với độ tin cậy rõ ràng, ít nhiễu. Mặc định tắt và chỉ chạy trong phạm vi người dùng opt-in; mỗi finding có khoá dedupe tất định để chạy lại không nhân đôi và để cổng verdict (F-084) đếm đúng.

## Flow Summary

Khi `security.scan.enabled=true` và một scope `opt_in=1` (F-082) tồn tại, `SecurityScanService` tạo `scan_runs` (`mode='passive'`, `status='running'`, `budget`), rồi thu thập ứng viên từ hai nguồn đã có: (a) row `api_ops` của SiteModel mới nhất/được chỉ định (method, path_template, statuses, call_count, request/response schema, source) và (b) entry network chuẩn hoá (method, url, status, resource_type). Từng ứng viên đi qua bộ lọc phạm vi (origin của scope `opt_in=1`, include/exclude, exclude thắng include); ứng viên ngoài phạm vi bị bỏ, không đọc tiếp. Trong phạm vi, engine chuẩn hoá đích (origin + path, query đưa về dạng đã mask), chạy tập rule thụ động thuần (mỗi rule trả `rule_id`, `title`, `severity`, `confidence` theo bảng cố định), tính `dedupe_key` tất định và ghép cặp (severity, confidence) vào ma trận phân loại `info|note|warn|gate`. Finding trùng `dedupe_key` trong cùng run (ví dụ cùng xuất hiện ở `api_ops` và network) chỉ ghi 1 row `security_findings`. Khi hết ứng viên hoặc chạm `budget`, run kết thúc với `status='completed'` hoặc `completed_truncated` và `finished_at`; nếu lỗi ⇒ `status='failed'` (không bao giờ PASS). Alternately không có ứng viên nào → run `completed`, 0 finding. Error: thiếu opt-in/settings ⇒ từ chối trước khi đọc dữ liệu (F-082), input hỏng được bỏ qua an toàn, secret thô không xuất hiện trong bất kỳ output nào.

## Acceptance Criteria

- AC-1 (Must): Given một fixture gồm row `api_ops` và entry network đã chuẩn hoá, when engine chạy một passive run, then mọi finding được sinh chỉ từ dữ liệu đầu vào đó: 0 HTTP/socket request ra ngoài, 0 subprocess, 0 lời gọi LLM (guard network/socket/subprocess fail nếu có); cùng input cho cùng tập finding (thứ tự chuẩn hoá, output tất định); không có input nào ⇒ 0 finding. [nguồn: module-brief "engine finding thụ động trên api_ops/network (severity × confidence, dedupe)"; task brief "where passive findings are computed"; kế hoạch P7 §1.3 passive-first.]

- AC-2 (Must): Given các cặp (severity, confidence) hợp lệ, when một rule thụ động sinh finding, then mỗi finding có `rule_id` không rỗng và ổn định, `title` không rỗng (đã mask), `severity` thuộc `{low, medium, high, critical}`, `confidence` thuộc `{low, medium, high}`, `target_url` và `dedupe_key`; cặp (severity, confidence) ánh xạ đúng ma trận cố định: `gate` = {(critical, high), (critical, medium), (high, high)}; `warn` = {(critical, low), (high, medium), (medium, high)}; `note` = {(high, low), (medium, medium), (low, high)}; `info` = {(medium, low), (low, low), (low, medium)}; rule không được phát ra giá trị severity/confidence ngoài tập đóng (bị từ chối/lỗi typed, không ghi row). [nguồn: module-brief "severity × confidence, dedupe"; task brief "severity × confidence matrix". Bảng ánh xạ cụ thể là giả định do phụ lục P7 không có trong worktree — xem OD-2.]

- AC-3 (Must): Given scope `opt_in=1` cho `https://app.example.test` với `security.scan.exclude=["/admin/*"]` và `security.scan.include=["/api/*", "/admin/*"]`, when engine nhận các ứng viên `/api/orders`, `/admin/users`, `/public/x` và `https://other.example.test/api/y`, then chỉ `/api/orders` (origin khớp + include khớp + exclude không khớp) được đánh giá; `/admin/users` bị loại vì exclude thắng include; `/public/x` bị loại vì không khớp include; origin lạ bị loại; các ứng viên bị loại sinh 0 finding và 0 row `security_findings`; scope có `opt_in=0` không đóng góp ứng viên nào. [nguồn: module-brief "scan scopes include/exclude + opt-in"; task brief "include/exclude scope enforcement".]

- AC-4 (Must): Given hai quan sát cùng một đích (một từ `api_ops` và một từ network) sinh cùng `rule_id` + `method` + đích chuẩn hoá, when engine ghi finding trong một passive run, then chúng có cùng `dedupe_key` tất định (`sha256` trên chuỗi canon của `rule_id`, `method`, origin+path đã chuẩn hoá — query bị loại/mask) và chỉ tạo đúng 1 row `security_findings` trong run đó; cùng input ở run thứ hai tạo `dedupe_key` y hệt; khác `rule_id`/method/path ⇒ `dedupe_key` khác; thay đổi thứ tự ứng viên không đổi kết quả. [nguồn: module-brief "dedupe"; task brief "dedupe key"; `migrations.py:474-484` cột `dedupe_key TEXT NOT NULL`. Công thức canon cụ thể do design chốt — xem OD-2.]

- AC-5 (Must): Given `scan_runs` row cho passive run với `budget` nguyên dương, when engine xử lý N ứng viên trong phạm vi, then row `scan_runs` được cập nhật đúng `mode='passive'`, `status` thuộc tập đóng `{completed, completed_truncated, failed, blocked}`, `budget`, `finished_at`; mỗi finding ghi vào `security_findings` với `scan_run_id`/`project_id` hợp lệ (FK v7 CASCADE); nếu N > budget thì chỉ `budget` ứng viên đầu (theo thứ tự canon) được xử lý, `status='completed_truncated'`, số finding không vượt quá số ứng viên đã xử lý; `budget=0` áp trần mặc định của module; lỗi bất ngờ ⇒ `status='failed'`, finding của run lỗi không được tính là hoàn tất. [nguồn: module-brief "engine finding thụ động trên api_ops/network"; `migrations.py:465-484` DDL `scan_runs`/`security_findings` (cột `status` dòng 470, `budget` dòng 471 — tập giá trị `status` đóng do module định nghĩa, OD-2); kế hoạch P7 §1.3 không thêm migration.]

- AC-6 (Must): Given ứng viên chứa secret thô (API key/JWT/password/connection string/private key) trong query string, header `Authorization`/`Cookie` hoặc mô tả, when engine sinh finding, ghi `security_findings`/`scan_runs` và trả kết quả qua API, then `title`/`target_url`/mọi text finding không chứa secret thô (query value được che bằng placeholder `[REDACTED_*]` qua `SecretMasker.mask`/`mask_value`), leak-scan trên output (finding rows, response JSON, log) cho 0 secret thô; secret chỉ được dùng để nhận diện (giá trị không bao giờ được echo nguyên văn). [nguồn: AGENTS.md "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)."; task brief "secret never echoed raw"; module-brief "Không nhúng proxy MITM/engine, không copy Open Suite (AGPL — chỉ học mẫu D-10)".]

- AC-7 (Must): Given fixture sạch (chỉ HTTPS, đủ header bảo mật, không lộ banner phiên bản, cookie có cờ, path không chứa tham số nhạy cảm) hoặc SiteModel/network rỗng, when engine chạy passive run trong phạm vi, then 0 finding và 0 row `security_findings` được tạo, run kết thúc `status='completed'` (negative control cho false positive); ngược lại fixture có một đích vi phạm rõ ràng (ví dụ URL `http://...`) sinh đúng finding tương ứng với `rule_id` ổn định. [nguồn: module-brief "engine finding thụ động trên api_ops/network (severity × confidence, dedupe)"; task brief "passive finding engine".]

## In Scope

- Package engine thụ động mới trong `services/agent-orchestrator/app/security_scan/` (tên package do design chốt — xem OD-1): model finding, tập rule thụ động thuần (không I/O, không mạng), ma trận `(severity, confidence) → tier`, tính `dedupe_key`, chuẩn hoá/che đích.
- Đọc nguồn đã có: `api_ops` qua `SiteModelStore` (`app/explorer/store.py:423-443`) và entry network đã chuẩn hoá qua `normalize_network` (`app/browser/mcp_binding.py:602-633`) / `app/explorer/api_capture.py`; không thu thập mạng mới.
- Ghi `scan_runs` và `security_findings` bằng đúng schema v7 đã có (không migration); áp bộ lọc phạm vi F-082 (origin scope `opt_in=1` + include/exclude), áp `budget`, khử trùng theo `dedupe_key` trong run.
- Mask mọi text finding/đích qua `SecretMasker` (`app/security/secret_masker.py`) trước khi lưu/trả.
- Service điều phối passive run (`SecurityScanService`/`run_passive_scan`) gọi được từ API/route `/security/scans` (F-082/F-084 dùng chung) và từ test/in-process.
- Test bắt buộc (đề xuất tên, QA wave 1 chốt): `services/agent-orchestrator/tests/test/test_passive_finding_engine.py`.
- Seam đọc (read-only): `app/explorer/store.py`, `app/explorer/api_capture.py`, `app/browser/mcp_binding.py`, `app/storage/migrations.py`, `app/security/secret_masker.py`.

## Out of Scope

- Mọi hành vi chủ động: gửi request, fuzz, inject payload, crawl, proxy MITM, quét cổng, engine nhúng (F-085 chỉ là adapter opt-in kép khoá, không nhúng engine).
- Quyết định verdict/cổng `fail_on` và ghi evidence `scan_report` (F-084); API quản lý scope/settings (F-082).
- Thêm bảng/cột/migration (`SCHEMA_VERSION` giữ 7), đổi `V2_KINDS`, đổi `ipc.schema.json`/Rust IPC.
- Gọi LLM, dùng model để suy luận finding, thêm dependency runtime ngoài stdlib + SQLite; copy mã từ `knowledges/` (D-10).
- Sửa module khác: `app/evidence/report.py`, `app/evidence/campaign_report.py` (M-027), `app/agents/**` (M-023), `app/campaigns/**` (F-084 mới chạm), `_state.md`, `docs/intel/**`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `SecurityScanService` (nội bộ) | execute | Tạo/cập nhật `scan_runs`, gọi engine trên dữ liệu đã có, ghi `security_findings`; chịu kiểm opt-in F-082 |
| Operator (HTTP loopback + Bearer TM-1) | write (trigger) | Yêu cầu chạy passive scan qua `/security/scans`; đọc finding của project mình |
| Engine thụ động (`PassiveFindingEngine`) | read-only | Chỉ đọc metadata ứng viên đã chuẩn hoá trong phạm vi; 0 outbound, 0 quyền ghi ngoài DB/row do service giao |
| Người dùng cục bộ (Q-04) | read | Xem finding/report; không RBAC nhiều người |
| Anonymous network caller | none | Mọi route sau `_require_settings_token`: 401 trước khi đọc body |

## Entities

- `scan_runs` (v7, không đổi): `id` PK, `project_id` FK CASCADE, `scope_id` FK `scan_scopes(id) ON DELETE CASCADE`, `mode` CHECK `('passive','active')`, `status` (tập đóng của module: `running|completed|completed_truncated|failed|blocked`), `budget` INTEGER NOT NULL DEFAULT 0, `created_at`, `finished_at`.
- `security_findings` (v7, không đổi): `id` PK, `scan_run_id` FK `scan_runs(id) ON DELETE CASCADE`, `project_id` FK `projects(id) ON DELETE CASCADE`, `rule_id` TEXT NOT NULL, `title` TEXT NOT NULL, `severity` TEXT NOT NULL (`low|medium|high|critical`), `confidence` TEXT NOT NULL (`low|medium|high`), `target_url` TEXT (đã mask), `dedupe_key` TEXT NOT NULL, `created_at` TEXT NOT NULL.
- `Finding` (in-memory, hợp đồng engine → service): `rule_id`, `title`, `severity`, `confidence`, `tier` (`info|note|warn|gate`), `method`, `target_url` (masked), `dedupe_key`.
- `CandidateObservation` (đầu vào engine): nguồn `api_ops|network`, `method`, `url` hoặc `path_template`, `status`, `resource_type`, metadata header/cookie đã chuẩn hoá (không chứa body thô).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-083-1 | Engine thụ động tuyệt đối: chỉ đọc `api_ops`/network đã quan sát, 0 request/socket/subprocess/LLM, tất định theo input | AC-1 | module-brief; task brief "passive finding engine"; kế hoạch P7 §1.3 |
| BR-083-2 | Finding có tập giá trị đóng: `severity ∈ {low,medium,high,critical}`, `confidence ∈ {low,medium,high}`; ma trận cố định `gate/warn/note/info` | AC-2 | module-brief "severity × confidence"; task brief "severity × confidence matrix"; OD-2 |
| BR-083-3 | Phạm vi: chỉ ứng viên thuộc origin của scope `opt_in=1`, khớp include, không khớp exclude; exclude thắng include; ngoài phạm vi ⇒ 0 finding | AC-3 | module-brief "scan scopes include/exclude + opt-in"; F-082 BR-082-4 |
| BR-083-4 | `dedupe_key` tất định trên `rule_id` + `method` + đích chuẩn hoá (query loại/mask); trùng trong một run ⇒ 1 row `security_findings`; chạy lại cho cùng key | AC-4 | module-brief "dedupe"; task brief "dedupe key"; `migrations.py:474-484` |
| BR-083-5 | `budget` (cột `scan_runs.budget INTEGER NOT NULL DEFAULT 0`) giới hạn số ứng viên xử lý; vượt trần ⇒ status `completed_truncated` (tập `status` đóng do module định nghĩa — OD-2); FK CASCADE v7 giữ nguyên | AC-5 | `migrations.py:465-484` (DDL `scan_runs`/`security_findings`, cột `status`/`budget` dòng 470-471); task brief "no new migration allowed" |
| BR-083-6 | Zero-leak: `SecretMasker` che mọi text/URL trước khi lưu/trả; 0 secret thô trong finding, DB row, response, log | AC-6 | AGENTS.md KB-006/ADR-006; task brief "secret never echoed raw" |
| BR-083-7 | Không đổi schema/IPC: không chạm `migrations.py` (`SCHEMA_VERSION = 7`), không đổi `V2_KINDS`, `ipc.schema.json`, không thêm dependency runtime, không copy `knowledges/` (D-10) | AC-1, AC-5 | task brief; kế hoạch P7 §1.3 |

## Testing Strategy

(populated by qa stage)
