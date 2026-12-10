# ADR-002 — SQLite WAL + FTS5 là kho dữ liệu duy nhất, tiến hoá schema bằng `user_version`

**Status:** Accepted
**Date:** 2026-12-10 (ghi nhận tệp); quyết định có hiệu lực từ đặc tả v2.0.0 §4.1, landed ở M-002 (base) và M-009/F-027 (ladder)
**Deciders:** project lead (§4.1, §13 Q-04 *single local user*)
**Scope:** `services/agent-orchestrator/app/storage/{db.py,migrations.py}`, `app/repository/{repository.py,fts.py}`, mọi thứ persist.

## Context

Sản phẩm chạy trên máy một QA operator, không có hạ tầng server (Q-04). Dữ liệu gồm project, tài
liệu nguồn + chunk để tìm kiếm, story, test case, execution run, campaign, account lease, plugin
audit. Yêu cầu: đọc trong lúc ghi (UI poll trong khi agent ghi), tìm kiếm toàn văn tiếng Việt có
dấu, và nâng cấp schema trên database đã có dữ liệu thật mà không mất dữ liệu.

## Decision

1. **Một tệp SQLite duy nhất** (`QA_DB_PATH` hoặc `~/.ai-qa-test-studio/studio.db`); không daemon,
   không service ngoài. `:memory:` chỉ dành cho test.
2. **Bốn PRAGMA áp trên *mọi* lần connect**, không chỉ lần đầu: `journal_mode=WAL`,
   `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000` (`db.py:11-16`, `:118-133`).
   WAL cho phép reader chạy song song với writer — nền tảng của ADR-005.
3. **DDL idempotent** (`CREATE TABLE IF NOT EXISTS`) chép từ §4.1:155-257 (`db.py:18-45`), để một
   database mới và một database cũ hội tụ cùng shape.
4. **FTS5 là chỉ mục tìm kiếm**, không phải bản sao dữ liệu: bảng ảo `document_chunks_fts`
   (`chunk_id`, `project_id` UNINDEXED) với `tokenize = 'unicode61 remove_diacritics 2'`
   (`db.py:35-37`). Khoảng trắng quanh `=` là load-bearing (AC-8) — sai nó thì tokenizer im lặng
   rơi về mặc định và tìm tiếng Việt mất dấu. Truy vấn dùng `MATCH` + xếp hạng `bm25`, giới hạn
   theo project (`repository.py:288-290`).
5. **Tiến hoá schema bằng ladder `PRAGMA user_version`** (`migrations.py:1-29`): v0→v1 `task_steps`,
   v1→v2 sáu bảng SiteModel, v2→v3 account lease, v3→v4 campaign + cột `execution_runs`, v4→v5
   `plugin_audit`. Mỗi bước là **một transaction tường minh** `BEGIN IMMEDIATE` … DDL …
   `PRAGMA user_version` … `COMMIT`, vì sqlite3 của CPython autocommit DDL: nếu để implicit, một cú
   crash giữa bước sẽ để lại bảng nửa vời ở version cũ (defect M-009-F027-01).
6. **`migrate` idempotent và additive**; chạy ở head thì không làm gì.
7. **Bảo trì FTS5 tách khỏi đường ghi**: `rebuild`/`optimize` là tác vụ tường minh
   (`fts.py:1-30`), không bao giờ nằm trong một op ghi đã xếp hàng.

## Consequences

- Không cần cài đặt gì để chạy; backup = copy một tệp (kèm `-wal`/`-shm` khi đang chạy).
- Reader không bị block bởi writer; đây là lý do ADR-005 chỉ xếp hàng **ghi**.
- Tìm kiếm tiếng Việt hoạt động ở mức chunk nhờ `remove_diacritics 2`; xếp hạng là BM25 thuần văn
  bản, không có vector search.
- **Cái giá:** SQLite chỉ có một writer thật ⇒ phải có kỷ luật single-writer (ADR-005). Mọi thay
  đổi schema phải viết thành một bước ladder mới, không được sửa bước cũ. `rebuild` là O(kích thước
  index) và phải chạy ngoài đường nóng.
- Không hỗ trợ nhiều process cùng ghi một tệp; đa người dùng nằm ngoài phạm vi sản phẩm (Q-04).

## Alternatives rejected

- **Postgres/MySQL nhúng:** cần daemon, cài đặt, port, quyền — trái ràng buộc "cài xong là chạy" trên
  máy người dùng.
- **Tệp JSON/thư mục tài liệu:** không có truy vấn, không có xếp hạng, không có transaction; hỏng
  một tệp là hỏng toàn bộ trạng thái.
- **Vector DB riêng:** thêm một store thứ hai phải đồng bộ; chưa có yêu cầu nào vượt BM25.

## Sources

- `docs/MASTER_SPECIFICATION.md` §4.1 (PRAGMA + DDL + FTS5), §13 (single local user, single-writer).
- `services/agent-orchestrator/app/storage/db.py:10-45, 118-133`; `migrations.py:1-29`;
  `app/repository/fts.py:1-30`; `app/repository/repository.py:155-162, 288-290`.
- ADR-005 (ai được ghi), ADR-006 (dữ liệu nhạy cảm không vào log/FTS).
- `docs/JOURNAL.md` — defect M-009-F027-01 (transaction tường minh cho DDL).

## Ghi chú biên soạn

Không có bản gốc ADR-002 trên đĩa trước 2026-12-10. Tệp dựng lại từ §4.1 và code đang chạy;
không đưa ra quyết định mới. Đổi engine, bỏ WAL, hoặc đổi tokenizer cần một ADR kế tiếp.
