---
id: F-099
name: Agent Output Evaluation Harness
slug: agent-eval-harness
module-id: M-030
status: proposed
classification: local
priority: high
created: 2026-12-19T02:56:37Z
last-updated: "2026-12-21T06:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evaluation/
  - services/agent-orchestrator/app/cli/
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_eval_harness.py
---
# Feature: Agent Output Evaluation Harness

## Description

F-099 dựng eval harness offline cho output của ba agent TestArchitect, BrowserCoder và Analyzer: một fixture suite tất định gồm 10 case (input + expected + metric so khớp) cho phép chấm điểm output agent mà không gọi LLM, không gọi mạng. Mỗi lần chạy tạo một scorecard ghi `suite`, `variant` (`prompt_version`, `model_key`, `policy_version`), `score`, `passed`, `total`, `details_json` vào bảng `eval_scorecards` (schema v8, do M-029/F-096 land), chạy được qua CLI `qa-studio eval run --suite --variant` và API `POST /eval/run` / `GET /eval/scorecards?suite=`. Scorecard so sánh được giữa hai variant và gate theo ngưỡng: case trượt khiến lệnh trả exit 1.

## Business Intent

Chưa có golden set hay pass-rate theo role/prompt/model, nên thay đổi prompt, profile hay reasoning policy không có cách nào đo hồi quy trước khi tới người dùng. F-099 tạo thước đo offline, tất định và tái lập được cho output agent để so sánh variant, bắt hồi quy bằng negative control và chặn thay đổi kém qua exit 1, với 0 lời gọi mạng và không để LLM phán verdict.

## Flow Summary

- **Main:** chọn suite fixture (10 case cho TestArchitect/BrowserCoder/Analyzer) + variant (`prompt_version`, `model`, `policy_version`) → harness nạp case, lấy output agent từ fixture/stub tất định (không gọi LLM thật, không gọi mạng) → chấm từng case bằng metric so khớp tất định với `expected` của case → tính `score = passed/total`, ghi 1 row `eval_scorecards` (`suite`, `variant`, `prompt_version`, `model_key`, `policy_version`, `score`, `passed`, `total`, `details_json`, `created_at`) → trả scorecard và exit 0 khi đạt ngưỡng; `GET /eval/scorecards?suite=` đọc lại lịch sử scorecard của suite.
- **Alternate:** chạy lại cùng suite + cùng fixture → scorecard giống hệt từng byte khi bỏ `created_at` (tái lập); so sánh hai scorecard cùng suite khác variant để thấy chênh lệch `score`/`passed`/`details_json`; suite không có case nào ⇒ lỗi typed, không ghi row; `--json` xuất scorecard ra stdout theo mẫu CLI F-089.
- **Error:** negative control (sửa đúng 1 `expected` trong fixture) → `passed=9/10`, `score=0.9`, lệnh trả exit 1 (threshold gate) dù scorecard vẫn được ghi; fixture hỏng/thiếu file/thiếu trường ⇒ lỗi typed, không crash, không ghi row dở; thiếu/sai token API ⇒ 401 trước khi đọc/ghi; suite/variant không tồn tại ⇒ lỗi typed 4xx.

## Acceptance Criteria

- **AC-1 (Must):** Given bộ fixture suite 10 case phủ ba agent TestArchitect/BrowserCoder/Analyzer và harness offline, when chạy suite trên baseline (không sửa fixture), then score 100% (`passed=10`, `total=10`, `score=1.0`) và exit 0; when chạy negative control (sửa đúng 1 `expected` trong fixture), then `passed=9`, `total=10`, `score=0.9` và lệnh trả exit 1 (threshold gate), scorecard vẫn được ghi. [nguồn: phu-luc-P8 §D F-099(1) "suite fixture 10 case cho 3 agent → score 100% trên baseline; negative control (sửa 1 expected) → 90% và exit 1"]

- **AC-2 (Must):** Given một lần chạy eval, when ghi scorecard vào `eval_scorecards`, then row ghi đủ variant: `suite`, `variant`, `prompt_version`, `model_key`, `policy_version`, `score`, `passed`, `total`, `details_json`, `created_at`; chạy lại cùng suite + cùng fixture (bỏ `created_at`) cho kết quả byte-identical (cùng `score`, `passed`, `total`, `details_json`); so sánh hai scorecard cùng suite khác variant (khác `prompt_version`/`model_key`/`policy_version`) trả delta `score`/`passed`/`total` tất định. [nguồn: phu-luc-P8 §D F-099(2) "scorecard ghi variant (prompt_version, model, policy_version) và tái lập byte-identical trên cùng fixture (bỏ `created_at`)"; §C F-099 "so sánh 2 scorecard"; §E DDL `eval_scorecards`]

- **AC-3 (Must):** Given harness chạy eval suite, when thực thi toàn bộ suite, then 0 request mạng và 0 lời gọi LLM/provider thật (test chặn network qua test double/monkeypatch ở seam adapter; output agent lấy từ fixture/stub tất định); không LLM nào phán verdict hay chấm điểm — mọi quyết định pass/fail là so khớp tất định giữa output và `expected`; cùng input ⇒ cùng kết quả qua nhiều lần chạy. [nguồn: phu-luc-P8 §D F-099(3) "chạy offline: 0 request mạng"; §A.4 "Verdict machine giữ tất định (`app/campaigns/verdict.py`); LLM không phán verdict"; module-brief §Purpose "Không LLM phán verdict, không gọi mạng trong eval"]

