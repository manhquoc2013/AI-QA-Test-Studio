---
id: F-063
name: Enforcement & Explainability
slug: reasoning-enforcement
module-id: M-017
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:55Z
last-updated: 2026-12-11T03:25:41Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/llm/adapter.py
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/app/api/reasoning_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_reasoning_runtime.py
---
# Feature: Enforcement & Explainability

## Description

Cưỡng chế và giải thích quyết định của F-061/F-062 ở hai đầu: **payload** gửi provider và **bản ghi theo step**. Payload chỉ mang trường `reasoning_effort` khi client khai báo hỗ trợ (`supports_reasoning_effort`) và giá trị gửi phải nằm trong tập provider khai báo; khi không khai báo, chỉ trần `max_tokens` được điều chỉnh. Mỗi attempt ghi một bản ghi giải thích (level, score, reason thuộc **tập đóng** sáu giá trị, effort gửi/không gửi, trần token hiệu lực, `policy_version`, scope override), và `POST /reasoning/preview` trả cùng quyết định đó cho một prompt mà không gọi model, không ghi row nào. Kill switch `QA_REASONING_DISABLED` tắt phần gửi effort nhưng vẫn cho hiển thị mức.

## Business Intent

Một quyết định tự động chỉ dùng được nếu nó (a) không phá provider không hỗ trợ effort — nền tảng phải chạy được với mọi provider trong catalog ADR-017, và (b) giải thích được theo từng step, vì người dùng không tự chọn mức nên lý do là cách duy nhất để tin hệ thống (ADR-016 §4). Đồng thời chi phí phải có trần: trần token theo level và charge tính trên trần hiệu lực, để "tự chọn mức" không biến thành tăng chi phí không kiểm soát.

## Flow Summary

`AgentRuntime.run_step` (mỗi attempt) → F-061 score + F-062 resolve (override, escalation) → `ReasoningDecision` cuối → dựng payload: nếu `getattr(llm, "supports_reasoning_effort", False)` thì thêm `reasoning_effort = effort` (effort đã remap vào tập provider khai báo), nếu không thì bỏ hẳn key; trần token hiệu lực = base × hệ số level (BR-063-3); gate budget so charge với budget còn lại **trước** lời gọi; gọi provider; ghi một record giải thích vào trail của runtime, giữ `step_key` ở index 0. Ngoài luồng step, `POST /reasoning/preview` chạy đúng chuỗi quyết định đó cho `{text, task_type}` và trả JSON, không side effect. `QA_REASONING_DISABLED=1` chặn bước "thêm `reasoning_effort`" và đặt `reason = kill_switch`.

## Acceptance Criteria

- F-063-AC-1 (Must): Given client không khai báo hỗ trợ (`supports_reasoning_effort` false/không có), when runtime gọi, then payload **không có** key `reasoning_effort` (đúng `{system, user, model, max_tokens}`); given client khai báo hỗ trợ, then payload mang `reasoning_effort` = effort đã quyết. [nguồn: "payload chỉ chứa trường effort khi provider khai hỗ trợ" — seed §D F-063]
- F-063-AC-2 (Must): Given provider khai báo tập hỗ trợ `{low, medium}` và quyết định ra `high`, when gửi, then effort gửi là `medium` (mức hỗ trợ cao nhất ≤ level, không có thì mức hỗ trợ thấp nhất) chứ không phải `high`; given provider không khai báo hỗ trợ, then không gửi effort nhưng trần token theo level vẫn áp (BR-063-3). [nguồn: "provider không hỗ trợ `reasoning_effort` → chỉ điều chỉnh `max_tokens`" — seed §D F-062; ADR-016 §2]
- F-063-AC-3 (Must): Given một step, when dựng payload, then trần token hiệu lực = base × `MAX_TOKENS_MULTIPLIER[level]` (1.0/1.25/1.5/2.0, làm tròn xuống), base = `max_tokens` tường minh của caller **giữ nguyên** khi có (oracle `test_test_architect.py:577` "forwarded unchanged"), ngược lại = `max_tokens` của binding M-016, và không bao giờ vượt 2.0×; charge = `estimate_tokens(system, user) + trần hiệu lực`; step có charge > budget còn lại bị từ chối **trước** lời gọi provider (0 provider call). [nguồn: "không vượt trần chi phí" — seed §D F-062; M-016 OD-4 "binding là nguồn; M-017 chỉ nhân hệ số, không ghi đè binding"]
- F-063-AC-4 (Must): Given một step chạy 3 attempt, when kết thúc, then trail có đúng 3 record, mỗi record giữ `step_key` ở index 0 và `level` ở 1, `score` ở 2 (oracle `test_reasoning_complexity.py:90` vẫn xanh) và thêm `attempt`, `reason`, `effort`, `effort_sent`, `token_ceiling`, `policy_version`, `override_scope`; một step bị replay (cùng `step_key`) không thêm record mới. [nguồn: "quyết định hiển thị theo từng step" — seed §D F-063; ADR-016 §4 "ghi vào `AgentRuntime.reasoning_decisions` để giải thích"]
- F-063-AC-5 (Must): Given `POST /reasoning/preview {"text": "...", "task_type": "analysis"}`, when gọi, then 200 với `{level, score, reason, effort, effort_sent, max_tokens_multiplier, factors[], policy_version}` trùng quyết định runtime sẽ ra cho cùng text, 0 lời gọi model, 0 row run/step/audit, body không chứa secret, và câu trả lời giữ nguyên khi store không có row settings nào. [nguồn: "`POST /reasoning/preview {text, task_type} → {level, factors[], policy_version}`" — seed §F]
- F-063-AC-6 (Must): Given một quyết định có `reason` ngoài tập đóng `{auto_complexity, retry_escalation, override_global, override_workspace, override_project, kill_switch}`, when dựng/serve qua preview/ghi trail, then bị từ chối (422 `unknown_reason` ở API, `UnknownReasonError` trong code) và không bao giờ được phát ra; một test pin tập đóng đúng 6 phần tử. [nguồn: "effort reason ngoài tập đóng thì không được chấp nhận" — seed criterion (e); ADR-016 §4 yêu cầu lý do]
- F-063-AC-7 (Must): Given `QA_REASONING_DISABLED=1`, when step chạy, then không payload nào mang `reasoning_effort`, `reason = kill_switch`, level vẫn được chấm và hiển thị; khi biến không đặt, đường bình thường trở lại cho quyết định kế tiếp. [derived: ADR-016 §3 "Biến môi trường `QA_REASONING_DISABLED` chỉ là kill switch vận hành"]

