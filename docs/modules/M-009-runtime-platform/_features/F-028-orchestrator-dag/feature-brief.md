---
id: F-028
name: Orchestrator DAG (checkpoint/resume/cancel)
slug: orchestrator-dag
module-id: M-009
status: implemented
classification: local
priority: medium
created: 2026-12-08T11:45:19Z
last-updated: 2026-12-09T01:47:53Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/orchestrator.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/tests/test/test_orchestrator_resume.py
---
# Feature: Orchestrator DAG (checkpoint/resume/cancel)

## Description

Một kế hoạch có thứ tự gồm các `DagStep` được thực thi qua `AgentRuntime` (action nhận step key theo run, nên `runtime.run_step(step_key=...)` tái dùng cache replay của F-019/F-020). Sự thật bền vững nằm ở bảng `task_steps` (migration v1): orchestrator ghi `PENDING` cho mọi step trước khi chạy, `RUNNING` trước khi một step chạy, rồi `DONE`/`FAILED` kèm checkpoint; `attempt` tăng mỗi lần chạy lại một step. `run()` bắt đầu một run mới (bắt buộc có `project_id`), `resume()` tiếp tục từ step đầu tiên chưa `DONE` và bỏ qua các step đã xong, `cancel()` đánh `CANCELLED` mọi step còn mở và chốt run ở trạng thái huỷ. Mỗi lần đổi trạng thái phát một sự kiện lên `EventBus` của F-026 (`session.started`, `agent.status`, `test.progress`, `session.completed`, `session.error`).

## Business Intent

Một phiên agent có thể chết giữa chừng (crash, timeout LLM, mất điện) sau khi đã tốn thời gian và token. Người dùng cần chạy tiếp từ đúng step dang dở thay vì làm lại từ đầu, không bao giờ có hai bản ghi cho cùng một step, và có thể dừng một phiên đang chạy mà trạng thái cuối vẫn nhất quán (DB = sự kiện UI = trạng thái run).

## Flow Summary

`run(run_id, plan, project_id)` → `_ensure_run` tạo `execution_runs` status `RUNNING` (hoặc tái dùng nếu đã có) → `_seed_steps` upsert từng step `PENDING` (không ghi đè state đã có) → phát `session.started` → lặp từng step: bỏ qua nếu đã `DONE` (ghi vào `skipped`), nếu chưa thì `RUNNING` + tăng `attempt` → gọi action → thành công ghi `DONE` + checkpoint + `test.progress`, thất bại ghi `FAILED` + checkpoint rồi phát `session.error` và trả `RunReport(FAILED, failed_step)`. `resume(run_id)` đọc plan đã biết (hoặc plan truyền vào) → nếu run đã `CANCELLED` thì trả `CANCELLED` ngay, không chạy gì → phát `agent.status` kèm `resumed: true` → chạy lại vòng trên. `cancel(run_id)` đánh `CANCELLED` mọi step còn mở, set run `CANCELLED`, phát `session.error` với `reason="cancelled"`.

## Acceptance Criteria

- AC-1 (Must): Given kế hoạch 4 step, when step index 2 ném lỗi, then `RunReport.status = FAILED` với `failed_step = 2`, danh sách `task_steps` là `[DONE, DONE, FAILED, PENDING]` (step 4 không chạy) và `execution_runs` của run ở `FAILED`. (trace: `tests/test_orchestrator_resume.py::test_resume_skips_done_steps_and_completes_the_rest`)
- AC-2 (Must): Given run đã `FAILED` ở step 2, when `resume(run_id)`, then `status = DONE`, `skipped = (0, 1)`, `executed = (2, 3)`, các step 0–1 không bị chạy lại, `attempt = [1, 1, 2, 1]`, và mỗi cặp `(run_id, step_index)` chỉ có đúng một dòng. (trace: `::test_resume_skips_done_steps_and_completes_the_rest`)
- AC-3 (Must, boundary): Given action nhận `step_key`, when chạy rồi resume cùng `run_id`, then key có dạng `<run_id>:<2 chữ số index>` (`R-KEYS:00`…`R-KEYS:02`) và step bị chạy lại nhận **cùng** key như lần đầu (cache replay tái dùng được). (trace: `::test_step_keys_are_run_scoped_and_reused_after_resume`)
- AC-4 (Must): Given một run hoàn tất không lỗi, when đọc chuỗi sự kiện, then `session.started` là frame đầu, `agent.status` xuất hiện một lần cho mỗi `DONE`/`FAILED` (4 lần với 4 step), `test.progress` một lần cho mỗi step xong (4 lần), `session.completed` là frame cuối và mang `run_id`. (trace: `::test_events_are_published_on_every_state_change`)
- AC-5 (Must, unhappy — cancel): Given run đang dở dang, when `cancel(run_id)`, then mọi step còn mở thành `CANCELLED`, run ở `CANCELLED`, frame cuối là `session.error` với `reason = "cancelled"`; và `resume()` trên run đã huỷ trả `CANCELLED` mà không thực thi step nào. (trace: `::test_cancel_marks_remaining_steps_and_publishes_session_error`)
- AC-6 (Must, unhappy — invalid input / not found): Given gọi sai điều kiện, when `resume("R-UNKNOWN")` không có plan, then ném `KeyError`; when `run(run_id, plan)` cho run mới mà thiếu `project_id`, then ném `ValueError`. (trace: `::test_resume_without_a_known_plan_is_a_lookup_error`, `::test_run_without_project_id_refuses_a_new_run`)

