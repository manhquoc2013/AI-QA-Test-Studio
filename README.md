# AI-QA-Test-Studio

Nền tảng kiểm thử tự động do AI điều khiển, chạy cục bộ trên máy người dùng: khám phá ứng dụng
web → sinh ca kiểm thử (Gherkin, JSON, pytest + Playwright, httpx) → thực thi qua MCP runner →
thu bằng chứng kiểm chứng được. Ba tầng: Rust (MCP server + supervisor), Python (FastAPI agent
orchestrator) và React + TypeScript (shell desktop 3 cột).

Toàn bộ dữ liệu nằm trên máy: SQLite (WAL + FTS5) tại `~/.ai-qa-test-studio/`, bằng chứng tại
`~/.ai-qa-test-studio/evidence/`, dịch vụ HTTP chỉ bind loopback.

## Trạng thái

| Mốc | Nội dung | Nguồn chứng cứ |
|---|---|---|
| v1.0.0 | M-001..M-007 (F-001..F-025) — nền tảng, storage, ingestion, agent runtime, MCP, browser, desktop shell | `docs/releases/v1.0.0.md` |
| P0–P5 | M-009..M-014 — runtime platform, page analysis, artifact generation, account & test data, execution & healing, extension platform (M-008 chưa đăng ký — xem ghi chú dưới) | `docs/JOURNAL.md` |
| Projection `ai-kit` | 13 module đã đăng ký, tất cả `verified`; 53 feature `verified` | `scripts/rebuild-projection.ps1` |

M-008 (Campaign & Verdict) đã có code trong `app/campaigns/` nhưng **chưa** có thư mục module
trong `docs/modules/`, nên không nằm trong projection.

## Kiến trúc

```mermaid
flowchart LR
  UI["apps/desktop-ui<br/>React + TS, 3 cột"]
  ORCH["services/agent-orchestrator<br/>FastAPI + WS, SQLite WAL/FTS5"]
  RUN["crates/qa-runner-mcp<br/>run_tests, collect_evidence"]
  WS["crates/qa-workspace-mcp<br/>filesystem + diff"]
  SUP["crates/qa-supervisor<br/>vòng đời tiến trình con"]
  UI -- "HTTP/WS :8765 (QA_ORCH_TOKEN)" --> ORCH
  ORCH -- "JSON-RPC 2.0 / stdio" --> RUN
  ORCH -- "JSON-RPC 2.0 / stdio" --> WS
  ORCH --> SUP
```

Ràng buộc kiến trúc có hiệu lực (xem `docs/MASTER_SPECIFICATION.md` và `docs/adr/`):

- `crates/qa-runner-mcp`, `qa-workspace-mcp`, `qa-supervisor` là **std-only** — không crate ngoài.
  Hai MCP server dùng chung hợp đồng ở `crates/qa-core-py` (`contracts/ipc.schema.json`, 7 tool).
- Không dùng AutoGen (D-02): agent runtime là `AgentRuntime` nội bộ, gọi model qua adapter
  OpenAI-compatible.
- `SecretMasker` chạy **trước mọi** lời gọi LLM (ADR-006, zero-leak outbound).
- DOM rút gọn bằng Accessibility Tree, không đưa HTML thô vào prompt (ADR-003).
- SQLite ở WAL, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000`; schema đi theo
  ladder `PRAGMA user_version`, mỗi bước một transaction.
- `scripts/check_layers.py` cưỡng chế luật import chéo tầng; CI chạy nó như một cổng.

## Bố cục

```text
apps/desktop-ui/            React + TS shell 3 cột (Test Explorer · Workspace tabs · Agent Stream)
crates/qa-core-py/          lib hợp đồng dùng chung (std-only) + ipc.schema.json
crates/qa-runner-mcp/       MCP server: thực thi test, thu bằng chứng
crates/qa-workspace-mcp/    MCP server: filesystem giới hạn trong root, diff
crates/qa-supervisor/       supervisor tiến trình con: timeout bắt buộc, kill cả cây
services/agent-orchestrator/app/
  api/ agents/ browser/ campaigns/ data/ evidence/ explorer/ extensions/
  generator/ ingestion/ llm/ repository/ schemas/ security/ storage/
