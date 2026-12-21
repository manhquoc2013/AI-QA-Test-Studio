---
id: F-101
name: Reasoning Policy v2
slug: reasoning-policy-v2
module-id: M-030
status: proposed
classification: local
priority: high
created: 2026-12-19T02:56:42Z
last-updated: "2026-12-21T06:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/complexity.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/api/reasoning_router.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py
  - services/agent-orchestrator/tests/test/test_reasoning_compat.py
---
# Feature: Reasoning Policy v2

## Description

F-101 nâng reasoning policy lên v2 (`m017.2`): runtime nạp đủ 7 tín hiệu cục bộ — bổ sung `context_items`, `required_tools`, `ambiguity_markers`, `artifact_kind` bên cạnh `prompt_chars`, `task_class`, `retry_count` — vào `TaskSignals` để `complexity.py` chấm điểm và chọn effort; áp effort floor/ceiling theo profile (F-093 `effort_min`/`effort_max`) và clamp kèm reason code khi vượt biên; `GET /reasoning/status` bổ sung `signals_json` và `policy_version`. Mặc định giữ tương thích ngược `m017.1` (cùng score/effort trên fixture cũ); calibration từ dữ liệu eval là opt-in `reasoning.calibrated` (bool, default `false`), không gọi mạng, tất định.

## Business Intent

Complexity hiện đã có 7 tín hiệu nhưng runtime chỉ truyền 3 (`prompt_chars`, `task_class`, `retry_count`), bốn tín hiệu còn lại bị bỏ phí; profile role có `effort_min`/`effort_max` nhưng chưa được dùng để chặn effort. F-101 nâng chất lượng quyết định mức độ suy nghĩ mà không phá hành vi cũ: dùng đủ tín hiệu cục bộ và biên profile, minh bạch qua `signals_json`, đồng thời cho phép hiệu chỉnh ngưỡng từ dữ liệu eval khi người vận hành chủ động bật.

## Flow Summary

- **Main:** mỗi step trong `AgentRuntime` gom 7 tín hiệu cục bộ không I/O (`prompt_chars`, `context_items`, `required_tools` = số tool definitions, `ambiguity_markers`, `task_class`, `retry_count`, `artifact_kind`) → `decide_effort`/`factor_breakdown` trong `app/agents/complexity.py` chấm điểm từng factor (7 factor, clamp) → band level → remap effort theo provider → clamp vào `[effort_min, effort_max]` của profile role nếu có, vượt biên ⇒ clamp + reason code `profile_clamp` → ghi `ReasoningTrace` kèm `policy_version=m017.2`, signals; `GET /reasoning/status` trả `signals_json` + `policy_version`.
- **Alternate:** không có settings row/profile ⇒ policy mặc định (`reasoning.calibrated=false`) cho cùng `score`/`level`/`effort` như `m017.1` trên fixture cũ (4 tín hiệu mới = 0/empty); profile không khai `effort_min`/`effort_max` ⇒ không clamp; override/kill-switch/retry-escalation cap giữ hành vi hiện có; `reasoning.calibrated=true` ⇒ dùng ngưỡng hiệu chỉnh từ dữ liệu eval (tất định, offline; không có dữ liệu ⇒ quay về mặc định); `POST /reasoning/preview` phản ánh cùng policy v2.
- **Error:** `reasoning.calibrated` sai kiểu (không phải bool) ⇒ 422 typed, 0 row settings + 0 audit; effort ngoài `[effort_min, effort_max]` ⇒ clamp về biên gần nhất + reason `profile_clamp` (không bao giờ gửi effort ngoài biên); profile có `effort_min > effort_max` ⇒ đã bị validation F-093 từ chối; thiếu/sai token `/reasoning/*` ⇒ 401; `/reasoning/status` không gọi provider, không ghi DB; policy vẫn chạy offline 0 network.

## Acceptance Criteria

- **AC-9 (Must):** Given một step có `context_items=12`, `required_tools=3`, `ambiguity_markers=2`, `artifact_kind=artifact` (cùng `prompt_chars`/`task_class`/`retry_count`), when runtime dựng `TaskSignals` và chấm policy v2, then cả 7 tín hiệu được nạp và `factor_breakdown` có đủ đóng góp từng factor (`prompt`, `context`, `tools`, `ambiguity`, `artifact`, `task_class`, `retry`) theo đúng hằng số clamp hiện có, tổng factor = `score`; signals/trace tất định, không I/O. [nguồn: phu-luc-P8 §D F-101(1) "step có `context_items=12`, `required_tools=3`, `ambiguity_markers=2`, `artifact_kind=artifact` → `factor_breakdown` có đủ đóng góp từng factor"; §2.3; complexity.py]

