---
id: F-043
name: "Account Lease"
slug: account-lease
module-id: M-012
status: proposed
classification: local
priority: medium
created: "2026-12-08T12:05:35Z"
last-updated: "2026-12-09T08:20:00Z"
locked-fields: []
version: 2
consumed_by_modules: ["M-013"]
source-paths:
  - services/agent-orchestrator/app/data/lease.py
  - services/agent-orchestrator/app/repository/lease_repository.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_account_lease.py
---

# Feature: Account Lease

## Description

Bảng `account_leases` (migration 3) cấp quyền dùng **độc quyền** một account cho một
holder (worker/run) trong một TTL, để hàng chục tiến trình chạy song song chia nhau một pool
account dùng chung mà không bao giờ đăng nhập cùng một account. `acquire` là một write có điều
kiện chạy trong transaction `BEGIN IMMEDIATE` của single-writer (`Repository` +
`SingleWriterQueue`), và bảng có partial unique index "một lease sống trên mỗi `account_id`", nên
tính độc quyền là ràng buộc của DB chứ không phải của code gọi. Trạng thái lease:
`FREE → LEASED → RELEASED | EXPIRED | REVOKED`. Lease sống được gia hạn bằng heartbeat; hết TTL
hoặc holder chết (mất heartbeat quá grace) thì lease bị thu hồi và account trở lại pool — việc
thu hồi xảy ra ngay trong transaction `acquire` kế tiếp, nên không cần tiến trình dọn riêng để
account không bị treo. Feature này cũng sở hữu cổng migration 3 của cả module (AC-18), vì
`account_leases` là bảng có ràng buộc chặt nhất.

## Business Intent

Cam kết của P3 là "20 worker song song không cấp trùng lease" và "crash thu hồi lease". Không có
lease, hai test song song dùng cùng account sẽ đăng nhập chồng lên nhau, dữ liệu của test này bị
test kia xoá, và kết quả trở thành flaky không thể điều tra. Lease biến một tài nguyên hữu hạn
(pool account) thành tài nguyên cấp phát được, có chủ, có hạn và thu hồi được — đó là điều kiện
kỹ thuật để độ song song 20 worker là an toàn thay vì may rủi.

## Flow Summary

**Luồng chính.** Worker gọi `acquire(pool, holder_id, ttl)` → trong transaction: thu hồi các lease
`LEASED` đã quá `expires_at` → chọn account `FREE` (hoặc account vừa được thu hồi) → insert lease
`LEASED` với `expires_at` → trả `Lease(lease_id, account_id, secret_ref, expires_at)`. Worker
heartbeat định kỳ để gia hạn và `release` khi xong; `release` đưa lease về `RELEASED` và account
về pool.

**Luồng rẽ nhánh.** Hết account khả dụng → chờ có giới hạn (`wait_ms`) rồi trả
`NoLeaseAvailableError`; không bao giờ trả một account đang có lease sống. Heartbeat tới trước
`expires_at` → gia hạn thêm một TTL, account không bị acquire khác lấy.

**Luồng lỗi.** Holder khác gọi `release`/`renew` → `NotLeaseHolderError`, trạng thái không đổi.
Holder đã mất lease (TTL/crash) gọi `renew`/`release` → `LeaseLostError`. Account bị `REVOKED`
bởi operator → lease kết thúc ngay, worker nhận `LeaseLostError` ở heartbeat kế tiếp.

## Acceptance Criteria

- AC-13 (Must): Given 20 worker gọi `acquire` đồng thời trên pool N ≥ 20 account, when chạy
  đồng thời, then không tồn tại thời điểm nào hai lease `LEASED` trỏ cùng `account_id`; số lease
  cấp thành công bằng số `account_id` phân biệt được cấp, và tổng số cặp trùng = 0.
  (nguồn: PLAN §2 P3 F-043 — "20 worker song song không cấp trùng")
- AC-14 (Must): Given pool 5 account và 20 worker, when 20 `acquire` đồng thời, then đúng 5
  acquire thành công, 15 nhận `NoLeaseAvailableError` sau `wait_ms` hữu hạn, và không worker nào
  nhận account đang được giữ. [derived: cạnh capacity/exhaustion của AC-13]
- AC-15 (Must): Given một lease có `expires_at` đã qua và không được heartbeat, when worker khác
  `acquire`, then lease cũ chuyển `EXPIRED` trong cùng transaction và account được cấp cho
  holder mới; holder cũ gọi `renew`/`release` nhận `LeaseLostError`.
  (nguồn: PLAN §2 P3 F-043 — "TTL thu hồi"; negative control "lease hết hạn bị thu hồi")
- AC-16 (Must): Given worker giữ lease rồi chết (không `release`, không heartbeat), when grace
  (2 × heartbeat interval) trôi qua, then lease bị thu hồi như AC-15 và account cấp lại được;
  đo bằng holder giả lập dừng heartbeat giữa run.
  (nguồn: PLAN §2 P3 F-043 — "crash thu hồi"; "Điều kiện ra: crash thu hồi lease")
- AC-17 (Must): Given một lease đang `LEASED`, when chính holder `release` hai lần, then lần hai
  trả `already_released` và không mở khoá account lần nữa; khi holder khác gọi
  `release`/`renew`, then `NotLeaseHolderError` và lease giữ nguyên trạng thái.
  [derived: idempotency + cạnh authorization của AC-13]
