# AGENTS.md — AI-QA-Test-Studio

Hướng dẫn cho AI agent và người mới: repo này gồm những gì, chạy bằng lệnh nào, và
những gì **chưa** chạy được trong môi trường hiện tại.

> Nguồn uy quyền: `docs/MASTER_SPECIFICATION.md` (đã đổi tên theo quyết định Q-08) và
> `docs/MODULE_PLAN.md` (ánh xạ module/feature, quyết định đã chốt, tiêu chí nghiệm thu).

## Bố cục monorepo (KB-014)

```text
apps/desktop-ui/            Tauri v2 (Rust) + React + TypeScript — shell 3 cột
crates/qa-runner-mcp/       Rust MCP server: thực thi test, evidence
crates/qa-workspace-mcp/    Rust MCP server: filesystem workspace, diff
crates/qa-core-py/          Rust lib dùng chung cho hai MCP server trên
crates/qa-supervisor/       Rust crate std-only (zero deps): supervisor vòng đời tiến trình con
services/agent-orchestrator/ Python: FastAPI + SQLite(WAL/FTS5) + multi-agent runtime
docs/                       đặc tả, kế hoạch, ADR, SDLC state
knowledges/                 thư viện tham khảo (KHÔNG import, KHÔNG copy — D-10); không track git,
                            khôi phục/cập nhật bằng scripts/fetch-knowledges.ps1
```

## Lệnh thật của từng tầng

| Tầng | Lệnh | Trạng thái trong sandbox này |
|---|---|---|
| **Toàn bộ test (gate)** | `powershell -NoProfile -File scripts/test-all.ps1` | chạy được: gộp pytest (toàn bộ `tests/`) + ruff + `check_layers.py` + `cargo test --workspace` + `node --test` (UI) + `tsc --noEmit`, in bảng PASS/FAIL từng tầng, exit 1 nếu có tầng đỏ. Cờ: `-SkipPython`, `-SkipRust`, `-SkipUi`, `-WithBuild` (thêm `npm run build`) |
| Python service | `python -m pytest services/agent-orchestrator/tests/test/test_storage.py -q` | chạy được (Python 3.12.3; sandbox win32 này không có `python3` — gọi thẳng `python`). Test thật nằm ở `services/agent-orchestrator/tests/test/` và `services/agent-orchestrator/tests/test/acceptance/`; `test_skeleton.py` chưa từng có trong git |
| Python lint | `python -m ruff check services/agent-orchestrator/app services/agent-orchestrator/tests` | chạy được: ruff 0.17.6 đã cài (`pip install -e "services/agent-orchestrator[dev]"` **không** kéo ruff — phải cài riêng) và ruleset đã pin trong `services/agent-orchestrator/pyproject.toml` (`[tool.ruff.lint] select = ["E4","E7","E9","F"]`); chạy trong thư mục service: `python -m ruff check app tests` → All checks passed |
| Invariant check | `python scripts/check_layers.py` | chạy được (exit 0 = sạch, exit 1 = vi phạm) |
| Projection ai-kit | `powershell -NoProfile -File scripts/rebuild-projection.ps1` | rebuild `.ai-kit/intel.db` (cache gitignored) bằng `ai-kit sdlc projection-watch --once`; in `rebuilt_at` trước/sau + bảng trạng thái, exit 1 nếu còn module không `verified`. **Không** dùng `ai-kit sdlc query --fresh` (không rebuild) và `ai-kit sdlc nightly` (chết `nightly:unhandled:internal` trên workspace này) |
| Knowledges (tham khảo) | `powershell -File scripts/fetch-knowledges.ps1 -DryRun` → bỏ `-DryRun` để clone/pull; `-Only <name>` để chọn một repo | chạy được; nguồn upstream khai trong `scripts/knowledges-sources.json` (37 repo). `knowledges/` không nằm trong git |
| Desktop UI | `npm ci --prefix apps/desktop-ui` → `npm run typecheck --prefix apps/desktop-ui`; chạy app: `npm run tauri dev --prefix apps/desktop-ui`; bundle: `npm run build --prefix apps/desktop-ui`; installer: `npm run tauri:bundle` (trong `apps/desktop-ui`) | Node 24.16.0 / npm 11.13.0 chạy được; cần mạng cho `npm ci`. Ở dev, shell tự spawn orchestrator từ checkout (`python -m app.api.server`) và truyền origin Vite qua `QA_ORCH_ORIGINS`, nên một lệnh là đủ. `binaries/` chỉ khai trong `src-tauri/tauri.bundle.conf.json` để `cargo build`/`tauri dev` không đòi ba sidecar phải có trước |
| Rust workspace | `cargo fmt --all -- --check` → `cargo clippy --workspace --all-targets -- -D warnings` → `cargo check --workspace --all-targets` → `cargo test --workspace` | chạy được — toolchain đã cài (cargo/rustc 1.96.0). `--workspace` gồm `crates/qa-core-py`, `crates/qa-runner-mcp`, `crates/qa-workspace-mcp` (M-005) và `crates/qa-supervisor`; cả bốn crate đã có trên đĩa ở `main` |