## In Scope

- `DagStep` (tên + action) và `Orchestrator.run / resume / cancel` trả `RunReport` (`run_id`, `status`, `executed`, `skipped`, `failed_step`).
- Checkpoint bền vững trên `task_steps`: `PENDING` → `RUNNING` → `DONE`/`FAILED`, `attempt` tăng khi chạy lại, `checkpoint` lưu kết quả/ lỗi của step, upsert không hạ cấp một dòng `DONE`.
- Resume chỉ chạy lại step chưa `DONE`; run `CANCELLED` không hồi sinh.
- Step key theo run (`<run_id>:<index>`) để tái dùng LLM replay cache.
- Phát sự kiện trạng thái qua `EventBus` của F-026 ở mỗi chuyển trạng thái và khi huỷ.

## Out of Scope

- DAG song song/nhiều nhánh: plan là danh sách tuyến tính, các step chạy tuần tự; không có join/fan-out theo dependency.
- Lập lịch, retry tự động có backoff, dead-letter: một step lỗi là `FAILED` và dừng run; chạy lại chỉ qua `resume()` do người gọi định đoạt.
- Planner sinh plan từ yêu cầu người dùng (phân rã test case) — thuộc module agent/M-010+; F-028 chỉ thực thi plan được trao.
- Giới hạn tài nguyên (token/time budget cho cả run) và huỷ giữa một step đang chạy (cancel chỉ đánh dấu step còn mở, không kill action đang thực thi).
- Resume xuyên tiến trình với plan không được truyền lại: `_plans` là bộ nhớ trong tiến trình, nên caller phải truyền plan khi resume sau restart.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng/agent điều khiển phiên (caller của `run/resume/cancel`) | operator | Quyết định chạy, chạy tiếp hay huỷ; phải cung cấp `project_id` cho run mới và plan khi resume sau restart. |
| Orchestrator (in-process) | system | Ghi duy nhất chủ sở hữu `task_steps` của run; phát sự kiện trạng thái. |
| Desktop UI | observer | Chỉ theo dõi qua sự kiện WS (F-026); không gọi trực tiếp orchestrator ở P0. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `DagStep` | `name` + `action(step_key) -> dict`; thứ tự trong tuple plan chính là `step_index`. |
| `RunReport` | `run_id`, `status` ∈ {DONE, FAILED, CANCELLED}, `executed` (index đã chạy), `skipped` (index đã DONE từ trước), `failed_step`. |
| `TaskStep` (task_steps v1) | `run_id`, `step_index`, `step_name`, `state`, `attempt`, `checkpoint`, `updated_at`; PK `(run_id, step_index)`. |
| `ExecutionRun` | Dòng `execution_runs` của run: `project_id`, `status` (RUNNING/DONE/FAILED/CANCELLED), timestamp. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Một run mới bắt buộc có `project_id`; nếu `run_id` đã tồn tại thì `run()` tái dùng run hiện có thay vì tạo bản ghi thứ hai. | `_ensure_run` | `app/agents/orchestrator.py:70-80` |
| BR-2 | Seed step là upsert giữ nguyên state đã có; một step `DONE` không bao giờ bị chạy lại hay ghi đè. | `_seed_steps`, `_execute` | `orchestrator.py:82-91, 141-147` |
| BR-3 | Step key luôn là `<run_id>:<index 2 chữ số>`, không đổi giữa lần chạy đầu và lần resume, để tái dùng replay cache. | step action | `tests/test_orchestrator_resume.py::test_step_keys_are_run_scoped_and_reused_after_resume` |
| BR-4 | Run `CANCELLED` là trạng thái cuối: `resume()` trả `CANCELLED` và không thực thi step nào. | `resume` | `orchestrator.py:119-123` |
| BR-5 | `cancel()` đánh `CANCELLED` mọi step còn mở, set run `CANCELLED` và phát `session.error` với `reason="cancelled"` — DB và sự kiện không được lệch nhau. | `cancel` | `orchestrator.py:125-138` |

## Testing Strategy

(populated by qa stage)