- **AC-10 (Must):** Given policy mặc định (`reasoning.calibrated=false`/không có settings row), when chạy trên fixture cũ (4 tín hiệu mới = 0/empty như trước F-101), then `score`, `level`, `effort`/`effort_sent` và thứ tự quyết định y hệt `m017.1` (golden regression), `policy_version` = `m017.2`; band thresholds, override, kill-switch, retry-escalation cap không đổi. [nguồn: phu-luc-P8 §D F-101(2) "policy mặc định trên fixture cũ cho cùng `score`/`effort` như `m017.1` (golden regression)"; §F "`policy_version` (`m017.2`)"; §A.2]

- **AC-11 (Must):** Given profile role có `effort_min`/`effort_max` (F-093 `agents.profiles`), when effort được chọn nằm ngoài `[effort_min, effort_max]`, then effort bị clamp về biên gần nhất, `effort`/`effort_sent` luôn trong `[effort_min, effort_max]`, reason code là `profile_clamp` (reason enum mới — OD-5); when effort trong biên hoặc profile không khai biên, then không clamp và reason giữ nguyên (`auto_complexity`/`override_*`/`retry_escalation`/`kill_switch`); trace ghi reason sau clamp. [nguồn: phu-luc-P8 §D F-101(3) "effort luôn trong `[effort_min, effort_max]` của profile; vượt → clamp + reason code"; §C F-101 "effort floor/ceiling theo profile"; profiles.py, reasoning_settings.py]

- **AC-12 (Must):** Given `GET /reasoning/status` (sau token dependency loopback), when gọi, then response bổ sung `signals_json` liệt kê đủ 7 tín hiệu policy v2 dùng và `policy_version` = `m017.2`, giữ các field status hiện có; route vẫn read-only (không gọi provider, không ghi row; 401 khi thiếu/sai token); `POST /reasoning/preview` trả `factors` đủ 7 factor và `policy_version=m017.2`, cùng quyết định với runtime cho cùng signals. [nguồn: phu-luc-P8 §F "Reasoning: `GET /reasoning/status` bổ sung `signals_json` + `policy_version` (`m017.2`)"; §D F-101(3) "`/reasoning/status` liệt kê đủ tín hiệu `signals_json`"; reasoning_router.py]

