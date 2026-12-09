# ADR-012 — Vòng đời MCP server trong Python: 2 server song song, probe, trần restart, không orphan

**Status:** Accepted · **Module:** M-014 · **Covers:** AC-F050-1..5, `docs/MODULE_PLAN.md` §3 dòng 79

## Context

`crates/qa-supervisor/src/lib.rs` đã cung cấp đúng các bảo đảm cần (tree-kill, `stop_all`
idempotent, không orphan) nhưng là **Rust crate — CPython không import được**. Tiền lệ gần nhất
ở phía Python là `McpRunnerClient` (`app/browser/playwright_binding.py:109-159`): spawn lazy,
frame JSON một dòng, `initialize` handshake — nhưng **một** server, không tree-kill, không đếm
restart, và file đó thuộc M-006 (ngoài scope M-014).

## Decision

`app/extensions/mcp/process.py` quản lý `subprocess.Popen` với `start_new_session=True` (POSIX)
/ `CREATE_NEW_PROCESS_GROUP` (win32), `_kill_tree()` dùng đúng kỹ thuật của qa-supervisor
(win32: `taskkill /PID <pid> /T /F`; POSIX: `os.killpg(pgid, SIGTERM)`, sau grace 3 s `SIGKILL`).

Bất biến giữ nguyên (đây là **hợp đồng** của M-005, không đổi):

| Bất biến | Cơ chế |
|---|---|
| stop() idempotent, kill cả cây | `_kill_tree`, gọi lần hai = no-op |
| không orphan khi app đóng | `McpRegistry.__exit__` + `atexit` + `finally` ⇒ `tracked == 0` |
| trần restart | `max_restarts=3`, backoff `500 ms × 2^n`, tổng spawn ≤ 4 |
| vượt trần ⇒ fail-closed | trạng thái `FAILED`, gỡ tool khỏi `list_tools()`, một row `failed` |
| 2 server song song | `MAX_CONCURRENT_SERVERS = 2`; spawn cả hai rồi mới probe — span sống chồng lấn (AC-F050-1) |
| spec thứ 3 | `rejected` reason `over_capacity`, không xếp hàng |

Trạng thái: `STARTING → HEALTHY → (UNHEALTHY → RESTARTING → HEALTHY) | FAILED → STOPPED`.
Probe: `initialize`/`tools/list` trong `health.timeout_ms`, lặp mỗi `health.interval_ms`; probe
timeout **không** ném ra ngoài — chuyển `UNHEALTHY` + một row `restart`.

## Spawn policy (rev4 — T-07/T-08/MF-02)

`mcp.command` là **thực thi mã tuỳ ý**. Vì vậy:

| Quy tắc | Hợp đồng |
|---|---|
| Không auto-start | `load_extensions()` **không bao giờ** spawn. Chỉ `McpRegistry.start(specs, *, enabled: frozenset[str])` spawn, và chỉ khi `server_id` nằm trong `enabled` |
| Opt-in của operator | `enabled` đọc từ `.qa/extensions/enabled-mcp.json` do **người dùng** tạo (`{"schema_version": 1, "enabled": ["MCP-LOCAL-FIXTURE"]}`); loader không bao giờ ghi vào `.qa/`, nên manifest không tự bật được mình. Thiếu tệp ⇒ `enabled = ∅` |
| Khai báo mà không bật | 0 tiến trình con; `loaded` row với `detail={"started": false}` + một dòng `mcp=<n> declared, 0 started (opt-in required)` |
| `enabled` chứa id lạ | `rejected` row, `decision="unknown_server"` |
| `env` | **Chỉ** secret ref; literal ⇒ `ManifestInvalid` reason `env_literal`. Resolve lúc spawn bằng `secrets.resolve_secret` (`secrets.py:112`, fail-closed, không fallback). Dạng nhận: `env://NAME` / `keyring://service/key` của `secrets.parse_secret_ref` (`secrets.py:74`); `env://QA_ORCH_TOKEN` bị `ENV_KEY_DENY` (`ORCH`) từ chối sẵn. `${ENV:NAME}` **không** là một phần hợp đồng (không AC nào trong F-048..F-051 pin nó — `grep ENV: ` trên `_features/` = 0 match); nếu về sau một AC đòi đúng cú pháp đó, nó là sugar 1:1 của `env://NAME` và phải canonicalise **trước** validate, dùng chung resolver, không thêm cơ chế thứ hai |
| Env của con | allowlist tối thiểu `{PATH, SystemRoot, SYSTEMROOT, COMSPEC, PATHEXT, TEMP, TMP, HOME, LANG, LC_ALL}` + các ref đã resolve. **Không** `dict(os.environ)` — khác có chủ ý với tiền lệ `playwright_binding.py:135-141`, nơi con thừa hưởng toàn bộ môi trường cha. Env không bao giờ vào audit/error |
| Clamp | validate đã bound (`max_restarts` 0..3, `backoff_ms` 500..30 000, ngoài khoảng ⇒ `restart_out_of_range`); `process.py` vẫn áp `min(declared, 3)` và `clamp(500, 30_000)` như defence-in-depth với spec dựng tay |
| Kill | snapshot PID trước khi kill; Windows dùng đường dẫn tuyệt đối `%SystemRoot%\System32\taskkill.exe /PID <pid> /T /F`; POSIX `killpg`. Job Object `KILL_ON_JOB_CLOSE` = R10 (deferred, cần `ctypes`) |

**Giới hạn phải nói rõ (T-06/MF-03):** guard fs/network của F-051 là **in-process**. Nó không
cưỡng chế được một tiến trình MCP đã spawn — con chạy bằng quyền OS của operator và có thể chạm
mọi file/host mà operator chạm được. Vì thế một `mcp` plugin được coi là **mã cục bộ do operator
tin cậy**, và biện pháp thật là opt-in + env tối thiểu ở trên, không phải scope khai báo. Đây là
residual risk R8, không phải một kiểm soát.

## Rejected

- **Spawn qua binary qa-supervisor** — không có stdio passthrough; server thành tiến trình cháu,
  ta không nói JSON-RPC được.
- **Mở rộng `McpRunnerClient`** — sửa file M-006 ngoài scope M-014 và trộn hai vòng đời khác nhau
  (runner test vs extension server).
- **`subprocess` không process-group** — `terminate()` không giết cháu ⇒ orphan, phá AC-F050-4.

## Consequences

**Risk đã biết:** hai implementation (Rust + Python) của cùng bất biến có thể lệch. Giảm thiểu:
bảng bất biến ở trên là nguồn chung, test `test_ext_mcp_registry.py::test_stop_leaves_no_live_pid_and_clean_restart`
là oracle theo PID thật. Khi M-005 expose một helper gọi được từ Python, `process.py` là chỗ duy
nhất phải đổi.

## Method

Erlang/OTP restart-intensity (trần restart + backoff lũy thừa); kill toàn cây tiến trình theo
§7.2 "Treo tiến trình con / Process mồ côi".
