---
id: F-089
name: Headless Campaign CLI
slug: headless-campaign-cli
module-id: M-026
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:49Z
last-updated: 2026-12-19T03:44:00Z
locked-fields: []
version: 3
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/cli/__init__.py
  - services/agent-orchestrator/app/cli/__main__.py
  - services/agent-orchestrator/app/cli/campaign_run.py
  - services/agent-orchestrator/pyproject.toml
  - services/agent-orchestrator/tests/test/test_headless_cli.py
---
# Feature: Headless Campaign CLI

## Description

CLI `qa-studio campaign run --project <project_id> --campaign <campaign_id> --max-parallel <n> --json` chạy một campaign đã được thiết kế (design) hoàn toàn offline, không cần desktop shell hay HTTP server. Lệnh gọi `RunnerHealer.run_campaign(campaign_id, max_parallel=N)` để thực thi thật các case qua `qa-runner-mcp`, ghi kết quả qua verdict machine hiện có, rồi in đúng một đối tượng JSON `{counts, verdict, evidence}` ra stdout với exit code `0` (PASS), `1` (không PASS) hoặc `2` (lỗi cấu hình/cách dùng). Hai file báo cáo `campaign-report.html` và `campaign-summary.json` được sinh atomic qua `campaign_report.write`; mọi byte in ra stdout/stderr đều đã đi qua `SecretMasker` trước khi ghi.

## Business Intent

Cho phép CI/CD chạy bộ test đã thiết kế mà không cần mở ứng dụng desktop, biến kết quả campaign thành cổng chặn build bằng exit code và JSON ổn định cho máy đọc (`{counts, verdict, evidence}`), đồng thời giữ nguyên mọi bảo đảm hiện có của M-013: gate PASS-cần-evidence không thể bị vượt qua và không lộ bí mật ra log CI.

## Flow Summary

Người dùng CI gọi `qa-studio campaign run ...`. CLI đọc cấu hình từ môi trường (`QA_DB_PATH`, `QA_RUNNER_MCP_BIN`, evidence root qua `AI_QA_EVIDENCE_ROOT`/`QA_EVIDENCE_ROOT` hoặc `~/.ai-qa-test-studio/evidence`), kiểm tra project/campaign tồn tại và `--max-parallel` hợp lệ, rồi dựng `RunnerHealer` với repository, evidence store và `runner_binary`. CLI gọi `run_campaign(campaign_id, max_parallel=N)`: từng case chạy qua `qa-runner-mcp`, evidence được ghi dưới evidence root, verdict từng case đi qua gate của `CampaignService.record_case_result` (PASS thiếu bundle đầy đủ bị hạ UNKNOWN), cuối cùng `campaign_report.write` ghi `campaign-report.html` + `campaign-summary.json` atomic. CLI đọc `CampaignService.status(campaign_id)` để lấy `counts` và `verdict`, mask toàn bộ văn bản trước khi in, in đúng một JSON ra stdout, rồi thoát với 0/1/2. Khi tham số hoặc cấu hình sai, CLI dừng trước khi chạy case nào và thoát 2 kèm JSON lỗi đã mask.

## Acceptance Criteria