- **AC-4 (Must):** Given CLI `qa-studio eval run --suite <suite> --variant <variant>` và API sau token dependency loopback `POST /eval/run` (body có `suite`, `variant`) + `GET /eval/scorecards?suite=`, when gọi qua CLI hay API, then cả hai đi qua cùng một harness và ghi/đọc cùng bảng `eval_scorecards` (bảng v8 của F-096, không tạo bảng/cột mới); `POST /eval/run` trả scorecard + kết quả gate, `GET /eval/scorecards?suite=` trả danh sách scorecard của suite; thiếu/sai token ⇒ 401 trước khi đọc/ghi; `details_json` chỉ chứa số liệu/tên case/metric, không chứa prompt/response/secret. [nguồn: phu-luc-P8 §F "Eval: `POST /eval/run` (suite, variant; CLI cũng gọi `qa-studio eval run`); `GET /eval/scorecards?suite=`"; §C F-099; §E; §A.3 "Không lưu nội dung prompt/response trong ledger hay scorecard — chỉ số liệu"; §A.6] [derived: cấu trúc router `app/api/eval_router.py` + `--json` theo mẫu F-089]

## In Scope

- `app/evaluation/` (mới): fixture suite tất định 10 case cho 3 agent TestArchitect/BrowserCoder/Analyzer (input + expected + metric), harness chấm điểm so khớp tất định, so sánh 2 scorecard, threshold gate exit 1
- Ghi/đọc `eval_scorecards` (bảng v8 do F-096 land; M-030 chỉ consume, không sửa `migrations.py`)
- CLI `qa-studio eval run --suite --variant [--json]` trong `app/cli/` (mẫu F-089)
- API `POST /eval/run`, `GET /eval/scorecards?suite=` trong router mới `app/api/eval_router.py`, đăng ký ở `app/api/server.py`, sau token dependency loopback
- Test `services/agent-orchestrator/tests/test/test_eval_harness.py` (baseline 100%, negative control 90% exit 1, tái lập, offline 0 network, CLI/API)

## Out of Scope

- Không gọi LLM thật, không gọi mạng, không LLM-as-judge; không dùng model provider để chấm output
- Không thêm bảng/cột/index mới (DDL v8 thuộc F-096/M-029); không sửa `migrations.py`
- Không đổi verdict machine `app/campaigns/verdict.py`, scorecard campaign (F-100), reasoning policy (F-101), prompt template registry (F-095), profile registry (F-093)
- Không UI mới; không lưu prompt/response/secret trong `details_json`; không copy mã `knowledges/` (D-10)
- Không sửa `docs/intel/**`, `_gates.json`, module khác (M-028/M-029/M-031), `docs/JOURNAL.md`

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Bearer TM-1) | execute/read | Chạy `POST /eval/run`, đọc `GET /eval/scorecards?suite=`; 401 trước khi đọc/ghi khi thiếu/sai token |
| CLI `qa-studio eval run` | execute | Chạy offline cùng harness; exit 0 khi đạt ngưỡng, exit 1 khi dưới ngưỡng |
| Eval harness (`app/evaluation/`) | score owner | Chấm điểm tất định so khớp expected; không gọi network/LLM; ghi `eval_scorecards` |
| Caller chưa xác thực | none | 401 trước khi đọc/ghi API |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `EvalFixtureSuite` | Tên suite + 10 case cho TestArchitect/BrowserCoder/Analyzer; mỗi case `{case_id, agent, input, expected, metric}`; layout file cụ thể là OD-1 |
| `EvalVariant` | Nhãn `variant` + `prompt_version`, `model_key`, `policy_version` (và suite) |
| `eval_scorecards` (v8, F-096) | `id`, `suite`, `variant`, `prompt_version`, `model_key`, `policy_version`, `score`, `passed`, `total`, `details_json`, `created_at`; 1 row/lần chạy |
| Scorecard comparison | Delta giữa 2 row cùng `suite` khác `variant` (`score`, `passed`, `total`, per-case pass/fail từ `details_json`) |
| Threshold gate result | `passed/total`, `score` so ngưỡng (mặc định 100% — OD-2) ⇒ exit 0/1 |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Eval chạy offline thuần tất định: 0 lời gọi mạng/LLM/provider; output agent lấy từ fixture/stub; pass/fail từng case là so khớp tất định output với `expected`; không LLM phán verdict; cùng fixture ⇒ cùng scorecard (byte-identical khi bỏ `created_at`) | harness | phu-luc-P8 §D F-099(3), §A.4 |
| BR-2 | Scorecard variant & lưu trữ: 1 row `eval_scorecards`/lần chạy ghi `suite`, `variant`, `prompt_version`, `model_key`, `policy_version`, `score`, `passed`, `total`, `details_json`, `created_at`; `score = passed/total`; `details_json` chỉ số liệu/tên case/metric, 0 prompt/response/secret; 0 bảng/cột mới (chỉ consume v8) | harness/API/CLI | phu-luc-P8 §D F-099(2), §E, §A.3 |
| BR-3 | Threshold gate: baseline 10/10 ⇒ exit 0; negative control 9/10 (`score=0.9`) ⇒ exit 1; ngưỡng gate mặc định 100% (cấu hình được — OD-2); fixture hỏng/thiếu ⇒ lỗi typed, không ghi row dở | CLI/API | phu-luc-P8 §D F-099(1), §C F-099 "threshold gate exit 1" |

## Testing Strategy

(populated by qa stage)
