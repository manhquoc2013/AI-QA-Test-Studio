---
id: F-052
name: Campaign Lifecycle
slug: campaign-lifecycle
module-id: M-013
status: proposed
classification: local
priority: high
created: 2026-12-08T12:20:39Z
last-updated: 2026-12-09T10:21:03Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/campaigns/service.py
  - services/agent-orchestrator/app/campaigns/__init__.py
  - services/agent-orchestrator/app/storage/db.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py
---
# Feature: Campaign Lifecycle

## Description

Campaign là đơn vị nghiệm thu: nó ghim **một danh tính build** và **một tập case** tại thời điểm tạo,
rồi ghi lại kết quả từng case đã chạy thật vào `execution_runs` với cùng `build_sha` và `case_set_hash`.
Feature này lo trọn vòng `design → start → record_case_result → resume → status` trong
`app/campaigns/service.py`, giữ mọi ghi qua repository single-writer, và bảo đảm migration chỉ thêm cột
(`campaigns` + 5 cột mới trên `execution_runs`) mà không mất dữ liệu cũ. Điểm mấu chốt: `resume` chỉ
tái dùng kết quả `PASS` khi build và tập case chưa đổi; mọi thứ còn lại phải chạy lại. Verdict của
campaign do luật của F-053 tính từ số đếm và `check_results`, **không** lấy từ `exit_code`.

## Business Intent

Không có campaign thì "chạy test" chỉ là một đống log rời: không ai trả lời được "bản build nào đã
được nghiệm thu, với tập case nào, và kết quả còn hiệu lực không". Ghim build + ghim tập case + luật
tái dùng chặt biến một lần chạy thành một phát biểu kiểm chứng được, và biến lần chạy lại thành công
việc có ngân sách thay vì luôn chạy lại từ đầu. Đây cũng là mảnh dữ liệu mà F-045 (runner) và F-047
(optimizer) cùng đọc.

## Flow Summary

Main: `design(project_id, case_ids)` → ghim `build_sha`/`build_identity` (đọc git tại workspace, không
shell, timeout 10 s) + `case_set_hash` → `status='designed'`; `start` → `status='running'` + `started_at`;
runner chạy từng case và gọi `record_case_result` → một dòng `execution_runs` mang `campaign_id`,
`build_sha` của campaign, `verdict` (từ F-053) và `check_results_json`; kết thúc → `status='completed'`
+ `ended_at`.

Alternate: `resume` → trả `{reused, stale, missing}`; chỉ `PASS` cùng build + cùng `case_set_hash` được
tái dùng, phần còn lại chạy lại; `status` trả counts `{pass, fail, blocked, indeterminate, unknown,
stale, missing}` + verdict tổng.

Error: `start` lần hai hoặc campaign đã `completed` ⇒ `ValueError`, trạng thái không đổi; id không tồn
tại ⇒ `KeyError`; workspace không phải git ⇒ `build_identity='unresolved'`, `build_sha=NULL` và không
tái dùng `PASS` nào; ghi kết quả với field lạ ⇒ `TypeError` (không âm thầm bỏ dữ liệu).

## Acceptance Criteria

Dãy id giữ nguyên từ nguồn M-008 (module-brief trên nhánh `ai-studio/session/ses_dab92c942ffe0LsEeSV1agQ3QF/session`,
commit `2924a5a08`, `4a4885640`); nội dung viết lại theo định dạng tiêu chí của M-013.

- AC-29 (Must): Given `design(project_id, case_ids)`, when tạo campaign, then có bản ghi `campaigns` với
  `status='designed'`, `build_identity` hợp lệ và `case_set_hash = sha256` của các dòng `case_id@version`
  đã sort — đổi thứ tự tham số không đổi hash. Nguồn: M-008 AC-29; spec §4.1.
- AC-30 (Must): Given campaign đang `designed`, when `start`, then `status='running'` + `started_at`;
  `start` lần hai bị từ chối bằng `ValueError`; id lạ ⇒ `KeyError`. Nguồn: M-008 AC-30; spec §11 GĐ3.
- AC-31 (Must): Given `record_case_result`, when ghi, then `execution_runs` có `campaign_id`, `build_sha`
  của campaign, `verdict` do F-053 tính, `check_results_json` (`null` khi không gửi check) và
  `test_cases.last_run_status` được cập nhật — exit code **không** phải nguồn của `verdict`. Nguồn:
  M-008 AC-31; spec §4.1, §6.
- AC-32 (Must): Given một thư mục bất kỳ, when `resolve_build_sha`, then git repo ⇒ `(sha, "resolved")`,
  còn lại ⇒ `(None, "unresolved")`, không ném lỗi (timeout 10 s, không shell). Nguồn: M-008 AC-32;
  spec §4.1.
- AC-33 (Must): Given `resume`, when tính, then `{reused, stale, missing}` đúng BR-3: `PASS` chỉ tái
  dùng khi cùng `build_sha` **và** `case_set_hash` chưa đổi; build NULL/unresolved ⇒ `stale`. Tái dùng
  không đọc lại evidence bundle — cổng đầy đủ là cổng lúc ghi (AC-54). Nguồn: M-008 AC-33; spec §11
  GĐ3; SCR-2.
