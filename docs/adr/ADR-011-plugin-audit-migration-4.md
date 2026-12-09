# ADR-011 — Bậc migration 4: bảng `plugin_audit` append-only, `SCHEMA_VERSION` 3 → 4

**Status:** Accepted · **Module:** M-014 · **One-way door:** schema · **Covers:** AC-F051-3, AC-F051-4, AC-F051-5

## Context

`app/storage/migrations.py:29` khai `SCHEMA_VERSION = 3`, `_LADDER` ở `:256` có 3 bậc; `migrate()`
`:269-301` chạy mỗi bậc trong một `BEGIN IMMEDIATE` + `PRAGMA user_version` + `COMMIT`, và
`:280-283` từ chối DB mới hơn build. AC-F051-5 khoá đúng hành vi này. AC-F051-4 khoá **tên cột**:
`plugin_id`, `event` ∈ đóng {`loaded`,`rejected`,`override`,`deny`,`restart`,`failed`},
`target`, `decision`, `at`. AC-F051-3: `UPDATE`/`DELETE` phải bị trigger từ chối, `INSERT` vẫn chạy.

## Decision

Thêm `_v4_plugin_audit(conn)`, đăng ký `_LADDER[4]`, bump `SCHEMA_VERSION = 4`. DDL (một tuple
statement ở module level, theo đúng khuôn `_ACCOUNT_DATA_V3`):

```sql
CREATE TABLE plugin_audit (
  seq            INTEGER PRIMARY KEY AUTOINCREMENT,
  event          TEXT NOT NULL CHECK (event IN ('loaded','rejected','override','deny','restart','failed')),
  level          TEXT NOT NULL CHECK (level IN ('builtin','workspace','project')),
  kind           TEXT NOT NULL CHECK (kind IN ('rule','skill','mcp')),
  plugin_id      TEXT NOT NULL,
  plugin_version TEXT,
  target         TEXT NOT NULL,
  decision       TEXT NOT NULL,
  detail_json    TEXT NOT NULL DEFAULT '{}',
  manifest_sha256 TEXT,
  actor          TEXT NOT NULL,
  project_id     TEXT,
  at             TEXT NOT NULL
);
CREATE INDEX idx_plugin_audit_at ON plugin_audit(at, seq);
CREATE INDEX idx_plugin_audit_plugin ON plugin_audit(kind, plugin_id, seq DESC);
CREATE TRIGGER plugin_audit_no_update BEFORE UPDATE ON plugin_audit
BEGIN SELECT RAISE(ABORT, 'plugin_audit is append-only'); END;
CREATE TRIGGER plugin_audit_no_delete BEFORE DELETE ON plugin_audit
BEGIN SELECT RAISE(ABORT, 'plugin_audit is append-only'); END;
```

Không dùng `CREATE TABLE IF NOT EXISTS` (lean spec cấm): bậc chỉ chạy khi `user_version = 3`.
Không dùng `CHECK (json_valid(...))` — tránh phụ thuộc JSON1 ở tầng DDL; writer serialize bằng
`json.dumps(..., sort_keys=True)`.

**rev4 — T-12/MF-04:** `project_id` **không** còn FK và **không** `ON DELETE CASCADE`. Lý do:
audit phải sống lâu hơn project (xoá project là một hành động bình thường, `repository.py:711`
`DELETE FROM projects`), và CASCADE sẽ kéo theo `BEFORE DELETE` trên `plugin_audit` làm chính
`DELETE FROM projects` ABORT — một cái bẫy đúng theo nghĩa "áp lực bỏ trigger". `project_id` là
cột thường, có index, chỉ mang tính truy vấn.

**rev4 — T-11/MF-05:** đường ghi phải **kiểm đủ 2 trigger lúc nạp**:
`SELECT count(*) FROM sqlite_master WHERE type='trigger' AND name IN
('plugin_audit_no_update','plugin_audit_no_delete')` — khác 2 ⇒ một row `failed`
(`decision="audit_triggers_missing"`) và tính năng extension **không nạp** (fail-closed).

**Giới hạn của append-only (hạ mức tuyên bố):** bảo đảm này đúng trong biên *mã sản phẩm và lỗi
vô ý*: M-014 chỉ phát `INSERT`, và SQL trực tiếp chịu `UPDATE`/`DELETE` bị trigger chặn. Một tiến
trình có quyền ghi `studio.db` vẫn `DROP TRIGGER` rồi `DELETE` được — đó là **residual risk**
được ghi (R9 trong design plan), không phải kết luận "không sửa được kể cả bởi mã sản phẩm".

Đường ghi: **chỉ** `Repository.write_tx(fn)` (`app/repository/repository.py:876-891`, đã có sẵn,
0 DDL) ⇒ giữ BR-F051-6 (single-writer queue, F-051 không mở connection ghi riêng).
`audit.append()` fail ⇒ exception lan ra, hành động đang xét **bị từ chối** (AC-F051-4, fail-closed).

Mọi test đọc `migrations.SCHEMA_VERSION`, không literal. `tests/test/test_storage.py` hiện có
thể assert literal 3 — nằm trong Files của WO-migration để sửa thành hằng số.

## Rejected

- **Bảng riêng + connection riêng** — phá BR-F051-6, hai writer trên cùng file WAL.
- **Append-only bằng quy ước code** — AC-F051-3 yêu cầu cả SQL trực tiếp cũng bị chặn ⇒ phải là
  trigger ở tầng DB.
- **`CREATE TABLE IF NOT EXISTS`** — che kịch bản nửa vời và làm bậc không idempotent-theo-bậc.

## Consequences

Rollback: nếu bậc 4 raise, `migrate()` rollback cả DDL lẫn version (`:296-298`), DB giữ v3.
Downgrade không hỗ trợ: build `SCHEMA_VERSION=3` mở DB v4 bị từ chối "newer than this build".
Không có reader cũ của `plugin_audit` ⇒ bậc này là **additive only** (không cần expand/migrate/
contract hai pha).

## Method

Schema ladder over `PRAGMA user_version` (đã có, M-009/F-027) mỗi bậc một transaction; append-only
event log bảo vệ bằng trigger `RAISE(ABORT)` của SQLite.
