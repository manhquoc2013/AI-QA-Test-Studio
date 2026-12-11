---
id: F-061
name: Complexity Signals
slug: complexity-signals
module-id: M-017
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:55Z
last-updated: 2026-12-11T03:25:40Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/complexity.py
  - services/agent-orchestrator/tests/test/test_reasoning_complexity.py
  - services/agent-orchestrator/tests/test/test_reasoning_signals.py
---
# Feature: Complexity Signals

## Description

Chấm điểm độ phức tạp của **một** step agent bằng bảy tín hiệu cục bộ, rẻ tiền — `prompt_chars` (system + user đã mask), `context_items`, `required_tools`, `artifact_kind`, `ambiguity_markers`, `task_class` (`quick`/`generation`/`analysis`/`healing`) và `retry_count` — rồi map điểm 0..100 sang bốn mức `minimal`/`low`/`medium`/`high`. Hàm thuần: không gọi model, không đọc DB, không đọc `os.environ`, không thời gian, không random. Mỗi tín hiệu bị chặn trần riêng nên một tín hiệu không thể lấn át toàn bộ điểm. Quyết định mang thêm `policy_version` và `factors[]` (điểm đóng góp từng tín hiệu) để F-063 giải thích được mà không phải tính lại.

## Business Intent

Bỏ yêu cầu người dùng phải hiểu "reasoning effort": chất lượng và chi phí của mỗi step do hệ thống tự cân theo độ phức tạp thật của task (ADR-016 §1). Tất định là điều kiện của lợi ích: cùng input phải ra cùng mức để test khẳng định được, để người dùng được giải thích vì sao một step chạy sâu, và để ngưỡng chỉnh được bằng dữ liệu vận hành mà không đổi API (ADR-016 §Consequences). Không có tín hiệu nào cần gọi model, nên quyết định không thêm chi phí và không thêm độ trễ mạng.

## Flow Summary

`AgentRuntime.run_step` chuẩn bị prompt (đã qua `mask`), biết `task_class` của step và số lần retry hiện tại → dựng `TaskSignals` → `score()` cộng bảy hạng tử đã clamp, clamp tổng về 0..100 → `level_for_score()` cắt theo bốn ngưỡng 15/35/60 → trả `ReasoningDecision` (level, score, `policy_version`, `factors[]`). F-062 áp lớp chính sách (override, escalation ≤ 1 bậc, không có mode người dùng) lên level thô này; F-063 gửi `reasoning_effort` theo khai báo provider, áp trần token và ghi trail theo step. F-061 không biết gì về provider, HTTP hay Settings.

## Acceptance Criteria

- F-061-AC-1 (Must): Given cùng một bộ `TaskSignals` (hoặc cùng system/user/task_class/retry_count), when `decide_effort` chạy 1.000 lần, then cả 1.000 lần trả cùng `(level, score, effort, policy_version)` và số lời gọi client đúng bằng số attempt của step — quyết định không phát sinh lời gọi model/mạng. [nguồn: "cùng input → cùng level · không phát sinh lời gọi mạng" — seed §D F-061; ADR-016 §1]
- F-061-AC-2 (Must): Given từng tín hiệu ở đúng trần và vượt trần, when chấm điểm, then đóng góp bằng đúng BR-061-1: prompt 0/400/12.000/20.000 ký tự → 0/1/30/30 điểm; context 0/7/20 item → 0/20/20; tool 0/5/9 → 0/20/20; ambiguity 0/3/6 dấu hiệu → 0/12/12; artifact `""`/`"diff"`/kind khác → 0/10/5; task_class `quick`/`generation`/`analysis`/`healing`/lạ → 0/8/10/14/0; retry 0/1/2/7 → 0/15/30/30. [nguồn: "bảng điểm có unit test biên (clamp từng tín hiệu)" — seed §D F-061]
- F-061-AC-3 (Must): Given mọi tổ hợp tín hiệu, when chấm điểm, then 0 ≤ score ≤ 100 và `level_for_score` map đúng tại biên: 14→`minimal`, 15→`low`, 34→`low`, 35→`medium`, 59→`medium`, 60→`high`, 100→`high`. [nguồn: "Điểm 0..100 map sang `minimal | low | medium | high`" — ADR-016 §2]
- F-061-AC-4 (Must): Given input suy biến (`context_items`/`required_tools`/`ambiguity_markers`/`retry_count` âm, prompt rỗng, `task_class` lạ, `artifact_kind` lạ), when chấm điểm, then không ném exception, mỗi hạng tử âm đóng góp 0, class lạ đóng góp 0, artifact khác rỗng-khác-`diff` đóng góp 5, và score vẫn nằm trong 0..100. [derived: biên âm/giá trị lạ chưa có trong seed — cùng yêu cầu "tất định" với input bất kỳ]
- F-061-AC-5 (Must): Given không có DB, không có app, không có mạng, when gọi `decide_effort`, then vẫn trả quyết định (không đọc settings, không đọc env, không clock/random) và 10.000 quyết định chạy dưới 1 s trên máy CI (p50 < 0,5 ms). [derived: ADR-016 §1 "tín hiệu rẻ … không gọi model"]
- F-061-AC-6 (Must): Given một golden vector đóng băng (fixture signals → score/level), when đổi bất kỳ trọng số hay ngưỡng nào mà không tăng `policy_version`, then test golden đỏ; mọi `ReasoningDecision` và mọi response `/reasoning/preview` mang `policy_version` khác rỗng. [derived: ADR-016 §Consequences "ngưỡng có thể tinh chỉnh … mà không đổi API"]

