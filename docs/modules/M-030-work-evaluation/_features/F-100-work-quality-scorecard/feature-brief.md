---
id: F-100
name: "Work Quality Scorecard"
slug: work-quality-scorecard
module-id: M-030
status: proposed
classification: local
priority: medium
created: "2026-12-19T02:56:41Z"
last-updated: "2026-12-21T06:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/campaigns/scorecard.py
  - services/agent-orchestrator/app/campaigns/service.py
  - services/agent-orchestrator/app/evidence/campaign_report.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_work_scorecard.py
---

# Feature: Work Quality Scorecard

## Description

F-100 tạo scorecard chất lượng campaign hoàn toàn tất định, tính từ dữ liệu đã có trong DB (`campaigns`, `campaign_cases`, `execution_runs`, `healing_patches`, `test_cases`, và `llm_usage` của F-096/M-029): verdict counts (pass/fail/blocked/indeterminate/unknown/missing), `pass_rate`, tỷ lệ unknown/skip, heal success cùng phân bố confidence band, đếm retry/escalation, tokens/cost/latency, và độ đầy đủ evidence. Kết quả là một JSON chuẩn hoá lưu vào bảng `campaign_scorecards` (`campaign_id`, `summary_json`, `computed_at`), phục vụ qua `GET /campaigns/{id}/scorecard` và gắn vào báo cáo campaign, không gọi LLM và không gọi mạng.

## Business Intent

Verdict campaign chỉ cho biết pass/fail tổng, không cho biết chất lượng công việc thật sự: bao nhiêu case unknown/bị bỏ, self-heal tốn bao nhiêu lần và tin cậy ra sao, retry/escalation, chi phí token, độ đầy đủ evidence. F-100 cung cấp một scorecard tất định, so sánh được giữa các campaign và tái lập byte-identical, để operator quyết định dựa trên số liệu thay vì cảm giác, không cần thêm LLM hay mạng.

## Flow Summary

- **Main:** operator/CLI/API yêu cầu scorecard cho campaign `id` → `app/campaigns/scorecard.py` đọc campaign + case set + latest run/case (verdict) từ `CampaignService` (verdict machine F-053 giữ nguyên) → đếm verdict counts và `pass_rate = pass/total` → đọc `healing_patches`/`test_cases.heal_confidence` (heal success, confidence bands), retry/escalation, `llm_usage` (tokens/cost/latency của các run thuộc campaign; cost theo catalog F-097), evidence completeness (mỗi run có `evidence_dir`/evidence bundle) → dựng `summary_json` tất định → upsert `campaign_scorecards` + `computed_at` → trả JSON qua `GET /campaigns/{id}/scorecard` và chèn vào báo cáo campaign.
- **Alternate:** campaign không có row `llm_usage` ⇒ tokens/cost/latency `null`, không lỗi; campaign không có healing patch ⇒ heal success 0/không có dữ liệu (không chia 0); hai lần gọi cùng DB ⇒ cùng JSON (không tính `computed_at`); gọi lại cập nhật row theo `campaign_id` (PK).
- **Error:** campaign id không tồn tại ⇒ 404 typed; thiếu/sai token ⇒ 401 trước khi đọc; campaign chưa có run nào ⇒ counts toàn 0, `pass_rate=null`, không crash; lỗi ghi `campaign_scorecards` không làm hỏng campaign/report (log + trả lỗi typed theo OD-3).

## Acceptance Criteria

- **AC-5 (Must):** Given campaign fixture 20 case (10 PASS, 5 FAIL, 3 UNKNOWN, 2 BLOCKED) với verdict aggregate từ `CampaignService`, when tính scorecard, then các số đếm verdict khớp `pass=10`, `fail=5`, `unknown=3`, `blocked=2`, `indeterminate=0`, `missing=0` (tổng `total=20`), `pass_rate=0.5` (= 10/20), unknown/skip được báo riêng (`unknown=3`, skip/missing=0), và verdict aggregate hiển thị khớp `aggregate_verdict` hiện có. [nguồn: phu-luc-P8 §D F-100(1) "campaign fixture 20 case (10 PASS, 5 FAIL, 3 UNKNOWN, 2 BLOCKED) → scorecard khớp số, `pass_rate=0.5`"; §C F-100 "verdict counts, pass_rate, unknown/skip"]

- **AC-6 (Must):** Given campaign không có row `llm_usage` nào, when tính scorecard, then `tokens`/`cost`/`latency` trả `null` (không lỗi, không chia 0, không tự đoán giá); when campaign có row `llm_usage` của các run thuộc campaign, then `tokens_in`/`tokens_out`/`calls`/latency p50/p95/cost (theo catalog F-097, null nếu thiếu giá) khớp SUM/COUNT từ ledger; heal success/confidence bands, retry/escalation và evidence completeness cũng khớp dữ liệu DB. [nguồn: phu-luc-P8 §D F-100(2) "campaign không có usage rows → tokens/cost null, không lỗi"; §C F-100 "heal success/confidence bands, retry/escalation, tokens/cost (F-096), latency, evidence completeness"; §2.2; §E `llm_usage`]

- **AC-7 (Must):** Given cùng một DB và cùng campaign, when gọi scorecard hai lần, then JSON trả về giống hệt nhau từng byte khi bỏ `computed_at` (kể cả thứ tự key/mảng; heal success/confidence bands, retry/escalation, evidence completeness tất định); không gọi LLM, không gọi mạng; `campaign_scorecards` có đúng 1 row/campaign (`campaign_id` PK) với `summary_json` + `computed_at`. [nguồn: phu-luc-P8 §D F-100(3) "hai lần gọi cùng DB → cùng JSON (không tính `computed_at`)"; §C F-100 "thuần tất định"; §E DDL `campaign_scorecards`; §A.4]

