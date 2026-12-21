---
id: F-103
name: "Evidence & Storage Retention"
slug: evidence-storage-retention
module-id: M-031
status: proposed
classification: local
priority: medium
created: "2026-12-19T02:56:59Z"
last-updated: "2026-12-21T06:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/cli/__init__.py
  - services/agent-orchestrator/app/cli/maintenance_run.py
  - services/agent-orchestrator/tests/test/test_retention_prune.py
  - services/agent-orchestrator/tests/test/test_storage_indexes.py
---

# Feature: Evidence & Storage Retention

## Description

F-103 thêm chính sách lưu trữ evidence và bảo trì DB chạy qua CLI thủ công: hai settings `storage.retention.days` và `storage.retention.max_bundles_per_project` (kiểu int, default `0` = tắt, khai báo qua ladder M-015, non-secret), lệnh `qa-studio maintenance prune --dry-run|--apply --json` quét thư mục evidence theo layout hiện có `<root>/<project_id>/<run_id>/<case_id>/...`, báo ứng viên cùng `bytes_freed`, xoá đúng ứng viên khi `--apply` (idempotent), không bao giờ xoá run thuộc campaign đang `RUNNING` hay run `PASS` mới nhất mỗi case, chỉ xoá trong evidence root; `VACUUM`/`ANALYZE` là opt-in khi `--apply`. F-103 cũng kiểm chứng index `idx_runs_case_created` trên `execution_runs(case_id, created_at)` đã được v8 land cùng M-029/F-096 (không sửa `migrations.py`).

## Business Intent

Evidence (screenshot, log, a11y snapshot, diff) tích lũy không giới hạn dưới `~/.ai-qa-test-studio/evidence/` theo từng run nên đĩa tăng mãi, trong khi người dùng không có cách an toàn để dọn. F-103 cho operator một lệnh dry-run trước rồi apply sau, mặc định tắt để hành vi cũ không đổi, luôn bảo vệ dữ liệu đang chạy và bằng chứng PASS mới nhất, báo chính xác byte thu hồi, và bảo trì DB (VACUUM/ANALYZE) chỉ khi chủ động bật.

## Flow Summary

- **Main:** operator chạy `qa-studio maintenance prune --dry-run --json` → CLI đọc settings retention (không row ⇒ 0/off) → quét evidence root theo layout `<project>/<run>`, tính tuổi từ `execution_runs.created_at` + bytes → loại run được bảo vệ (campaign `running`, latest `PASS`/case) → in 1 JSON object gồm `mode`, `days`, `max_bundles_per_project`, `candidates`, `deleted: 0`, `bytes_freed`, `skipped`; chạy `--apply --json` → xoá đúng các run dir ứng viên (không chạm ngoài root), dọn phần còn thừa theo `max_bundles_per_project`, báo `deleted`/`bytes_freed` khớp dry-run; nếu truyền cờ opt-in DB thì chạy `VACUUM` rồi `ANALYZE`.
- **Alternate:** hai key vắng mặt hoặc bằng `0` ⇒ no-op hoàn toàn (0 file xoá, exit 0); chỉ đặt `days>0` ⇒ xoá theo tuổi; chỉ đặt `max_bundles_per_project=N>0` ⇒ giữ N run mới nhất mỗi project; chạy `--apply` lần hai ⇒ `deleted=0`; run không có row DB ⇒ `skipped` với `no_run_record` (OD-3).
- **Error:** thiếu cả `--dry-run`/`--apply` hoặc truyền cả hai, subcommand/flag sai ⇒ lỗi usage typed, exit 2, 0 file xoá; settings âm/sai kiểu ⇒ 422 typed, 0 row + 0 audit, CLI không xoá; lỗi IO giữa chừng ⇒ lỗi typed exit 2, không xoá ngoài evidence root, không xoá row DB.

## Acceptance Criteria

- **AC-5 (Must):** Given fixture evidence root có 3 thư mục run cũ hơn 7 ngày và 1 run mới (kèm row DB tương ứng), `storage.retention.days=7`, when chạy `qa-studio maintenance prune --dry-run --json`, then JSON báo `candidates` đúng 3 run cũ kèm `bytes_freed` bằng tổng byte thực và 0 thư mục/file bị xoá (evidence root + DB không đổi); when chạy `qa-studio maintenance prune --apply --json`, then đúng 3 thư mục cũ bị xoá, run mới còn nguyên, `deleted`/`bytes_freed` khớp lần dry-run; chạy lại `--apply` lần nữa ⇒ `deleted=0`. [nguồn: phu-luc-P8 §D F-103(1) "fixture 3 run cũ + 1 run mới → prune xoá 3 giữ 1, báo bytes; chạy lại idempotent"; §C F-103 "xoá run dir cũ, báo bytes, idempotent"]