- **AC-13 (Must):** Given settings registry và app `create_app(settings_keys=SHIPPED_SETTING_KEYS)`, when đọc/ghi `reasoning.calibrated`, then key kiểu bool, default `false`, opt-in, non-secret, ladder M-015 + audit 1 row/write; `false`/không có row ⇒ hành vi `m017.1` (AC-10); `true` ⇒ calibration tất định từ dữ liệu eval (F-099), không gọi mạng, không có dữ liệu ⇒ mặc định; giá trị sai kiểu ⇒ 422 typed, 0 row `app_settings` + 0 audit; `create_app()` mặc định vẫn boot (`DEFAULT_SETTING_KEYS=()`). [nguồn: phu-luc-P8 §F "`reasoning.calibrated` | bool | `false` | opt-in"; §C F-101 "calibration opt-in `reasoning.calibrated`"; bo-sung-P8 §5 #3; §A.6]

## In Scope

- Nạp 4 tín hiệu còn trống vào `TaskSignals` trong runtime (`context_items`, `required_tools`, `ambiguity_markers`, `artifact_kind`) + `factor_breakdown` đủ 7 factor
- `POLICY_VERSION = "m017.2"` trong `app/agents/complexity.py`; giữ weights/bands mặc định tương thích `m017.1`
- Effort floor/ceiling theo profile `agents.profiles` (`effort_min`/`effort_max`) + clamp + reason code `profile_clamp`
- `GET /reasoning/status` thêm `signals_json` + `policy_version` (`app/api/reasoning_router.py`); `POST /reasoning/preview` đồng bộ policy v2
- Settings key `reasoning.calibrated` (bool, default false, opt-in, non-secret, ladder + audit) ở `app/settings/registry.py` + `SHIPPED_SETTING_KEYS` (`app/api/server.py`)
- Tests `tests/test/test_reasoning_policy_v2.py`, `tests/test/test_reasoning_compat.py` (golden `m017.1`, signals, clamp, status)

## Out of Scope

- Không đổi weights/bands mặc định của `m017.1` khi calibration tắt; không đổi `reasoning.override` (1 knob hiện có), kill-switch, retry-escalation cap
- Không thêm settings key nào khác ngoài `reasoning.calibrated`; không thêm bảng/cột/migration (`migrations.py` thuộc F-096); không sửa eval harness (F-099) / scorecard (F-100)
- Không gọi mạng/LLM khi chấm policy; calibration không gọi provider; không UI mới; không ghi prompt/response
- Không sửa `docs/intel/**`, `_gates.json`, module khác (M-028/M-029/M-031), `docs/JOURNAL.md`; không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Bearer TM-1) | configure/read | Ghi `reasoning.calibrated` (bool, default false); đọc `GET /reasoning/status`; 401 khi thiếu/sai token |
| `AgentRuntime` | signals provider | Dựng `TaskSignals` đủ 7 tín hiệu cục bộ; áp override/kill-switch/retry cap; ghi `ReasoningTrace` |
| `complexity.py` policy | decision owner | Chấm điểm, band, remap effort, clamp profile + reason `profile_clamp`, `POLICY_VERSION=m017.2` |
| `agents.profiles` (F-093) | bounds source | Cung cấp `effort_min`/`effort_max` theo role/scope |
| Settings registry M-015 | validate/audit | Bool, non-secret, ladder; 1 audit row/write, 0 khi 422 |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `TaskSignals` (7 signals) | `prompt_chars`, `context_items`, `required_tools`, `ambiguity_markers`, `retry_count`, `task_class`, `artifact_kind`; nạp đầy đủ trong runtime từ step context (cục bộ, tất định) |
| `ReasoningDecision` / `ReasoningTrace` | level, score, effort, reason (`auto_complexity`/`retry_escalation`/`override_*`/`kill_switch`/`profile_clamp`), `policy_version` = `m017.2`, signals |
| Profile `[effort_min, effort_max]` | Biên effort theo role từ `agents.profiles` (F-093); null = không chặn |
| `signals_json` | JSON liệt kê 7 tín hiệu policy v2 (schema chi tiết — OD-4) trả trong `GET /reasoning/status` |
| `reasoning.calibrated` (settings) | bool, default `false`, opt-in; `false` ⇒ `m017.1` behaviour; `true` ⇒ calibration từ eval data offline |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-6 | Policy v2 nạp đủ 7 tín hiệu cục bộ (bổ sung `context_items`, `required_tools`, `ambiguity_markers`, `artifact_kind` trong runtime); `factor_breakdown` trả đủ 7 factor clamp có tổng = `score`; thuần tất định, không I/O, không network; `POLICY_VERSION = "m017.2"` | complexity/runtime | phu-luc-P8 §D F-101(1), §C F-101, complexity.py |
| BR-7 | Back-compat: mặc định (`reasoning.calibrated=false`/không có settings row) reproduce `m017.1` `score`/`level`/`effort` trên fixture cũ (4 tín hiệu mới = 0/empty); band thresholds/weights mặc định, override, kill-switch, retry-escalation cap giữ nguyên; chỉ `policy_version` đổi thành `m017.2` | complexity/runtime | phu-luc-P8 §D F-101(2), §A.2, §F |
| BR-8 | Effort luôn trong `[effort_min, effort_max]` của profile role (F-093) nếu biên được khai; vượt biên ⇒ clamp về biên gần nhất + reason code `profile_clamp` (OD-5); không khai biên ⇒ không clamp; trace ghi reason cuối | runtime/complexity | phu-luc-P8 §D F-101(3), §C F-101, profiles.py |
| BR-9 | `GET /reasoning/status` bổ sung `signals_json` (đủ 7 tín hiệu) + `policy_version = "m017.2"`, giữ field cũ, read-only (không provider call, không ghi DB); `POST /reasoning/preview` đồng bộ policy v2 | `reasoning_router.py` | phu-luc-P8 §F, §D F-101(3), reasoning_router.py |
| BR-10 | `reasoning.calibrated` bool default `false` opt-in, non-secret, ladder M-015 + audit 1 row/write, 422 sai kiểu; `false` ⇒ hành vi `m017.1`; `true` ⇒ calibration từ dữ liệu eval F-099 tất định, offline, không dữ liệu ⇒ mặc định | settings/complexity | phu-luc-P8 §F, §C F-101, bo-sung-P8 §5 |

## Testing Strategy

(populated by qa stage)
