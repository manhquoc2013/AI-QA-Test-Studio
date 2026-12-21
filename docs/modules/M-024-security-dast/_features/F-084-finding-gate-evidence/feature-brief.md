---
id: F-084
name: Finding Gate & Evidence
slug: finding-gate-evidence
module-id: M-024
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:28Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/app/campaigns/verdict.py
  - services/agent-orchestrator/app/campaigns/service.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_finding_gate_evidence.py
  - docs/intel/_gates.json
  - docs/intel/_meta.json
---
# Feature: Finding Gate & Evidence

## Description

F-084 nối kết quả quét thụ động (F-083) với cổng verdict của chiến dịch và bằng chứng kiểm thử: sau mỗi passive scan run hoàn tất, module ghi một `scan_report.json` vào evidence root hiện có qua `EvidenceStore` với kind `scan_report` (manifest ghi `sha256`/`size`; không đổi `V2_KINDS = ("screenshot","trace","video","log")`). Cổng verdict đọc `security.scan.fail_on` (mặc định `off`) kết hợp ma trận `severity × confidence` của F-083: nếu có finding `gate` với severity đủ ngưỡng thì verdict của case/chiến dịch bị ép thành `FAIL` (kể cả khi exit code test bằng 0); nếu cổng đang bật mà thiếu hoặc không xác minh được `scan_report` thì verdict không thể là `PASS` (ghi `UNKNOWN`, theo quy ước evidence-gate hiện có). Khi scan tắt hoặc `fail_on=off`, cổng hoàn toàn trơ và hành vi cũ giữ nguyên từng byte.

## Business Intent

Biến kết quả DAST thụ động thành một cổng chất lượng tất định, đo được: người dùng chủ động chọn ngưỡng `fail_on` thì lỗi bảo mật nghiêm trọng/rõ ràng chặn `PASS` thay vì chỉ nằm trong báo cáo, còn finding độ tin cậy thấp không làm đỏ oan. `scan_report` là bằng chứng tự chứa (JSON, offline, kiểm sha256) để một verdict `PASS` sau này luôn truy xuất được đúng tập finding đã quyết định nó, đồng thời không phá vỡ evidence profile của browser/mobile/process hiện hành.

## Flow Summary

Cuối mỗi passive (hoặc active được phép ở F-085) scan run có `status` hoàn tất, `SecurityScanService` dựng nội dung báo cáo (run id, project id, scope origin, trạng thái, budget, `fail_on`, tập finding đã mask gồm `rule_id`/`severity`/`confidence`/tier/`target_url`/`dedupe_key`, thống kê theo mức) và ghi qua `EvidenceStore.record_masked_text`/`record` với `kind="scan_report"`, file `scan_report.json` dưới evidence root (`<project_id>/<scan_run_id>/scan/scan_report.json` hoặc bundle của case đang chạy — xem OD-2); manifest nhận `sha256`/`size`. Khi `CampaignService.record_case_result` (hoặc `status`) chấm verdict: (1) luồng hiện có tính verdict như trước (`derive_verdict`, `_gate_pass`); (2) nếu `security.scan.enabled=true` và `security.scan.fail_on != off`: đọc các finding của scan run hoàn tất gần nhất thuộc project, kiểm lại `scan_report` bằng `verify_bundle_dir` (re-hash `sha256`/`size`), áp luật: có ít nhất 1 finding có severity ≥ ngưỡng `fail_on` và ô ma trận `(severity, confidence) = gate` ⇒ verdict `FAIL` (đè lên `PASS`); không có finding nào qua cổng nhưng thiếu/không xác minh được `scan_report` hoặc không có scan run hoàn tất ⇒ `UNKNOWN` (không bao giờ `PASS`); ngược lại verdict giữ nguyên. Alternately cổng tắt (`enabled=false` hoặc `fail_on=off`) ⇒ không đọc/không ghi thêm gì, verdict và evidence y hệt trước feature. Error: `scan_report` hỏng/thiếu/bị sửa ⇒ fail-closed (`UNKNOWN`), không phải `PASS`; secret thô không bao giờ vào report/summary.

## Acceptance Criteria