- AC-1 (Must): Given một project và campaign đã design nằm trong DB (không cần desktop shell, không cần HTTP server), when chạy `qa-studio campaign run --project <project_id> --campaign <campaign_id> --max-parallel <n> --json` (console script đăng ký ở `[project.scripts]` trong `pyproject.toml`, cũng gọi được bằng `python -m app.cli`), then CLI gọi `RunnerHealer.run_campaign(campaign_id, max_parallel=N)` đúng một lần với `N` đã clamp trong `1..16` (mặc định `4` khi bỏ trống `--max-parallel`), và stdout là đúng một JSON object có ba khoá `counts`, `verdict`, `evidence`. [nguồn: module-brief.md §Purpose "Chạy campaign headless cho CI bằng CLI `qa-studio campaign run --project --campaign --max-parallel --json`" và "gọi RunnerHealer.run_campaign + campaign_report.write"; giới hạn 1..16/mặc định 4 ở services/agent-orchestrator/app/agents/runner_healer.py:148]
- AC-2 (Must): Given campaign đã chạy xong, when đọc stdout, then `verdict` là phần tử của tập đóng `PASS|FAIL|BLOCKED|INDETERMINATE|UNKNOWN` lấy từ `CampaignService.status(campaign_id)` và `counts` khớp cùng nguồn đó; exit code là `0` khi `verdict == PASS`, `1` khi `verdict` khác `PASS`, `2` khi lỗi cấu hình/cách dùng — không có exit code nào khác. [nguồn: module-brief.md §Purpose "(exit 0/1/2, stdout mask secret, gọi RunnerHealer.run_campaign + campaign_report.write)"; [derived: seed chỉ nêu 0 PASS / 1 FAIL / 2 lỗi cấu hình; các verdict không-PASS khác được quy về 1 theo nguyên tắc fail-closed, xem OD-6]]
- AC-3 (Must): Given tham số hoặc cấu hình sai (thiếu `--project`/`--campaign`, project/campaign không tồn tại, `--max-parallel` không phải số nguyên trong `1..16`, thiếu `QA_RUNNER_MCP_BIN` hoặc binary không tồn tại), when chạy lệnh, then CLI in một JSON lỗi có `code`/`message` đã mask và thoát với exit `2`; không case nào được chạy, không verdict/status campaign nào bị đổi, không file báo cáo nào được ghi. [nguồn: module-brief.md §Purpose "(exit 0/1/2, ...)"; [derived: fail-fast tránh nửa campaign là cách đọc an toàn của "2 lỗi cấu hình"]]
- AC-4 (Must): Given campaign chạy xong, when kiểm tra đĩa và JSON, then `<evidence_root>/<project_id>/<campaign_id>/campaign-report.html` và `campaign-summary.json` tồn tại, summary khớp `counts`/`verdict` của stdout, cả hai được ghi atomic qua `campaign_report.write` (không còn file tạm `.tmp-*`/`.part` sót lại); trường `evidence` của JSON chứa ít nhất đường dẫn `report_html` và `report_summary`; nếu ghi báo cáo lỗi, `report_error` xuất hiện trong `evidence` và không làm đổi `verdict` hay exit code. [nguồn: module-brief.md §Purpose "gọi RunnerHealer.run_campaign + campaign_report.write"; services/agent-orchestrator/app/evidence/campaign_report.py:230,266-270; services/agent-orchestrator/app/agents/runner_healer.py:260]
- AC-5 (Must): Given một case có evidence bundle thiếu hoặc không xác minh được theo evidence profile, when campaign chạy qua CLI, then gate hiện có của `CampaignService.record_case_result` hạ verdict case đó xuống `UNKNOWN` (không có PASS), stdout phản ánh `counts.unknown >= 1` và `verdict` không phải `PASS`, CLI thoát exit `1`; CLI không thêm đường nào ghi PASS bỏ qua gate. [nguồn: module-brief.md §Purpose "gọi RunnerHealer.run_campaign"; [derived: giữ nguyên gate PASS-cần-evidence của M-013/F-053 ở campaigns/service.py:289-299]]
- AC-6 (Must): Given một case hoặc thông báo lỗi chứa secret (JWT, `password=...`, API key, connection string, private key), when CLI in stdout, stderr và JSON, then không byte nào của secret thô xuất hiện (0 lần) — chúng được thay bằng placeholder chuẩn `[REDACTED_*]` qua `app.security.secret_masker` (`mask`/`mask_value`) — và stdout vẫn parse được thành đúng một JSON object, mọi log chẩn đoán chỉ đi stderr và cũng đã mask. [nguồn: module-brief.md §Purpose "stdout mask secret"; AGENTS.md KB-006/ADR-006]

## In Scope

