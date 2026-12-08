---
id: F-022
name: Evidence Store (screenshot/log/a11y/diff)
slug: evidence-store
module-id: M-006
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:11:12Z
last-updated: 2026-12-07T08:35:22Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/tests/test_evidence_store.py
  - services/agent-orchestrator/tests/test/test_storage.py
---

# Feature: Evidence Store (screenshot/log/a11y/diff)

## Description

Kho lưu bằng chứng cho mỗi lần chạy test hoặc tự phục hồi, định địa chỉ theo `run_id` + `case_id`: `screenshot.png` (ảnh tại thời điểm lỗi/tự sửa), `a11y_snapshot.json` (cây phần tử rút gọn), `runner_log.txt` (log thực thi đã lọc nhiễu và che thông tin nhạy cảm), `patch.diff` (bản vá code nếu có). Layout theo Q-07: `<app_data_dir>/evidence/<project_id>/<run_id>/<case_id>/<file>` + `manifest.json`; root nằm ngoài repo dự án đích để không làm bẩn `git status`, cho phép cấu hình theo project và tự sinh `.gitignore` nếu nằm trong repo đích. Mọi segment path được validate (chặn `../`, tên rỗng, ký tự lạ), mỗi file ghi kèm `sha256` + `size` + `created_at` vào manifest. Đã giao: `app/evidence/store.py` + `tests/test_evidence_store.py`. Còn giao: tích hợp ghi bằng chứng vào luồng chạy/heal (GĐ3).

## Business Intent

QA và người dùng cần xem lại bằng chứng "vì sao case fail/heal" để duyệt diff và chẩn đoán nhanh: mọi quyết định tự phục hồi đều phải có bằng chứng đi kèm (§6.2/§6.3), và kho bằng chứng không được làm bẩn `git status` của dự án đích (Q-07).

## Flow Summary

Main: run test/heal → `EvidenceStore.case_dir(project_id, run_id, case_id)` → tạo thư mục `<root>/<project>/<run>/<case>/` → `record(kind, filename, data)` → ghi file + entry `manifest.json` `{kind, file, path, sha256, size, created_at}` → `list_evidence` đọc lại manifest theo thứ tự ghi. Alternate: manifest chưa tồn tại → trả `[]` (không crash); root cấu hình theo project (`projects.evidence_root_dir`) và nếu nằm trong repo Git đích → tự sinh `.gitignore`. Error: segment không hợp lệ (`../escape`, `a/b`, `""`, `.`, `..`, `with space`) → `EvidenceError`, không có ghi đĩa nào ngoài root.

## Acceptance Criteria

- AC-22 (Must): Given một lần chạy, when ghi bằng chứng, then file nằm tại `<evidence_root>/<project_id>/<run_id>/<case_id>/<file>` kèm `manifest.json` trong cùng thư mục case — đúng layout Q-07. Nguồn: §13 Q-07.
- AC-23 (Must): Given cấu hình mặc định, when khởi tạo store, then root là thư mục evidence của app-data (ngoài repo dự án đích — `git status` không bẩn); khi project cấu hình root khác qua `projects.evidence_root_dir` và root đó nằm trong repo Git đích, then tự sinh `.gitignore`. Nguồn: §13 Q-07.
- AC-24 (Must): Given gọi `record` với data, when ghi file, then entry manifest gồm `kind`, `file`, `path` tương đối (dấu `/`), `sha256` đúng 64 ký tự hex của dữ liệu, `size` bằng số byte và `created_at` ISO-8601 UTC; `list_evidence` trả danh sách theo thứ tự ghi; manifest chưa có → `[]` không crash. Nguồn: §6.3 [derived: định dạng manifest theo mã đã giao].
- AC-25 (Must): Given `project_id`/`run_id`/`case_id`/`filename` chứa segment không an toàn (`../`, `a/b`, `""`, `.`, `..`, khoảng trắng), when gọi, then `EvidenceError` và không tạo/ghi gì ngoài root (đường dẫn resolve phải nằm trong root). Nguồn: §13 Q-07 [derived: guard chống path traversal của mã đã giao].
- AC-26 (Must): Given lần chạy fail hoặc heal, when lưu bằng chứng, then đủ 4 loại §6.3: `screenshot.png`, `a11y_snapshot.json`, `runner_log.txt` (đã lọc nhiễu + `SecretMasker` che thông tin nhạy cảm), `patch.diff` (nếu có bản vá). Nguồn: §6.3, §7.1.
- AC-27 (Must): Given lịch sử chạy, when kết thúc run, then trạng thái + `evidence_dir` của `execution_runs` và bằng chứng của lượt heal được lưu đầy đủ — đúng tiêu chí GĐ3 "Lưu trữ đầy đủ screenshot, log rút gọn và lịch sử chạy vào `execution_runs`". Nguồn: §11 GĐ3.
- AC-28 (Must): Given `services/agent-orchestrator/tests/test_evidence_store.py`, when chạy `python -m pytest services/agent-orchestrator/tests/test_evidence_store.py -q`, then pass toàn bộ (layout Q-07, chặn segment, manifest + sha256, manifest JSON hợp lệ). Nguồn: [derived: oracle thực thi từ mã đã giao].

## In Scope

- Đã giao: `app/evidence/store.py` (`EvidenceStore`, `EvidenceRecord`, `EvidenceError`, `record`/`record_text`/`list_evidence`/`case_dir`) + `tests/test_evidence_store.py`.
- 4 loại bằng chứng §6.3; layout + manifest Q-07; validation segment + `sha256`.
- GAP (wave dev): tích hợp ghi bằng chứng vào luồng RunnerHealerAgent/`qa-runner-mcp` (thời điểm lỗi/tự sửa) và lịch sử `execution_runs`.

## Out of Scope

- Tool `collect_evidence` của `qa-runner-mcp` (M-005 F-017).
- `EvidenceTab` UI hiển thị bằng chứng (M-007 F-023).
- Retention/xoá bằng chứng theo vòng đời (đặc tả không quy định).
- Bản thân `SecretMasker` (M-003) — F-022 chỉ tiêu thụ log đã che.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| RunnerHealerAgent / qa-runner-mcp | writer | Ghi bằng chứng khi fail/heal (§6.2, §6.3) |
| QA / end user | viewer | Đọc bằng chứng qua `EvidenceTab` (M-007) |
| EvidenceStore | storage | Đảm bảo layout, validate segment, duy trì manifest |

## Entities

- `EvidenceRecord {kind, filename, relative_path, sha256, size}`.
- `manifest.json` (danh sách entry + `created_at`).
- `execution_runs.evidence_dir` (§4.1); bốn loại artifact §6.3.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-022-BR-1 | Mọi file bằng chứng nằm trong layout Q-07 và đường dẫn resolve nằm trong root | case_dir / record | §13 Q-07 |
| F-022-BR-2 | Segment path phải khớp `^[A-Za-z0-9][A-Za-z0-9._-]*$`; sai → `EvidenceError` | _segment | [derived: mã đã giao] |
| F-022-BR-3 | Mỗi entry manifest ghi `sha256` của đúng dữ liệu đã ghi | record | §6.3 [derived] |
| F-022-BR-4 | Log lưu trữ phải đã qua `SecretMasker` | runner_log.txt | §6.3, §7.1 |

## Testing Strategy

(populated by qa stage)