- AC-1 (Must): Given một passive scan run hoàn tất có finding, when service ghi evidence, then `EvidenceStore` ghi entry `kind="scan_report"`, file JSON `scan_report.json` dưới evidence root với manifest chứa `sha256` và `size`; `verify_bundle`/`verify_bundle_dir` đọc lại và xác nhận hash khớp; nội dung JSON gồm tối thiểu `scan_run_id`, `project_id`, `scope_origin`, `status`, `budget`, `fail_on`, `counts` (theo severity/confidence), `findings[]` (`rule_id`, `severity`, `confidence`, `tier`, `target_url` đã mask, `dedupe_key`); `V2_KINDS` vẫn đúng `("screenshot","trace","video","log")` (không thêm `scan_report` vào `V2_KINDS`, `PROCESS_EVIDENCE_KINDS`, `MOBILE_TARGET_KINDS`), nên hoàn tất evidence của case browser/mobile/process không đổi. [nguồn: module-brief "cổng verdict theo fail_on + evidence scan_report"; task brief "fail_on gate + evidence scan_report" và "no V2_KINDS change"; `app/evidence/store.py:123-145,345-401`. Đường dẫn/chỗ ghi report cụ thể là giả định — xem OD-2.]

- AC-2 (Must): Given một `scan_report` đã ghi, when file bị xoá, rỗng, không phải JSON hợp lệ, hoặc bị sửa nội dung làm `size`/`sha256` lệch manifest (hoặc manifest thiếu entry `scan_report`), then bước xác minh trả `incomplete`/không hợp lệ và cổng verdict fail-closed: verdict không thể là `PASS` (ghi `UNKNOWN` kèm lý do khi cổng đang bật), 0 trường hợp chấp nhận `scan_report` chưa xác minh. [nguồn: `app/evidence/store.py:345-401` `verify_bundle_dir` (re-hash sha256/size); `app/campaigns/service.py:345-385` `_gate_pass` (incomplete evidence → UNKNOWN, never PASS); task brief "fail_on gate + evidence scan_report".]

- AC-3 (Must): Given `security.scan.enabled=true`, `security.scan.fail_on` đặt ở ngưỡng `X` (`low|medium|high|critical`) và scan run hoàn tất có `scan_report` xác minh được, when `record_case_result`/`status` chấm verdict cho một case mà luồng test thường cho `PASS` (exit 0, counts pass), then có ít nhất một finding với severity ≥ `X` và ô ma trận `(severity, confidence)=gate` ⇒ verdict thành `FAIL` (đè `PASS`); finding chỉ ở mức `note`/`warn`/`info` (ví dụ `high` + `confidence=low`, hoặc severity dưới `X`) ⇒ verdict giữ nguyên `PASS`; kết quả cổng ghi lại lý do/danh sách `rule_id`/`dedupe_key` đã chặn (không ghi raw secret). [nguồn: module-brief "cổng verdict theo fail_on + evidence scan_report"; `app/campaigns/verdict.py:1-86` (từ vựng đóng PASS/FAIL/BLOCKED/INDETERMINATE/UNKNOWN, thứ tự ưu tiên FAIL > BLOCKED > INDETERMINATE > UNKNOWN > PASS); task brief "fail_on gate + evidence scan_report".]

- AC-4 (Must): Given `security.scan.enabled=false` (mặc định hoặc key vắng) hoặc `security.scan.fail_on=off` (mặc định) hoặc app không khai báo key module, when `CampaignService.record_case_result`/`status` chạy trên cùng fixture như trước P7, then verdict, `check_results_json`, summary và evidence bundle giống hệt hành vi hiện có (delta 0): không đọc bảng scan, không yêu cầu `scan_report`, không ghi thêm entry; toàn bộ test campaign/verdict hiện có vẫn xanh. [nguồn: module-brief "mặc định security.scan.enabled=false, security.scan.active_enabled=false."; kế hoạch P7 §1.3 "opt-in mặc định tắt"; `app/campaigns/service.py:253-385`.]

- AC-5 (Must): Given `security.scan.enabled=true` và `security.scan.fail_on != off`, when chấm verdict `PASS` cho một case/chiến dịch mà project chưa có scan run hoàn tất hoặc `scan_report` không tồn tại/không xác minh được (AC-2), then case đó không được ghi `PASS`: verdict là `UNKNOWN` (theo quy ước evidence-gate hiện có) kèm lý do nêu `scan_report` thiếu/không hợp lệ; case vốn đã `FAIL`/`BLOCKED` giữ nguyên verdict đó (cổng không nâng/hạ ngoài từ vựng đóng). [nguồn: `app/campaigns/service.py:345-385` (PASS yêu cầu evidence bundle hoàn tất; thiếu ⇒ UNKNOWN); task brief "fail_on gate + evidence scan_report"; `app/campaigns/verdict.py:24-86`.]