- Package CLI mới `services/agent-orchestrator/app/cli/` (entry `qa-studio`, gọi được cả `python -m app.cli`)
- `[project.scripts]` trong `services/agent-orchestrator/pyproject.toml` (`qa-studio = "app.cli..."`)
- Lệnh `qa-studio campaign run` với `--project`, `--campaign`, `--max-parallel`, `--json`
- Gọi lại nguyên vẹn `RunnerHealer.run_campaign`, `campaign_report.write`, `CampaignService.status`
- Mask stdout/stderr trước khi in; JSON `{counts, verdict, evidence}`; exit code 0/1/2
- Đọc cấu hình qua `QA_DB_PATH`, `QA_RUNNER_MCP_BIN`, evidence root (`AI_QA_EVIDENCE_ROOT`/`QA_EVIDENCE_ROOT`/mặc định `~/.ai-qa-test-studio/evidence`)
- Seam đọc (read-only): `app/agents/runner_healer.py:153,260`, `app/evidence/campaign_report.py:230`, `app/security/secret_masker.py`

## Out of Scope

- Không scheduler L3, daemon, cron hay cơ chế xếp lịch chạy nền
- Không thêm HTTP route, không sửa desktop shell/Tauri
- Không sửa `app/agents/runner_healer.py`, `app/evidence/campaign_report.py`, `app/evidence/report.py`, `app/campaigns/**`, `app/security/secret_masker.py`
- Không thêm dependency runtime mới (chỉ stdlib Python)
- Không thay đổi verdict machine hay evidence gate; không chạy lại bước `design`
- Không mã hoá DB, không lưu hay in log chưa mask

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| CI operator / pipeline runner | execute | Gọi CLI local; cần quyền đọc/ghi DB cục bộ và evidence root; không cần UI |
| Local user | execute | Chạy trên máy cá nhân, cùng quyền như CI operator |
| Anonymous network caller | none | CLI không mở cổng/mở mạng; không có bề mặt từ xa |

## Entities

- Kế thừa, không thêm entity mới: `projects`, `campaigns`, kết quả case/run (M-013/M-002); evidence bundle (F-047) và hai artifact `campaign-report.html`, `campaign-summary.json` (F-048).
- Dữ liệu ra stdout: một JSON object `{counts, verdict, evidence}` (hợp đồng cho CI, không lưu DB).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Exit code: `0` = PASS, `1` = mọi verdict khác PASS, `2` = lỗi cấu hình/cách dùng; không mã nào khác | AC-1..AC-3 | module-brief §Purpose "(exit 0/1/2)" |
| BR-2 | Mọi byte stdout/stderr/JSON đi qua `SecretMasker` trước khi ghi | AC-6 | module-brief "stdout mask secret"; ADR-006 |
| BR-3 | Stdout khi thành công chỉ chứa đúng một JSON object | AC-1, AC-6 | [derived: hợp đồng máy đọc cho CI] |
| BR-4 | PASS chỉ được ghi khi evidence bundle đầy đủ (giữ gate M-013) | AC-5 | services/agent-orchestrator/app/campaigns/service.py:289-299 |
| BR-5 | `--max-parallel` clamp `1..16`, mặc định `4` khi bỏ trống | AC-1, AC-3 | services/agent-orchestrator/app/agents/runner_healer.py:148 |
| BR-6 | Lỗi cấu hình không để lại side effect (không chạy case, không ghi báo cáo) | AC-3 | [derived] |

## Testing Strategy

Kế hoạch (QA wave 1 xác nhận/điền): `services/agent-orchestrator/tests/test/test_headless_cli.py`, chạy `python -m pytest services/agent-orchestrator/tests/test/test_headless_cli.py -q`; gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Fixture: SQLite tạm + project/campaign đã design; runner binary thật hoặc stub thực thi lệnh cho nhánh PASS/FAIL; phủ exit 0/1/2, JSON contract, report atomic, evidence thiếu → UNKNOWN, lỗi report, secret trong output. Không gọi mạng.