## In Scope

- `score()`, `level_for_score()` và `decide_effort()` trong `services/agent-orchestrator/app/agents/complexity.py` (mở rộng additive: `factors[]`, `policy_version`, tham số cho F-062/F-063).
- Bảng trọng số/trần của bảy tín hiệu và bốn ngưỡng level, kèm golden vector và unit test biên.
- Bảo toàn hợp đồng đang xanh: `app/agents/runtime.py:198-203` vẫn gọi `decide_effort(system=..., user=..., task_class=..., retry_count=...)`, `ScriptedLLM` call shape không đổi (`test_reasoning_complexity.py:93-97`).

## Out of Scope

- Override, precedence, escalation và trần token — F-062/F-063.
- Cổng provider-support, payload `reasoning_effort`, route `/reasoning/preview`, trail theo step — F-063.
- Phân loại bằng model, đổi `temperature` theo mức (ADR-016 §Alternatives rejected), UI chỉnh ngưỡng, bảng DB hay migration mới.
- Sửa `services/agent-orchestrator/app/**` ở stage này (chỉ đặc tả); sửa `docs/intel/**`, `_state.md`, `_gates.json`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng cục bộ (Q-04, một người) | none | Không cấu hình, không thấy tín hiệu thô; chỉ thấy mức và lý do khi F-063 hiển thị |
| `AgentRuntime` (nội bộ) | read | Nơi duy nhất gọi `decide_effort` cho mỗi attempt; không có route riêng cho F-061 |
| Operator (HTTP + Bearer TM-1) | read | Chỉ đọc được quyết định qua `/reasoning/preview` (F-063); F-061 không mở route |

Không RBAC (Q-04): không có role nào ghi được tín hiệu hay ngưỡng qua API.

## Entities

| Entity | Fields | Notes |
|---|---|---|
| `TaskSignals` | `prompt_chars`, `context_items`, `required_tools`, `artifact_kind`, `ambiguity_markers`, `task_class`, `retry_count` | frozen dataclass, có sẵn |
| `ReasoningDecision` | `level`, `score`, `effort`, `max_tokens_multiplier`, `policy_version`, `factors[]` | `policy_version`/`factors` là phần thêm additive của M-017 |
| `factors[]` | `{signal, points, capped: boolean}` | Một phần tử cho mỗi tín hiệu; tổng `points` = `score` trước clamp tổng |

Không entity lưu trữ: không bảng, không row — quyết định là giá trị tính tại chỗ.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-061-1 | Bảy hạng tử và trần: `min(prompt_chars // 400, 30)` + `min(max(context_items,0) × 3, 20)` + `min(max(required_tools,0) × 4, 20)` + `min(max(ambiguity_markers,0) × 4, 12)` + (`diff`→10, kind khác rỗng→5, rỗng→0) + `TASK_CLASS_WEIGHT` (quick 0, generation 8, analysis 10, healing 14, lạ 0) + `min(max(retry_count,0) × 15, 30)`; tổng clamp 0..100. | F-061 | `app/agents/complexity.py:63-74`; ADR-016 §1 |
| BR-061-2 | Ngưỡng level: `<15` minimal, `<35` low, `<60` medium, còn lại high; bốn mức là tập đóng, không có mức thứ năm. | F-061, F-062 | `app/agents/complexity.py:77-84`; ADR-016 §2 |
| BR-061-3 | Hàm thuần: cùng input → cùng output; không model call, không I/O, không random, không đọc env/DB. | F-061 | ADR-016 §1, §Alternatives rejected |
| BR-061-4 | `policy_version` là một hằng của module, tăng mỗi lần đổi trọng số/ngưỡng; quyết định luôn mang nó. | F-061, F-063 | ADR-016 §Consequences (derived) |

## Testing Strategy

(populated by qa stage)