- **AC-8 (Must):** Given API `GET /campaigns/{id}/scorecard` (sau token dependency loopback) và tích hợp báo cáo campaign, when gọi API, then 200 với scorecard JSON (`summary_json` tính lại/đọc từ `campaign_scorecards` theo OD-3), `id` không tồn tại ⇒ 404 typed, thiếu/sai token ⇒ 401 trước khi đọc; báo cáo campaign (`app/evidence/campaign_report.py`) hiển thị các chỉ số scorecard (verdict counts, pass_rate, heal, retry, tokens/cost, evidence completeness) mà không đổi các field `campaign-summary.json` hiện có (chỉ bổ sung khối scorecard — OD-3); không sửa verdict machine. [nguồn: phu-luc-P8 §F "Scorecard: `GET /campaigns/{id}/scorecard`"; §C F-100 "API + báo cáo"; §2.3; campaign_report.py] [derived: 404 typed, giữ nguyên field campaign-summary.json hiện có]

## In Scope

- `app/campaigns/scorecard.py` (mới): tính deterministic scorecard từ DB (verdict counts từ latest run/case, `pass_rate`, unknown/skip, heal success + confidence bands, retry/escalation, tokens/cost/latency từ `llm_usage`, evidence completeness)
- Lưu `campaign_scorecards` (`campaign_id` PK, `summary_json`, `computed_at`) — bảng v8 do F-096 land; chỉ consume
- API `GET /campaigns/{id}/scorecard` + đăng ký router ở `app/api/server.py`, sau token dependency loopback
- Tích hợp vào báo cáo campaign (`app/evidence/campaign_report.py`)
- Test `services/agent-orchestrator/tests/test/test_work_scorecard.py` (fixture 20 case, null usage, determinism)

## Out of Scope

- Không LLM phán verdict/chất lượng; không gọi mạng; không đổi verdict machine `app/campaigns/verdict.py`
- Không thêm bảng/cột/index mới; không sửa `migrations.py` (v8 thuộc F-096); không sửa ledger/usage API (M-029) hay eval harness (F-099) / reasoning (F-101)
- Không retention/prune (M-031); không UI mới; không lưu prompt/response/secret trong `summary_json`; không copy mã `knowledges/` (D-10)
- Không sửa `docs/intel/**`, `_gates.json`, module khác (M-028/M-029/M-031), `docs/JOURNAL.md`

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Bearer TM-1) | read | Gọi `GET /campaigns/{id}/scorecard`; 401 trước khi đọc khi thiếu/sai token |
| Scorecard engine (`app/campaigns/scorecard.py`) | compute/store | Tính deterministic từ DB, upsert `campaign_scorecards` theo `campaign_id` |
| CampaignService / verdict machine | source of truth | Cung cấp counts/verdict hiện có; không bị sửa |
| Campaign report (`campaign_report.py`) | consumer | Nhận khối scorecard để hiển thị |
| Caller chưa xác thực | none | 401 trước khi đọc |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `CampaignScorecard` (`summary_json`) | JSON tất định: `verdict` + `counts` (`pass`/`fail`/`blocked`/`indeterminate`/`unknown`/`missing`), `total`, `pass_rate`, unknown/skip, `heal` (success, confidence bands), `retry_escalation`, `tokens`/`cost_usd`/`latency_ms` (null khi không có usage), `evidence_completeness`; shape chi tiết là OD-3 |
| `campaign_scorecards` (v8, F-096) | `campaign_id` PK FK `campaigns(id) ON DELETE CASCADE`, `summary_json` NOT NULL, `computed_at` NOT NULL |
| `llm_usage` (v8, F-096) | Nguồn tokens/cost/latency theo `run_id` các run thuộc campaign; cost tính qua catalog F-097 (OD-2 của M-029) |
| `healing_patches` / `test_cases.heal_confidence` | Nguồn heal success + confidence band (`confidence` REAL, `loop_tier`) |
| Evidence bundle | `execution_runs.evidence_dir` + campaign evidence dir để tính evidence completeness |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-4 | Scorecard campaign thuần tất định, không LLM/mạng: verdict counts + verdict lấy từ `CampaignService.status` (latest run per case, không sửa verdict machine); `pass_rate = pass/total` (total = số case trong campaign); `unknown` = verdict UNKNOWN, `missing` = case chưa có verdict (skip); heal success + confidence bands từ `healing_patches`/`heal_confidence`; retry/escalation; tokens/cost/latency từ `llm_usage` (null nếu 0 row/thiếu giá); evidence completeness; upsert 1 row `campaign_scorecards`/campaign; cùng DB ⇒ cùng JSON (không tính `computed_at`) | scorecard | phu-luc-P8 §D F-100(1)(2)(3), §C F-100, §E |
| BR-5 | Scorecard phục vụ qua `GET /campaigns/{id}/scorecard` sau token gate (401 trước khi đọc; 404 khi campaign không tồn tại) và hiển thị trong báo cáo campaign; không đổi field `campaign-summary.json` hiện có (chỉ bổ sung khối scorecard); không bảng/cột/dependency mới | API/report | phu-luc-P8 §F, §C F-100, §A.6 |

## Testing Strategy

(populated by qa stage)
