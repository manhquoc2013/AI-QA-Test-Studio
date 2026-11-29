# AGENTS.md — AI-QA-Test-Studio

Hướng dẫn cho AI agent và người mới: repo này gồm những gì, chạy bằng lệnh nào, và
những gì **chưa** chạy được trong môi trường hiện tại.

> Nguồn uy quyền: `docs/AI QA TEST STUDIO (PYTHON + RUST) — TÀI LIỆU KIẾN TRÚC & ĐẶC TẢ CHI TIẾT (MASTER SPECIFICATION)`
> (sẽ được đổi tên thành `docs/MASTER_SPECIFICATION.md` theo quyết định D-08) và
> `docs/MODULE_PLAN.md` (§2.1 quyết định D-01..D-12, §4 phân rã module/feature).

## Bố cục monorepo (KB-014)

```text
apps/desktop-ui/            Tauri v2 (Rust) + React + TypeScript — shell 3 cột
crates/qa-runner-mcp/       Rust MCP server: thực thi test, evidence
crates/qa-workspace-mcp/    Rust MCP server: filesystem workspace, diff
crates/qa-core-py/          Rust lib dùng chung cho hai MCP server trên
services/agent-orchestrator/ Python: FastAPI + SQLite(WAL/FTS5) + multi-agent runtime
docs/                       đặc tả, kế hoạch, ADR, SDLC state
knowledges/                 thư viện tham khảo (KHÔNG import, KHÔNG copy — D-10)
```

## Lệnh thật của từng tầng

| Tầng | Lệnh | Trạng thái trong sandbox này |
|---|---|---|
| Python service | `python3 -m pytest services/agent-orchestrator/tests/test_skeleton.py -q` | chạy được (Python 3.15.2) |
| Python lint | `python3 -m ruff check services/agent-orchestrator/app services/agent-orchestrator/tests` | cần `pip install -e "services/agent-orchestrator[dev]"` |
| Invariant check | `python3 scripts/check_layers.py` | chạy được (exit 0 = sạch, exit 1 = vi phạm) |
| Desktop UI | `npm ci --prefix apps/desktop-ui` → `npm run typecheck --prefix apps/desktop-ui` → `npm run build --prefix apps/desktop-ui` | Node 26.13 / npm 11.20 chạy được; cần mạng cho `npm ci` |
| Rust workspace | `cargo fmt --all -- --check` → `cargo clippy --workspace --all-targets -- -D warnings` → `cargo check --workspace --all-targets` → `cargo test --workspace` | **TREO trong sandbox này** — `cargo`/`rustc` không trả về (rustup cố tải toolchain khi mạng bị chặn). Không được coi là "đã pass" |

## Quy ước bắt buộc

- **Không copy mã từ `knowledges/`** vào sản phẩm (D-10) — chỉ đọc để tham khảo.
- **Không có AutoGen** (D-02): agent runtime là nội bộ (`AgentRuntime`), gọi model qua
  adapter OpenAI-compatible. Xem `docs/adr/ADR-007-no-autogen.md`.
- **`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound).
  Placeholder chuẩn: `[REDACTED_API_KEY]`, `[REDACTED_JWT]`, `[REDACTED_PASSWORD]`,
  `[REDACTED_CONN_STR]`, `[REDACTED_PRIVATE_KEY]`.
- **DOM rút gọn bằng Accessibility Tree**, không đưa HTML thô vào LLM (ADR-003).
- **SQLite ở WAL**, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000`;
  FTS5 cho tìm kiếm tài liệu (mục 4.1 của đặc tả).
- **Bằng chứng kiểm thử** ghi ra `~/.ai-qa-test-studio/evidence/` (D-12).
- **Không sửa** `docs/intel/**` bằng tay; trạng thái SDLC do `ai-kit` quản lý.

## SDLC

Trạng thái module/feature nằm trong `docs/modules/M-NNN-*/` (`_state.md`, `_features/*/feature-brief.md`).
Thứ tự stage và hợp đồng `_state.md`: `docs/SDLC_WORKSPACE.md`.
Kế hoạch triển khai và tiêu chí nghiệm thu từng feature: `docs/MODULE_PLAN.md`.

## Biết trước những cái bẫy này

- `which` / `command -v` **treo** trong shell của sandbox này — dùng đường dẫn tuyệt đối
  hoặc gọi thẳng binary (`python3`, `node`, `npm`).
- `.DS_Store` của macOS nằm rải rác trong repo; đừng đưa chúng vào commit.
- Tên tệp đặc tả rất dài; nếu đã đổi sang `docs/MASTER_SPECIFICATION.md` thì mọi tham
  chiếu phải trỏ tên mới.
