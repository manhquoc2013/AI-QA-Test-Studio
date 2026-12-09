# ADR-010 — Scope quyền fs/network: canonicalise rồi so containment, host so chính xác

**Status:** Accepted · **Module:** M-014 · **Covers:** AC-F051-1, AC-F051-2, BR-F051-2

## Context

AC-F051-1: `fs.write` khai `<project>/tests`, ghi `<project>/src/x.py` hoặc đường dẫn `../`/
symlink trỏ ra ngoài ⇒ từ chối, hash file đích trước = sau, đúng một audit row `deny`.
BR-F051-2 cấm so khớp chuỗi thô (bẫy tiền tố giả `/tests-evil`). AC-F051-2: chỉ host trong
allowlist mới được mở socket.

## Decision

Manifest khai **scope là tiền tố thư mục**, không phải glob:

```json
"permissions": {"fs": {"read": ["lib"], "write": ["tests", "evidence"]},
                "network": {"hosts": ["api.internal:443", "*.example.com:8443"]}}
```

`permissions.normalise_path(root: Path, rel: str) -> Path | Deny`:

1. `target = (root / rel)`; nếu target tồn tại ⇒ `target.resolve(strict=True)`, ngược lại
   `target.parent.resolve(strict=True) / target.name` (ghi file mới vẫn phải kiểm thư mục cha).
2. **Khớp từng entry scope khai báo, theo component** (MF-01/T-03): lấy `rel_parts` của đường dẫn
   project-relative sau `resolve()` + `os.path.normcase`, rồi với **mỗi** entry trong `fs.read` /
   `fs.write` (đúng mode) so `rel_parts[:len(entry_parts)] == entry_parts`. Đây là component
   equality, nên scope `tests` **không** khớp `tests-evil`, và `<project>/src/x.py` bị `Deny` khi
   scope chỉ có `tests`. Entry tuyệt đối hoặc chứa `..` ⇒ `ManifestInvalid` reason
   `absolute_scope` ở C1 (không bao giờ tới guard).
3. **Biên phụ (defence in depth)**: `target.is_relative_to(project.workspace_path)` đã resolve —
   chặn symlink/mount trỏ ra ngoài, không phải phép kiểm chính.
4. Symlink: `resolve` đi theo symlink thật; đích ngoài root ⇒ `Deny("symlink_escape")`.
5. Windows: so theo `os.path.normcase` để không phân biệt hoa/thường; `..` còn lại sau resolve ⇒
   `Deny("path_escape")`.
6. TOCTOU (T-04): guard trả **file descriptor** đã mở bằng `os.open(target, O_NOFOLLOW | …)` để
   caller ghi trên đúng inode đã kiểm; nếu caller cần `Path`, guard re-verify realpath trên fd
   trước khi trả. Link swap giữa bước 1 và bước mở ⇒ `Deny`, 0 byte ghi.

`permissions.check_net(host: str, port: int)` — chuẩn hoá `host = host.strip().lower().rstrip(".")`,
chỉ chấp nhận nhãn **LDH** (`^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$`),
từ chối mọi ký tự < 0x21 cùng `:` `/` `[` `]` (nên dạng `user:pass@host`, IPv6 literal và
`host\r\nX:1` bị chặn, T-05), từ chối host non-ASCII (không IDNA); `port` phải `1..65535` (mặc định
443). So khớp **exact** trên `(host, port)`; `*.example.com` khớp đúng **một** nhãn trái và không
khớp apex `example.com`. Client HTTP của extension gọi lại `check_net` trên **mỗi hop redirect**
(`max_redirects ≤ 3`), không chỉ URL đầu.

Vi phạm ⇒ `PermissionDenied(plugin_id, kind="fs:write"|"net", target)`, **đúng một** audit row
`event="deny"`, `target=<path tuyệt đối đã chuẩn hoá hoặc host:port>`,
`decision="fs:read"|"fs:write"|"net"`. Guard chạy **trước** mọi syscall: kiểm xong mới mở file
hoặc mở socket, nên "hash trước = hash sau" là hệ quả cấu trúc, không phải best-effort.

## Rejected

- **Kiểm containment trong project root làm phép kiểm duy nhất** — đúng cái sai của bản rev3
  (MF-01/T-03): nó không đọc entry scope, nên `fs.write:["tests"]` vẫn ghi được `<project>/src/x.py`.
- **So khớp chuỗi/`startswith` thô** — BR-F051-2 cấm; `/tests-evil` lọt.
- **Glob (`**`)** — `fnmatch` và `PurePath.match` khác ngữ nghĩa giữa 3.12 và 3.13; một dialect
  tự định nghĩa là bề mặt lỗi không cần thiết.
- **`socket` monkey-patch toàn cục** — ảnh hưởng process khác; guard là điểm gọi tường minh ở
  client MCP/HTTP của extension.

## Consequences

Scope hẹp hơn glob nhưng kiểm chứng được; ba sample plugin và test fixture đều biểu diễn được.
Guard là API duy nhất extension dùng để chạm fs/network; reviewer kiểm "không có `open()`/
`socket` trực tiếp" trong `app/extensions/**`.

## Method

OWASP Path Traversal defence: canonicalise (`realpath`/`resolve`) rồi kiểm containment theo
component. Host: RFC 9110 §7.2 (host, port) sau chuẩn hoá; wildcard một nhãn trái theo RFC 6125
§6.4.3.
