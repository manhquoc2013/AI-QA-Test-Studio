# ADR-005 — Single Writer Queue ở tầng repository; backup FTS5 tách khỏi đường ghi

**Status:** Accepted
**Date:** 2026-12-10 (ghi nhận tệp); quyết định có hiệu lực từ đặc tả v2.0.0 §13, landed ở M-002/F-005
**Deciders:** project lead (§13: *"Single Writer Queue ở tầng repository + tách FTS5 rebuild/optimize khỏi luồng ghi batch"*)
**Scope:** `app/repository/queue.py`, `app/repository/repository.py`, `app/repository/fts.py`, extension audit writer, mọi caller ghi.

## Context

ADR-002 chọn SQLite WAL: nhiều reader, **một** writer. Nếu nhiều thread (agent stream, WebSocket
handler, campaign runner, extension audit, FTS maintenance) cùng `INSERT`/`UPDATE`, kết quả là
`SQLITE_BUSY` ngẫu nhiên, thứ tự ghi không xác định cho batch, và những lỗi không tái lập được —
loại lỗi đắt nhất khi phải giải thích "vì sao lần chạy này khác lần trước". Một `rebuild` FTS5 chen
vào giữa một batch thì biến một thao tác O(n) thành độ trễ của cả batch.

## Decision

1. **Mọi thao tác ghi đi qua một thread duy nhất.** `SingleWriterQueue` là một FIFO actor: một
   worker thread tên `storage-single-writer`, mỗi op chạy trọn vẹn rồi trả kết quả cho caller qua
   `Future`; lỗi của op được đẩy vào chính `Future` của nó, worker **tiếp tục phục vụ** op sau
   (cách ly lỗi, AC-5) — không retry (`queue.py:1-63`).
2. **Reader không bao giờ bị xếp hàng.** WAL cho phép đọc song song; `Repository` khai báo rõ điều
   này (`repository.py:155-156`). Chỉ ghi mới vào queue.
3. **Repository là cửa ghi duy nhất.** `Repository` giữ một `SingleWriterQueue` (mặc định tự tạo,
   có thể inject cho test — `repository.py:158-162`); module ngoài không mở transaction riêng trên
   cùng connection.
4. **Writer phụ phải đi nhờ cùng queue.** `PluginAuditWriter` ghi `plugin_audit` *qua* writer của
   repository; gọi từ chính writer thread thì bị chặn bằng `AuditWriterReentered` (deadlock guard,
   `extensions/audit.py:53-55, 88-90`).
5. **FTS5 rebuild/optimize không nằm trong op ghi.** Chúng là tác vụ bảo trì tường minh trên
   connection caller truyền vào (`fts.py:1-3, 15-30`), chạy ngoài cửa sổ ghi batch.
6. **Connection mở với `check_same_thread=False`** (`db.py:121`) vì chủ sở hữu ghi là writer thread,
   không phải thread tạo connection — bất biến "một writer" thay cho bất biến "một thread".

## Consequences

- Không còn `SQLITE_BUSY` do tranh chấp nội bộ; thứ tự ghi của một batch là thứ tự submit, nên replay
  và test là tất định.
- Ghi là điểm nghẽn có chủ đích: một op chậm (batch lớn, migration) chặn mọi op ghi sau nó. Với một
  người dùng cục bộ (Q-04) đây là đánh đổi đúng; nếu cần throughput, tăng batch size chứ không thêm
  writer thread.
- `submit()` trả **kết quả** của op, không trả `Future` (khác design-plan:23) vì oracle nghiệm thu
  thu `future.result()` từ pool bọc ngoài; hình dạng trả về khác nhưng quyền sở hữu thực thi vẫn ở
  actor thread (`queue.py:30-44`).
- Không retry: caller chịu trách nhiệm quyết định thử lại; lỗi không bị nuốt.
- Bất biến dễ vỡ theo một cách cụ thể: **hai** `Repository` trên cùng một tệp DB là hai queue, tức
  là hai writer — cấm. Test mở `:memory:` song song là ngoại lệ hợp lệ vì mỗi cái một DB riêng.

## Alternatives rejected

- **Khoá bằng `BEGIN IMMEDIATE` + retry backoff ở từng caller:** mỗi nơi phải nhớ, và retry biến lỗi
  logic thành lỗi thời gian.
- **Một connection mỗi thread:** nhiều writer thật, đúng thứ mà ADR-002 không cho phép.
- **Đẩy FTS5 rebuild vào queue:** một thao tác bảo trì sẽ chặn đường ghi nghiệp vụ.

## Sources

- `docs/MASTER_SPECIFICATION.md` §13 (single-writer queue + FTS5 maintenance tách luồng).
- `services/agent-orchestrator/app/repository/queue.py:1-63`;
  `app/repository/repository.py:155-162, 218-222`; `app/repository/fts.py:1-30`;
  `app/storage/db.py:118-133`; `app/extensions/audit.py:53-55, 88-90`.
- ADR-002 (engine + WAL), ADR-011 (plugin audit là append-only, đi qua cùng writer).

## Ghi chú biên soạn

Không có bản gốc ADR-005 trước 2026-12-10. Tệp dựng lại từ §13 và code đang chạy; không có quyết
định mới. Thêm writer thứ hai, hoặc chuyển sang DB đa writer, bắt buộc một ADR kế tiếp.