- AC-6 (Must): Given finding rows trong `security_findings` và `scan_report` đã xác minh, when cổng verdict ra quyết định, then quyết định chỉ dựa trên finding của scan run hoàn tất mới nhất thuộc đúng `project_id` và report đã re-hash khớp manifest; sửa/xoá finding sau khi report được ghi nhưng trước khi chấm mà không khớp report xác minh ⇒ không dùng để kết luận `PASS`; không thêm token verdict mới ngoài `PASS/FAIL/BLOCKED/INDETERMINATE/UNKNOWN`; hàm quyết định thuần, tất định theo đầu vào. [nguồn: `app/campaigns/verdict.py:1-86`; `app/evidence/store.py:345-401`; module-brief "cổng verdict theo fail_on + evidence scan_report".]

- AC-7 (Must): Given finding/scan_report chứa hoặc sinh từ secret thô (API key/JWT/password/connection string/private key trong URL/header/mô tả), when ghi `scan_report.json`, manifest evidence, trả API và ghi lý do verdict, then mọi text đi qua `SecretMasker` (placeholder `[REDACTED_*]`), boundary `EvidenceStore` (`assert_clean_text`) không raise vì secret, leak-scan trên report/manifest/API response/summary cho 0 secret thô; report không nhúng URL ngoài/script (chỉ JSON offline). [nguồn: AGENTS.md "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)."; `app/evidence/store.py:194-205` (assert_clean_text trước khi ghi); task brief "secret never echoed raw"; `app/evidence/report.py:1-18` (offline, không remote/script).]

## In Scope

- Ghi evidence `scan_report` qua `EvidenceStore` (`app/evidence/store.py`) với kind `scan_report`, manifest sha256/size được `verify_bundle`/`verify_bundle_dir` xác minh; không đổi `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS`.
- Cổng finding thuần (pure) áp `security.scan.fail_on` × ma trận `severity × confidence` (F-083) lên finding của scan run hoàn tất mới nhất của project; trả `FAIL` khi có finding `gate` đủ ngưỡng, `UNKNOWN` khi cổng bật nhưng thiếu/không xác minh được `scan_report`, trơ (`delta 0`) khi cổng tắt.
- Tích hợp điểm chấm verdict hiện có: `CampaignService.record_case_result`/`_gate_pass`/`status` (`app/campaigns/service.py`) — thay đổi additive, giữ nguyên từ vựng đóng và thứ tự ưu tiên của `app/campaigns/verdict.py`.
- Mask mọi text finding/report/summary qua `SecretMasker`; report JSON offline, không script/URL ngoài.
- Test bắt buộc (đề xuất tên, QA wave 1 chốt): `services/agent-orchestrator/tests/test/test_finding_gate_evidence.py`.
- Seam đọc (read-only): `app/evidence/store.py`, `app/campaigns/verdict.py`, `app/campaigns/service.py`, `app/evidence/report.py`, `app/storage/migrations.py` (v7), `app/security/secret_masker.py`.

## Out of Scope

- Sinh finding/rule/dedupe (F-083); scope/settings/API quản lý scope (F-082); adapter active (F-085).
- Đổi `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS` hoặc thêm kind bắt buộc mới vào evidence profile của case browser/mobile/process; thêm template HTML/diagram mới vào `app/evidence/report.py` hay `app/evidence/campaign_report.py` (thuộc M-027).
- Thêm token verdict mới hoặc đổi thứ tự ưu tiên `PASS/FAIL/BLOCKED/INDETERMINATE/UNKNOWN`; đổi hành vi `resume`/`status` khi cổng tắt.
- Migration/schema mới (`SCHEMA_VERSION` giữ 7); đổi `ipc.schema.json`/Rust IPC; thêm dependency runtime; copy mã `knowledges/` (D-10); sửa `_state.md`, `docs/intel/**`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `SecurityScanService` (nội bộ) | write evidence | Ghi `scan_report.json` qua `EvidenceStore` sau scan run hoàn tất; nội dung đã mask |
| `CampaignService` (nội bộ) | read + gate | Đọc finding/report của project khi chấm verdict; áp cổng `fail_on`; không ghi đè verdict ngoài từ vựng đóng |
| Operator (HTTP loopback + Bearer TM-1) | write (cao nhất) | Đặt `security.scan.enabled`/`fail_on` qua `/settings/*` M-015 (audit/CAS); đọc report/finding |
| Người dùng cục bộ (Q-04) | read | Xem verdict/report/finding của project mình; không RBAC nhiều người |
| Anonymous network caller | none | Route sau `_require_settings_token`: 401 trước khi đọc body |