- **AC-6 (Must):** Given một run cũ hơn ngưỡng thuộc campaign có `campaigns.status='running'` (nối qua `execution_runs.campaign_id`) hoặc là run `PASS` mới nhất của một case theo OD-4, when chạy prune `--apply`, then cả hai không bị xoá (run dir còn nguyên) và nằm trong `skipped` với lý do (`running_campaign` / `latest_pass`); một run `PASS` cũ hơn không phải latest của case vẫn bị xoá theo ngưỡng; run dir không có row DB ⇒ `skipped` với `no_run_record`. [nguồn: phu-luc-P8 §D F-103(1) "run của campaign RUNNING và latest PASS không bị xoá"; module-brief §Purpose "không xoá campaign RUNNING/latest PASS"] [derived: reason code + orphan skip theo OD-3/OD-4]

- **AC-7 (Must):** Given không có settings row cho hai key retention hoặc cả hai bằng `0`, when chạy prune `--dry-run` hoặc `--apply`, then no-op hoàn toàn: `deleted=0`, 0 thư mục/file bị xoá, exit 0 (hành vi y hệt trước F-103); when `storage.retention.days=7` và/hoặc `storage.retention.max_bundles_per_project=N>0`, then prune áp ngưỡng tuổi và/hoặc giữ tối đa N bundle mới nhất mỗi project (run được bảo vệ luôn thắng trần); khi ghi settings âm hoặc sai kiểu, then 422 typed, 0 row + 0 audit, CLI không xoá gì. [nguồn: phu-luc-P8 §D F-103(2) "`storage.retention.days=0` → no-op / 0 file xoá"; §C F-103 "settings default 0=off"; §F "`storage.retention.days` int 0 0=off; `storage.retention.max_bundles_per_project` int 0"]

- **AC-8 (Must):** Given dispatch `qa-studio maintenance ...` trong `app/cli/__init__.py`, when chạy `qa-studio maintenance prune --dry-run --json` hoặc `--apply --json`, then exit 0 và in đúng một JSON object trên stdout gồm `mode`, `days`, `max_bundles_per_project`, `candidates`, `deleted`, `bytes_freed`, `skipped` (không traceback, không log nhiễu); khi thiếu cả hai mode, truyền cả `--dry-run` lẫn `--apply`, hoặc subcommand/flag sai, then lỗi usage typed, exit 2, 0 file bị xoá; khi vắng `--json`, then in bảng tóm tắt người đọc được. [nguồn: module-brief §Purpose "CLI `qa-studio maintenance prune --dry-run/--apply --json`"; §C F-103 "CLI prune --dry-run/--apply --json"] [derived: exit code 2 + JSON keys theo OD-2, khớp convention `app/cli/eval_run.py`/`campaign_run.py`]

- **AC-9 (Must):** Given cờ bảo trì DB opt-in mặc định tắt, when chạy `prune --apply --vacuum` (OD-2), then sau khi xoá evidence chạy `VACUUM` rồi `ANALYZE` trên DB; when không truyền cờ opt-in hoặc đang `--dry-run`, then không chạy `VACUUM`/`ANALYZE` và `--dry-run` không ghi DB (0 câu lệnh ghi/maintenance). [nguồn: module-brief §Purpose "VACUUM/ANALYZE opt-in"; §C F-103 "VACUUM/ANALYZE opt-in"]

- **AC-10 (Must):** Given schema v8 đã land (M-029/F-096, `SCHEMA_VERSION=8`), when mở DB mới hoặc migrate từ v7 bằng `migrate()`, then `PRAGMA index_list('execution_runs')` có index `idx_runs_case_created` trên cột `(case_id, created_at)`; `EXPLAIN QUERY PLAN` cho truy vấn theo `case_id` + `created_at` dùng index đó; khi hoàn tất F-103, `app/storage/migrations.py` không đổi (0 diff; owner M-029/F-096), kiểm chứng bằng `tests/test/test_storage_indexes.py`. [nguồn: phu-luc-P8 §D F-103(3) "index `idx_runs_case_created` tồn tại + EXPLAIN dùng index + không sửa `migrations.py`"; §E schema v8; migrations.py:36,546]

## In Scope