## In Scope

- Cổng provider-support trong `app/llm/adapter.py` + `AgentRuntime.run_step` (`app/agents/runtime.py:204-220`): chỉ thêm key khi `supports_reasoning_effort`; giữ shape `ScriptedLLM`.
- Trần token theo level và charge trên trần hiệu lực; từ chối trước lời gọi khi vượt budget còn lại.
- Trail giải thích theo attempt trên runtime (mở rộng additive quanh `reasoning_decisions`), và route `POST /reasoning/preview` sau cổng token TM-1 như các route control-plane khác.
- Enum `ReasoningReason` (6 giá trị đóng) + validate ở biên API và ở chỗ dựng quyết định; kill switch `QA_REASONING_DISABLED`.
- Tái dùng seam: `mask` (M-004), `estimate_tokens`/`attempt_charge`, `resolve_key`/`explain_key` (M-015), factory/binding của M-016.

## Out of Scope

- Chấm điểm và trọng số (F-061); key/precedence/escalation (F-062).
- Event WS mới hoặc đổi schema: `WS_EVENT_NAMES` giữ **8** tên, `SCHEMA_VERSION` giữ **6**, không bảng/migration mới; trail sống trong runtime + preview, không thêm bảng.
- Model call để phân loại/giải thích; đổi `temperature`; nén prompt; UI Reasoning section (M-020/F-072); sửa `apps/desktop-ui/tests/app_shell.test.ts`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `AgentRuntime` (nội bộ) | write (trail) | Ghi decision record cho mỗi attempt; không ghi DB |
| Operator (HTTP + Bearer TM-1) | read | `POST /reasoning/preview` chỉ đọc, không spawn, không tốn budget, không ghi audit |
| Người dùng cục bộ (Q-04) | read | Thấy mức + lý do qua surfaces của F-062/F-072; không gọi route trực tiếp |

## Entities

| Entity | Fields | Notes |
|---|---|---|
| `ReasoningReason` (enum đóng) | `auto_complexity`, `retry_escalation`, `override_global`, `override_workspace`, `override_project`, `kill_switch` | Giá trị lạ bị từ chối, không "chuẩn hoá" âm thầm |
| `ReasoningTrace` (record theo attempt) | `step_key`, `level`, `score`, `attempt`, `reason`, `effort`, `effort_sent`, `token_ceiling`, `policy_version`, `override_scope` | Index 0/1/2 giữ nguyên nghĩa cũ để oracle xanh |
| `PreviewRequest` / `PreviewResponse` | request `{text, task_type}`; response `{level, score, reason, effort, effort_sent, max_tokens_multiplier, factors[], policy_version}` | Không chứa prompt gốc, không secret |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-063-1 | Gửi effort chỉ khi client khai báo hỗ trợ; giá trị gửi thuộc tập khai báo; không khai báo ⇒ không có key, chỉ áp trần token. | F-063 | ADR-016 §2; seed §D F-062/F-063 |
| BR-063-2 | `reason` thuộc tập đóng 6 giá trị; ngoài tập bị từ chối ở biên, không phát ra, không ghi. | F-063 | seed criterion (e); ADR-016 §4 |
| BR-063-3 | Trần token = base × hệ số level, base ưu tiên tham số tường minh (không nhân), rồi binding; trần tuyệt đối 2.0×; charge trên trần hiệu lực; vượt budget ⇒ từ chối trước lời gọi. | F-063 | seed §D F-062 "không vượt trần chi phí"; M-016 OD-4 |
| BR-063-4 | Mọi payload vẫn qua `mask` trước khi gửi; trail/preview không chứa prompt gốc, không secret thô. | F-063 | ADR-006/KB-006; seed §A.2 |
| BR-063-5 | Bất biến nền tảng: `WS_EVENT_NAMES` = 8, `SCHEMA_VERSION` = 6, không event/bảng mới cho feature này. | F-063 | work order §Invariants; `app/api/events.py:31`; `app/storage/migrations.py:36` |

## Testing Strategy

(populated by qa stage)