- AC-18 (Must): Given một DB đang ở `user_version = 2`, when `migrate()` chạy, then
  `user_version = 3`, bốn bảng `personas`/`accounts`/`account_leases`/`datasets` tồn tại, mỗi
  bước chạy trong một transaction riêng và **không** dùng `CREATE TABLE IF NOT EXISTS`; chạy
  `migrate()` lần hai là no-op; DB `user_version = 1` đi qua từng bước ladder tới 3; DB mới hơn
  build bị từ chối.
  (nguồn: PLAN §2 P3 — "Migration 3 (`personas/accounts/account_leases/datasets`) đi qua ladder
  `PRAGMA user_version`, không dùng `CREATE TABLE IF NOT EXISTS` (S-1/R-6 của M-003)")

## In Scope

- Bảng `account_leases` + partial unique index "một lease sống / `account_id`" (migration 3).
- `acquire`/`renew` (heartbeat)/`release`/`revoke` trong `app/data/lease.py`, write qua
  `Repository` single-writer; thu hồi lazy trong transaction `acquire`.
- Bảng `accounts` (migration 3): pool account, `secret_ref`, `status`
  (`ACTIVE|LOCKED|DISABLED|RETIRED`), `environment`.
- Bước ladder `_v3_account_data` + `SCHEMA_VERSION = 3` (cổng migration của module).

## Out of Scope

- Cấp/thu hồi account ở hệ thống dưới test (tạo user thật) — thuộc provider `api_seed` (F-042).
- Lưu giá trị credential — F-044 (`account_leases` chỉ giữ `secret_ref`).
- Chọn account theo persona cho case — F-041 (`persona_ref` → `account_id` do bước chạy quyết).
- Retry/backoff tầng runner, huỷ run — M-013.
- Màn hình xem pool/lease — M-007.
- Tiến trình reaper chạy nền độc lập: module chỉ cần thu hồi lazy + tuỳ chọn sweep; không thêm daemon.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| worker (holder) | write | `acquire`, `renew`, `release` **chỉ** lease mang `holder_id` của mình |
| operator | owner | `revoke` bất kỳ lease, đổi `accounts.status` |
| QA/CI | write | Chạy 20 worker song song bằng harness; không có đặc quyền vượt holder rule |

## Entities

```yaml
accounts:            # migration 3
  account_id: TEXT PRIMARY KEY
  persona_ref: TEXT            # trỏ personas.persona_key
  environment: TEXT NOT NULL
  secret_ref: TEXT NOT NULL    # chỉ tham chiếu, không giá trị thô
  status: ACTIVE | LOCKED | DISABLED | RETIRED
account_leases:      # migration 3
  lease_id: TEXT PRIMARY KEY
  account_id: TEXT NOT NULL REFERENCES accounts(account_id)
  holder_id: TEXT NOT NULL     # worker/run
  status: LEASED | RELEASED | EXPIRED | REVOKED
  acquired_at, expires_at, released_at, heartbeat_at: TEXT
  lease_ttl_s: INTEGER NOT NULL
  # UNIQUE INDEX one_live_lease ON account_leases(account_id)
  #   WHERE status = 'LEASED'   -- ràng buộc độc quyền ở tầng DB
state machine (account_leases.status): FREE → LEASED → RELEASED | EXPIRED | REVOKED
Lease (giá trị trả về): lease_id, account_id, secret_ref, expires_at, status
```

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F043-1 | Mỗi `account_id` có tối đa một lease `LEASED`; ràng buộc bằng partial unique index, không bằng kiểm tra trong code gọi | `account_leases` | PLAN §2 P3 F-043 "không cấp trùng" |
| BR-F043-2 | `acquire` và việc thu hồi lease hết hạn nằm trong CÙNG một transaction `BEGIN IMMEDIATE` của single-writer | `lease.py` + `Repository` | derived: AC-13/AC-15 |
| BR-F043-3 | Lease quá `expires_at` mà không heartbeat là `EXPIRED`, không hồi sinh; heartbeat trong hạn mới gia hạn | `lease.py` | PLAN §2 P3 F-043 "TTL thu hồi" |
| BR-F043-4 | Chỉ holder mới được `renew`/`release` lease của mình; lệnh lặp lại không làm thay đổi trạng thái thêm | `lease.py` | derived: AC-17 |
| BR-F043-5 | Migration 3 đi qua ladder `PRAGMA user_version`, một bước = một transaction; không `CREATE TABLE IF NOT EXISTS` | `migrations.py` | PLAN §2 P3 + M-003 S-1/R-6 |

## Testing Strategy

QA wave 1 sở hữu tên test và oracle; cổng được đặt sẵn trong route record:
`python -m pytest services/agent-orchestrator/tests/test/test_account_lease.py -q`.
Negative control: (a) bỏ partial unique index → AC-13 phải đỏ dưới 20 worker; (b) đặt
`expires_at` về quá khứ → AC-15 đỏ nếu lease vẫn `LEASED`; (c) holder giả lập dừng heartbeat →
AC-16 đỏ nếu account không cấp lại được; (d) thêm `CREATE TABLE IF NOT EXISTS` vào bước v3 →
AC-18 đỏ.
