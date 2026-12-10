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

## Bắt đầu nhanh

Yêu cầu: Python ≥ 3.12, Rust toolchain (cargo/rustc), Node ≥ 20. Toolchain trong sandbox này:
Python 3.12.3, cargo 1.96.0, Node 24.16.0, ruff 0.17.6 (đo bằng `--version`). Các lệnh dưới đây
là lệnh thật của từng tầng, đã đối chiếu với `package.json`, `pyproject.toml`, `Cargo.toml` và
điểm vào `app/api/server.py`.

**Python service**

```powershell
python -m pip install -e "services/agent-orchestrator[dev]"
python -m pip install ruff                      # [dev] không kéo ruff
cd services/agent-orchestrator
python -m pytest tests -q                       # toàn bộ suite
python -m ruff check app tests                  # ruleset pin trong pyproject.toml
```

Chạy dịch vụ: `python -m app.api.server` trong `services/agent-orchestrator`. Process **từ chối
khởi động nếu thiếu `QA_ORCH_TOKEN`** (exit 2) — launcher sinh token mỗi lần chạy rồi truyền qua
environment. Cổng mặc định `127.0.0.1:8765` (`QA_ORCH_PORT`), DB `QA_DB_PATH` hoặc
`~/.ai-qa-test-studio/studio.db`.

**Rust workspace**

```powershell
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo check --workspace --all-targets
cargo test --workspace
```

**Desktop UI**

```powershell
npm ci --prefix apps/desktop-ui
npm run typecheck --prefix apps/desktop-ui
```

`apps/desktop-ui/package.json` chỉ khai script `typecheck`; M-007 đặt `tsc --noEmit` làm
done-signal và xếp dev server/bundling/packaging vào non-goals, nên job `desktop-ui` của
`.github/workflows/ci.yml` dừng ở typecheck — bước `build` đã được bỏ và chỉ thêm lại cùng lúc với
một script `build` thật. Shell Tauri (`src-tauri`) chưa được dựng; M-007 giao phần React +
`qa-supervisor` và ghi rõ phần Tauri là deferred.

**Cổng bất biến & projection**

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