## Quy ước bắt buộc

- **Không copy mã từ `knowledges/`** vào sản phẩm (D-10) — chỉ đọc để tham khảo. Thư mục này
  **không được track bởi git** (đã purge khỏi history); khôi phục/cập nhật bằng
  `scripts/fetch-knowledges.ps1` theo manifest `scripts/knowledges-sources.json`.
- **Không có AutoGen** (D-02): agent runtime là nội bộ (`AgentRuntime`), gọi model qua
  adapter OpenAI-compatible. Nguồn quyết định: **Q-02** trong `docs/MASTER_SPECIFICATION.md`.
  (`docs/adr/ADR-007-no-autogen.md` tồn tại, **Status: Accepted** — quyết định được ghi lại ở đó;
  nguồn quyết định gốc vẫn là Q-02.)
- **`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound).
  Placeholder chuẩn: `[REDACTED_API_KEY]`, `[REDACTED_JWT]`, `[REDACTED_PASSWORD]`,
  `[REDACTED_CONN_STR]`, `[REDACTED_PRIVATE_KEY]`.
- **DOM rút gọn bằng Accessibility Tree**, không đưa HTML thô vào LLM (ADR-003).
- **SQLite ở WAL**, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000`;
  FTS5 cho tìm kiếm tài liệu (mục 4.1 của đặc tả).
- **Bằng chứng kiểm thử** ghi ra `~/.ai-qa-test-studio/evidence/` (D-12) — thư mục này chỉ xuất
  hiện sau lần chạy đầu tiên của runner, không có sẵn trong repo.
- **Không sửa** `docs/intel/**` bằng tay; trạng thái SDLC do `ai-kit` quản lý.

## SDLC

Trạng thái module/feature nằm trong `docs/modules/M-NNN-*/` (`_state.md`, `_features/*/feature-brief.md`).
Thứ tự stage và hợp đồng `_state.md`: đọc trực tiếp trong `docs/modules/M-NNN-*/_state.md`
(`current-stage`, `stages-queue`, `completed-stages`). `docs/SDLC_WORKSPACE.md` đã bị xoá ở commit
`8f6a7f5` (2026-11-30) và **không có tệp thay thế**.
Kế hoạch triển khai và tiêu chí nghiệm thu từng feature: `docs/MODULE_PLAN.md`.

## Biết trước những cái bẫy này

- `which` / `command -v` **treo** trong shell của sandbox này — dùng đường dẫn tuyệt đối
  hoặc gọi thẳng binary (`python3`, `node`, `npm`).
- `.DS_Store` của macOS nằm rải rác trong repo; đừng đưa chúng vào commit.
- Đặc tả đã đổi tên thành `docs/MASTER_SPECIFICATION.md` (Q-08); mọi tham chiếu mới phải
  trỏ tên này, không dùng lại tên tệp dài cũ.