- AC-34 (Must): Given `status`, when đọc, then trả campaign + `counts{pass,fail,blocked,indeterminate,
  unknown,stale,missing}` + `verdict` = `aggregate_verdict(missing_required=len(missing))`. Nguồn:
  M-008 AC-34; spec §11.
- AC-35 (Must): Given DB đã có dữ liệu cũ, when `initialize_schema` chạy hai lần, then 5 cột mới có mặt
  đúng một lần, dòng cũ nguyên vẹn (`verdict='UNKNOWN'`), không drop/rewrite bảng. Nguồn: M-008 AC-35;
  spec §4.1; BR-11.

## In Scope

- `services/agent-orchestrator/app/storage/db.py`: DDL `campaigns` + 5 cột mới trên `execution_runs`
  (`campaign_id`, `build_sha`, `verdict`, `check_results_json`, `failure_branch`) và `_migrate_added_columns`.
- `services/agent-orchestrator/app/storage/migrations.py`: bước ladder kế tiếp (hiện `SCHEMA_VERSION = 2`),
  additive, idempotent.
- `services/agent-orchestrator/app/repository/repository.py`: các phương thức ghi đơn-writer.
- `services/agent-orchestrator/app/campaigns/service.py` (mới): `design`, `start`, `record_case_result`,
  `resume`, `status`, `resolve_build_sha`.
- `services/agent-orchestrator/tests/test_campaign_verdict.py` (mới).

## Out of Scope

- `failure_branch` (P1) — chỉ chừa cột, không tính nhánh lỗi.
- UI desktop hiển thị campaign (M-007 sở hữu bề mặt UI).
- Tái dùng kết quả **không phải** `PASS` (FAIL luôn phải chạy lại).
- Backfill dữ liệu `execution_runs` cũ vào campaign.
- Luật verdict chi tiết và check do máy chứng nhận (F-053); chạy case (F-045).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư QA (người dùng) | owner | Thiết kế campaign, chạy, xem verdict, quyết định chạy lại |
| `CampaignService` | write | Ghim build + tập case, ghi kết quả, tính verdict tổng |
| Repository (single-writer) | write | Mọi ghi qua `self._queue.submit(...)`; một transaction mỗi thao tác |
| Model/LLM | none | **Không** tham gia phán verdict |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| `campaigns` | `id` | `build_sha`, `build_identity`, `case_set_hash`, `status`, `started_at`, `ended_at` |
| `execution_runs` (mở rộng) | `id` | `campaign_id`, `build_sha`, `verdict`, `check_results_json`, `failure_branch` |
| `Verdict` | — | `PASS`, `FAIL`, `BLOCKED`, `INDETERMINATE`, `UNKNOWN` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `build_identity` ∈ `resolved`/`caller_supplied`/`unresolved`; `build_sha = NULL` chỉ hợp lệ với `unresolved` | AC-29, AC-32 | M-008 BR-1; spec §4.1 |
| BR-2 | `case_set_hash = sha256` của các dòng `case_id@version` đã sort, nối `\n` — bất biến theo thứ tự tham số | AC-29 | M-008 BR-2; spec §4.1 |
| BR-3 | `PASS` chỉ tái dùng khi cùng `build_sha` và `case_set_hash` chưa đổi; build NULL/unresolved ⇒ không tái dùng `PASS` nào | AC-33 | M-008 BR-3; spec §11 GĐ3 |
| BR-11 | Migration additive/idempotent: đọc `PRAGMA table_info`, `ALTER TABLE ADD COLUMN` cho cột thiếu, không mất dữ liệu cũ | AC-35 | M-008 BR-11; spec §4.1 |
| BR-5 | `passed`/`failed` NULL ⇒ `UNKNOWN`; exit code không phải sự thật của sản phẩm | AC-31, AC-34 | M-008 BR-5; spec §11 |

## Edge Cases

| Tình huống | Hành vi |
|---|---|
| `build_sha=NULL` (workspace không phải git) | `build_identity='unresolved'`; `resume` không tái dùng `PASS` nào |
| Tập case đổi (thêm/bớt case) | `case_set_hash` đổi ⇒ `PASS` cũ thành `stale` |
| Case có kết quả FAIL nhưng không có PASS | `missing` (không có gì để tái dùng) |
| Campaign đã `completed`, gọi `start` | `ValueError`, không đổi trạng thái |
| `status()` không truyền `case_ids` | `stale`/`missing` = 0 vì DB chỉ lưu hash của tập case |
| Ghi kết quả với field lạ | `TypeError` — không âm thầm bỏ dữ liệu |

## Testing Strategy

`services/agent-orchestrator/tests/test_campaign_verdict.py` (pytest, tmp SQLite WAL): lifecycle đầy đủ
`design→start→record→completed`; `start` hai lần ra `ValueError`; migration idempotent trên DB legacy
có dữ liệu; `resume` giữ/loại `PASS` đúng BR-3 (đổi build, đổi tập case, build unresolved);
`case_set_hash` ổn định khi đảo thứ tự `case_ids`; `resolve_build_sha` trên thư mục không phải git.
Negative control: `verdict` của một case `exit_code=0` nhưng `failed>0` phải là `FAIL`.