- `app/settings/registry.py`: khai báo `STORAGE_SETTING_KEYS` (`storage.retention.days`, `storage.retention.max_bundles_per_project`: type `int`, default `0`, minimum `0`, non-secret) + merge vào `SHIPPED_SETTING_KEYS` ở `app/api/server.py`; giữ `DEFAULT_SETTING_KEYS = ()`.
- `app/evidence/store.py`: hàm quét/prune run dir evidence trong root theo layout Q-07 hiện có, tính tuổi/bytes, áp tập bảo vệ, chặn symlink/traversal, xoá idempotent, chỉ thao tác dưới evidence root.
- `app/cli/maintenance_run.py` (mới) + dispatch `maintenance` trong `app/cli/__init__.py`: `qa-studio maintenance prune --dry-run|--apply [--json] [--vacuum]`.
- Đọc `execution_runs`/`campaigns` (read-only) để xác định tuổi + run được bảo vệ; không ghi/xoá row DB.
- Test `services/agent-orchestrator/tests/test/test_retention_prune.py` (fixture 3 cũ + 1 mới, protected runs, no-op, idempotent, CLI JSON/exit code) + `test_storage_indexes.py` (verify index v8 + EXPLAIN).

## Out of Scope

- Không sửa `app/storage/migrations.py`, `SCHEMA_VERSION`, không thêm bảng/cột/index/migration (v8 + `idx_runs_case_created` thuộc M-029/F-096 — chỉ verify).
- Không xoá row DB `execution_runs`/`campaigns` hay cascade; không sửa verdict machine/scorecard (M-030).
- Không UI mới, không lịch chạy nền/tự động prune, không chạy `VACUUM`/`ANALYZE` mặc định.
- Không sửa module khác, `docs/intel/**`, `_gates.json`, `_state.md`, `docs/JOURNAL.md`, mã/test ở stage BA; không copy mã `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ / CI maintenance | execute | Chạy `qa-studio maintenance prune`; đọc JSON; `--apply` chỉ khi chủ động |
| EvidenceStore + retention scanner | scan/delete | Chỉ thao tác dưới evidence root; trả candidates/bytes/skipped |
| Settings registry M-015 | validate/audit | Hai key int default 0; 422 khi âm/sai kiểu; audit 1 row/write |
| SQLite `execution_runs`/`campaigns` | read-only | Nguồn xác định tuổi + bảo vệ RUNNING/latest PASS; không bị ghi/xoá |
| DB maintenance (`VACUUM`/`ANALYZE`) | opt-in | Chỉ chạy khi `--apply` + cờ opt-in |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `storage.retention.days` | int ≥ 0, default `0` = off; xoá evidence run cũ hơn N ngày |
| `storage.retention.max_bundles_per_project` | int ≥ 0, default `0` = off; giữ tối đa N run bundle mới nhất mỗi project |
| Evidence root layout | `<root>/<project_id>/<run_id>/<case_id>/<file>` + `manifest.json` (Q-07, không đổi) |
| Run protection | Tập run không bao giờ xoá: campaign `status='running'` và latest `verdict='PASS'`/case (OD-4) |
| Prune report JSON | `mode`, `days`, `max_bundles_per_project`, `candidates`, `deleted`, `bytes_freed`, `skipped[{project_id, run_id, reason}]` (OD-2) |
| `idx_runs_case_created` | Index v8 trên `execution_runs(case_id, created_at)` — chỉ verify (`migrations.py:546`) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-3 | Settings `storage.retention.days` + `storage.retention.max_bundles_per_project` int default `0`, non-secret, qua ladder M-015 + audit 1 row/write; 422 sai kiểu/âm (0 row, 0 audit); `DEFAULT_SETTING_KEYS` giữ `()`; không row/0 ⇒ no-op y hệt hành vi cũ | settings + prune | phu-luc-P8 §F, §D F-103(2), §C F-103 |
| BR-4 | Prune an toàn: không xoá run campaign `status='running'`, không xoá latest PASS mỗi case; chỉ xoá trong evidence root, chặn symlink/traversal; dir không có row DB ⇒ skip `no_run_record`; idempotent; `--dry-run` read-only; không xoá row DB; `VACUUM`/`ANALYZE` chỉ khi opt-in + `--apply` | prune/CLI | phu-luc-P8 §D F-103(1), §C F-103, store.py, module-brief |
| BR-5 | Index `idx_runs_case_created` trên `execution_runs(case_id, created_at)` đã có ở v8 (M-029/F-096); F-103 chỉ kiểm chứng bằng `PRAGMA index_list` + `EXPLAIN QUERY PLAN`, KHÔNG sửa `migrations.py`/`SCHEMA_VERSION` | verify index | phu-luc-P8 §D F-103(3), §E, migrations.py:36,546 |

## Testing Strategy

(populated by qa stage)