## Entities

- `security_findings` (v7, không đổi): `id`, `scan_run_id` FK CASCADE, `project_id` FK CASCADE, `rule_id`, `title`, `severity`, `confidence`, `target_url`, `dedupe_key`, `created_at` — nguồn dữ liệu cho cổng.
- `scan_runs` (v7, không đổi): `id`, `project_id`, `scope_id`, `mode` (`passive|active`), `status`, `budget`, `created_at`, `finished_at` — xác định scan run hoàn tất mới nhất thuộc project.
- Evidence entry `scan_report` (trong `manifest.json` của evidence bundle — không phải bảng mới): `kind="scan_report"`, `file="scan_report.json"`, `path`, `sha256`, `size`, `created_at`; file JSON chứa `scan_run_id`, `project_id`, `scope_origin`, `status`, `budget`, `fail_on`, `counts`, `findings[]`.
- `FindingGateDecision` (in-memory, thuần): `verdict_override` (`None`/`FAIL`/`UNKNOWN`), `reason`, `blocking_rule_ids`/`blocking_dedupe_keys` (đã mask).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-084-1 | `scan_report` là evidence kind mới (`kind="scan_report"`, file JSON) ghi qua `EvidenceStore`; `V2_KINDS`, `PROCESS_EVIDENCE_KINDS`, `MOBILE_TARGET_KINDS` không đổi; verify bằng re-hash `sha256`/`size` | AC-1, AC-2 | module-brief "evidence scan_report"; task brief "no V2_KINDS change"; `app/evidence/store.py` |
| BR-084-2 | Cổng `fail_on` × ma trận severity×confidence: finding có severity ≥ `fail_on` VÀ ô ma trận = `gate` ⇒ verdict `FAIL` (đè `PASS`); finding `info/note/warn` hoặc dưới ngưỡng ⇒ không đổi verdict | AC-3 | module-brief "cổng verdict theo fail_on"; F-083 ma trận; task brief "fail_on gate + evidence scan_report" |
| BR-084-3 | Fail-closed evidence: cổng bật mà thiếu/không xác minh được `scan_report` hoặc không có scan run hoàn tất ⇒ không bao giờ `PASS` (ghi `UNKNOWN` kèm lý do); `FAIL`/`BLOCKED` hiện có giữ nguyên | AC-2, AC-5 | `app/campaigns/service.py:345-385`; `app/campaigns/verdict.py` |
| BR-084-4 | Cổng tắt (`security.scan.enabled=false` hoặc `fail_on=off`/key vắng) ⇒ trơ hoàn toàn, delta 0 trên verdict/evidence hành vi cũ | AC-4 | module-brief "mặc định ... false"; kế hoạch P7 §1.3 |
| BR-084-5 | Chỉ dùng finding + report đã xác minh của scan run hoàn tất mới nhất đúng `project_id`; từ vựng verdict đóng giữ nguyên, quyết định thuần và tất định | AC-6 | `app/campaigns/verdict.py:1-86`; `app/evidence/store.py:345-401` |
| BR-084-6 | Zero-leak: `SecretMasker` + `assert_clean_text` trước khi ghi/trả; report JSON offline không script/URL ngoài; 0 secret thô trong report/manifest/API/summary | AC-7 | AGENTS.md KB-006/ADR-006; `app/evidence/store.py:194-205`; task brief "secret never echoed raw" |
| BR-084-7 | Không đổi schema/IPC: không chạm `migrations.py` (`SCHEMA_VERSION = 7`), không đổi `V2_KINDS`, `ipc.schema.json`, không thêm dependency runtime, không copy `knowledges/` (D-10) | AC-1, AC-4 | task brief; kế hoạch P7 §1.3 |

## Testing Strategy

(populated by qa stage)