services/agent-orchestrator/tests/   pytest (unit + acceptance)
scripts/                    check_layers.py · fetch-knowledges.ps1 · rebuild-projection.ps1
docs/                       đặc tả, kế hoạch module, ADR, SDLC state, JOURNAL, release notes
test/acceptance/            acceptance map cấp repo
```

## Yêu cầu

| Thành phần | Tối thiểu | Đã đo trong sandbox này |
|---|---|---|
| Python | 3.12 | 3.12.3 |
| Rust (cargo/rustc) | stable, edition 2021 | 1.96.0 |
| Node / npm | Node 20 / npm 10 | Node 24.16.0 / npm 11.13.0 |
| ruff (lint Python) | 0.17 | 0.17.6 |

Trên Windows gọi `python` (sandbox này không có `python3`). Mọi lệnh dưới đây chạy từ thư mục gốc
repo trừ khi ghi rõ `cd`.

## Cài đặt

**1. Service Python**

```powershell
python -m pip install -e "services/agent-orchestrator[dev]"
python -m pip install ruff                      # [dev] không kéo ruff
```

**2. Rust**

Toolchain stable (edition 2021). Kiểm tra bằng `cargo --version`. Không cần cài crate thủ công:
`cargo build`/`cargo test` tự tải dependency — các crate trong repo hiện zero external dependency.

**3. Desktop UI**

```powershell
npm ci --prefix apps/desktop-ui
```

Cần mạng cho `npm ci`. Không có bước build (xem **Build**).

## Chạy

**Orchestrator (dịch vụ chính).** Từ `services/agent-orchestrator`:

```powershell
cd services/agent-orchestrator
$env:QA_ORCH_TOKEN = -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 40 | ForEach-Object {[char]$_})
python -m app.api.server
```

Process **từ chối khởi động nếu thiếu `QA_ORCH_TOKEN`** (exit 2) — launcher sinh token mỗi lần chạy
rồi truyền qua environment; đây là biện pháp chống chiếm cổng (TM-1), không phải tuỳ chọn. Dịch vụ
chỉ bind `127.0.0.1`.

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `QA_ORCH_TOKEN` | — (bắt buộc) | token mỗi lần chạy; client gửi ở frame WS đầu tiên `{"token": …}` (hoặc `?token=` cho AC-5) |
| `QA_ORCH_PORT` | `8765` | cổng HTTP/WS |
| `QA_ORCH_ORIGINS` | — | origin bổ sung được phép, ngoài `ALLOWED_ORIGINS` |
| `QA_DB_PATH` | `~/.ai-qa-test-studio/studio.db` | tệp SQLite |
| `QA_EXTENSIONS_ROOT` | `<app-data>/extensions` | cây extension |

Hai route: `GET /healthz` (200 + JSON, kiểm tra sống) và `WS /ws` (một socket mỗi cửa sổ UI,
handshake `Origin` → accept → token → subscribe). Kiểm tra nhanh:

```powershell
curl.exe http://127.0.0.1:8765/healthz
```

**MCP servers.** Trong luồng bình thường không chạy tay: orchestrator spawn `qa-runner-mcp` /
`qa-workspace-mcp` như tiến trình con, nói JSON-RPC 2.0 trên stdio (mỗi frame một dòng JSON), truyền
`QA_WORKSPACE_ROOT` và `AI_QA_EVIDENCE_ROOT`; server không nhận tham số CLI và thoát khi stdin EOF
(`crates/qa-runner-mcp/src/main.rs:78-102`). Phải build trước (mục **Build**) — `McpRunnerClient`
nhận đường dẫn binary lúc khởi tạo.

**UI.** `npm run tauri dev --prefix apps/desktop-ui` mở cửa sổ thật; xem **Build** cho bản đóng gói.
Ở chế độ dev, shell tự chạy orchestrator từ checkout (mục **Desktop app** bên dưới), nên không phải
bật service bằng tay.

## Build

| Thành phần | Lệnh | Sản phẩm |
|---|---|---|
| MCP runner | `cargo build -p qa-runner-mcp --release` | `target/release/qa-runner-mcp(.exe)` |
| MCP workspace | `cargo build -p qa-workspace-mcp --release` | `target/release/qa-workspace-mcp(.exe)` |
| Cả workspace | `cargo build --workspace --release` | hai binary trên; `qa-core-py`, `qa-supervisor` chỉ là lib |
| Python service | `python -m pip install -e "services/agent-orchestrator"` | cài editable bằng setuptools (không bundle) |
| Desktop UI | `npm run build --prefix apps/desktop-ui` | `apps/desktop-ui/dist/` (Vite bundle) |

Sản phẩm nằm trong thư mục target của cargo: mặc định `<repo>/target/{debug,release}`, hoặc
`$CARGO_TARGET_DIR/{debug,release}` khi biến đó được đặt (máy này: `D:\Cache\cargo-target`). Bỏ
`--release` thì vào `debug`. `qa-core-py` là lib hợp đồng dùng chung (không sinh binary);
`qa-supervisor` là lib std-only cho vòng đời tiến trình con, không có entry point riêng.

**Desktop app (Tauri v2 + Vite).** `apps/desktop-ui` bundle bằng Vite (`npm run build` → `dist/`),
và `apps/desktop-ui/src-tauri` là shell Tauri nhúng bundle đó.

```powershell
npm run tauri dev --prefix apps/desktop-ui                 # chạy app để test logic
powershell -NoProfile -File scripts/build-installer.ps1     # sidecar + installer NSIS
```

`tauri dev` là lệnh duy nhất: Vite lên cổng 1420, shell mở cửa sổ, và **shell tự spawn orchestrator
từ checkout** (`python -m app.api.server`, thư mục `services/agent-orchestrator`) với cổng trống +
token mỗi lần chạy — cùng pipeline với bản đóng gói. Ba điều kiện để nhánh dev chạy:

- `python` có `fastapi`/`uvicorn` (cài bằng `python -m pip install -e "services/agent-orchestrator"`);
  đặt biến `QA_DEV_PYTHON` nếu muốn dùng interpreter khác.
- Origin của Vite được truyền cho service qua `QA_ORCH_ORIGINS`, nếu không handshake `/ws` bị 403.
- Sidecar trong `binaries/` **không** được dùng ở dev (tránh chạy binary cũ); muốn build MCP server
  cho dev thì `cargo build -p qa-runner-mcp -p qa-workspace-mcp` — chúng nằm cạnh shell trong
  `target/debug` và `/healthz` báo `not-configured` nếu thiếu.

Đóng gói: `binaries/` chỉ được khai trong `src-tauri/tauri.bundle.conf.json` (`npm run tauri:bundle`),
nên `cargo build`/`tauri dev` không đòi ba binary phải tồn tại trước. `scripts/build-installer.ps1`
đã đi qua đúng script đó.

Installer ra ở `apps/desktop-ui/src-tauri/target/release/bundle/nsis/*-setup.exe` (hoặc
`$CARGO_TARGET_DIR/release/bundle/nsis/…` khi biến đó được đặt — máy này: `D:\Cache\cargo-target`). Mở file đó (hoặc
shortcut sau khi cài) là đủ — không cần cài Python/Node/Rust trên máy người dùng: bộ cài chứa **ba
binary** `orchestrator.exe`, `qa-runner-mcp.exe`, `qa-workspace-mcp.exe`; shell tự chọn một **cổng
loopback còn trống**, sinh token cho mỗi lần chạy, khởi động orchestrator (DB ở
`%APPDATA%/com.aiqa.teststudio/studio.db`, workspace ở `…/workspace`), orchestrator tự spawn hai MCP
server qua stdio và báo trạng thái trong `/healthz` (`"mcp":{"runner":"ready","workspace":"ready"}`),
rồi shell bơm `{port, token}` vào webview trước khi UI chạy.

Chi tiết chống trùng cổng: shell bind `127.0.0.1:0` để OS cấp cổng trống, truyền cổng đó cho sidecar
qua `QA_ORCH_PORT`, chờ tới khi cổng thật sự accept kết nối; nếu sidecar chết hoặc không bind trong
20 giây thì giết nó và thử cổng khác (tối đa 3 lần). Không có cổng cố định nào trong bản đóng gói,
nên 8765 hay bất kỳ cổng nào đang bận trên máy khách đều không ảnh hưởng.

Job `desktop-ui` trong CI chạy `typecheck` + `build` (Vite); bước đóng gói installer chạy cục bộ vì
cần sidecar và NSIS.

## Kiểm thử

```powershell
cd services/agent-orchestrator
python -m pytest tests -q                         # toàn bộ suite Python
python -m ruff check app tests                    # ruleset pin trong pyproject.toml
```

```powershell
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
npm run typecheck --prefix apps/desktop-ui
```

`tests/test/test_f045_runner_healer.py` chạy trên binary thật: nếu `target/debug` trống, nó tự gọi
`cargo build -p qa-runner-mcp`.

## Cổng bất biến & projection

```powershell
python scripts/check_layers.py                       # exit 0 = sạch
powershell -NoProfile -File scripts/rebuild-projection.ps1
```

Không dùng `ai-kit sdlc query --fresh` (không rebuild) hay `ai-kit sdlc nightly` (hỏng trên
workspace này); `projection-watch --once` là đường rebuild duy nhất chạy được — đó chính là việc
script bọc lại.

## Tài liệu

| Tệp | Vai trò |
|---|---|
| `docs/MASTER_SPECIFICATION.md` | Đặc tả gốc (v2.0.0-DETAILED) — nguồn uy quyền |
| `docs/MODULE_PLAN.md` | Ánh xạ module/feature, thứ tự phụ thuộc, tiêu chí nghiệm thu, §1.1 lộ trình P0–P5 |
| `AGENTS.md` | Hướng dẫn cho agent/người mới: lệnh thật từng tầng, quy ước bắt buộc, cạm bẫy môi trường |
| `INDEX.md` · `KNOWLEDGE_BASE.md` | Chỉ mục tri thức + mục `KB-xxx` chi tiết (kể cả thư viện tham khảo `knowledges/`) |
| `docs/modules/M-NNN-*/` | SDLC state từng module: `_state.md`, feature brief, BA/design/QA/review/security/release |
| `docs/adr/ADR-001..013` | Quyết định kiến trúc đã chấp nhận: cây a11y, SQLite WAL/FTS5, cấm HTML thô, dual-loop healing, single-writer queue, SecretMasker, bỏ AutoGen, extension platform, rule gate |
| `docs/JOURNAL.md` | Nhật ký kỹ thuật: thay đổi đã giao, sự cố, quyết định đảo ngược, số đo thật |
| `docs/releases/v1.0.0.md` | Biên bản đóng release v1.0.0 |
| `docs/intel/` | Projection `ai-kit` — **không sửa tay** |

Lưu ý: ADR-001..006 không có bản gốc trên đĩa trước 2026-12-10; chúng được dựng lại từ đặc tả và
code đang cưỡng chế quyết định (xem mục *Ghi chú biên soạn* cuối mỗi tệp). ADR-007..013 có từ trước.

## Quy ước đóng góp

- **Không copy mã từ `knowledges/`** vào sản phẩm (D-10). Thư mục này không được git track; khôi
  phục/cập nhật bằng `scripts/fetch-knowledges.ps1` theo manifest `scripts/knowledges-sources.json`.
- **Không sửa `docs/intel/**`** bằng tay — trạng thái SDLC do `ai-kit` quản lý; dùng
  `scripts/rebuild-projection.ps1` để làm mới projection.
- Thay đổi đáng kể (hành vi đã giao, migration, quyết định kiến trúc, sự cố) ghi một mục trong
  `docs/JOURNAL.md`, kèm số đo và commit liên quan.
- Bằng chứng kiểm thử ghi ra `~/.ai-qa-test-studio/evidence/` — thư mục chỉ xuất hiện sau lần chạy
  runner đầu tiên, không có trong repo.
- `.DS_Store` rải rác trong repo là rác macOS; đừng đưa vào commit.
- Trong shell của sandbox này `which`/`command -v` treo — gọi thẳng binary hoặc dùng đường dẫn
  tuyệt đối.

## Giấy phép

MIT — xem `LICENSE`.
