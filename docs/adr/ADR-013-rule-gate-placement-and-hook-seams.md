# ADR-013 — Cổng rule sau `generate_all` và trước thực thi M-013; seam hook tối thiểu

**Status:** Accepted · **Module:** M-014 · **Resolves:** lean-spec OD-2 · **Covers:** AC-F048-3, AC-F048-4, AC-F049-1, AC-F049-2

## Context

OD-2 để ngỏ vị trí cổng rule. Ràng buộc: AC-F048-3 — artifact chứa cấu trúc bị cấm **không được
đẩy vào pipeline**, finding mang `severity=block`, `rule_id`, đường dẫn file, số dòng, một audit
row. AC-F048-4 — plugin sai schema bị loại **trước khi pipeline chạy** và **không exception nào
thoát ra runtime**. AC-F049-5 khoá ngữ nghĩa so sánh ngân sách: `app/agents/runtime.py:145` dùng
`>`, nên charge **bằng** ngân sách phải chạy được.

## Decision

| Seam | Điểm chèn (anchor đã đọc) | Hành vi |
|---|---|---|
| `app/main.py:36-37` (sau `Repository(conn)`, trước `AgentRuntime(...)`) | `load_extensions()` → audit qua `repo.write_tx`; in `extensions: loaded=N rejected=M` | plugin lỗi **không** làm `main()` fail |
| `app/generator/__init__.py` cuối `generate_all` (trước `return GenerateResult(...)`, ~:170-184) | `hooks.after_generate(report, generated)` | `severity="block"` ⇒ raise `RuleBlocked` ⇒ M-013 không chạy |
| `app/agents/runtime.py` ngay **trước** dòng 145 | `hooks.before_step(...)` kiểm `requires.mcp` rồi ngân sách | giữ `>`; vượt ⇒ `StepFailed(reason="budget_exceeded")`, 0 LLM call |
| `app/evidence/store.py` | `write_extension_report(root, report)` ghi `extensions/load-report.json` | provenance manifest digest |

`hooks.py` là adapter mỏng: `report` rỗng (không có `.qa/extensions/`) ⇒ mọi hàm là no-op, nên
M-011/M-013 giữ nguyên hành vi (xem §Compatibility). Không seam nào edit quá ~6 dòng.

`RuleBlocked` là **lớp con của `RuleViolation`**, mang `findings: tuple[Finding, ...]` (mỗi
finding: `rule_id`, `severity`, `path`, `line`) — caller bắt được một loại exception.

## Rejected

- **Cổng trong M-013** — phải sửa source M-013 (ngoài scope) và artifact đã vào pipeline trước khi
  bị chặn, trái AC-F048-3.
- **Cổng ở tầng API (`app/api/server.py`)** — CLI (`python -m app.main`) đi vòng qua, cổng thành
  tuỳ chọn.
- **Đổi `>` thành `>=` ở `runtime.py:145`** — vi phạm AC-F049-5.

## Consequences

`generate_all` vẫn là byte-identical (artifact đã ghi vẫn nằm trên đĩa khi bị block), nhưng
`GenerateResult` không được trả ⇒ không stage nào sau đó thấy artifact. Đây là ngữ nghĩa "chặn
đường ống", không phải "xoá file" — ghi rõ trong docstring của `hooks.after_generate`.

## Method

Policy-enforcement point (PEP) tại biên giữa generation và execution; pre-flight token accounting
trước khi dispatch LLM (giữ so sánh `>` của `AgentRuntime`).

## rev4 — ngữ nghĩa hook sau security review (T-07, T-11, T-13, T-14)

| Chủ đề | Hợp đồng chính xác |
|---|---|
| Không auto-start MCP | Hook `main.py:36-37` **chỉ** gọi `load_extensions()`; nó không gọi `McpRegistry.start()`. Spawn là hành động opt-in của operator (ADR-012 §Spawn policy) |
| Lỗi audit vs lỗi manifest | Hai chuyện khác nhau: (a) **manifest** sai ⇒ plugin bị loại, `main()` vẫn exit 0, các plugin hợp lệ vẫn nạp; (b) **audit không ghi được** ⇒ extension **không nạp** (0 plugin), `main()` trả **2** — fail-closed, vì không có audit thì không có bằng chứng về thứ đã nạp |
| Ngân sách | `hooks.before_step(report, runtime, *, step_key, requires_mcp=())` — **không** nhận `charge` từ caller. `AgentRuntime` thêm accessor công khai `remaining_budget`; hook tính đúng công thức của runtime (`estimate_tokens(masked_system, prompt_user) + (max_tokens or 0)`, `runtime.py:144`) cho **từng attempt**, thứ tự `requires.mcp` → ngân sách → `.complete(`, giữ `>` |
| Không vòng qua cổng | `runtime.py:152` là **call site `.complete(` duy nhất trong `app/`** (grep) nên mọi agent đi qua `run_step` |
| Artifact bị block | `hooks.after_generate` ghi `extensions/blocked.json` (findings + `report_digest`). M-013 chỉ nhận `GenerateResult`; nếu một consumer đọc thẳng `artifact_root` thì nó phải chạy lại cổng trên `artifact_root` — điều này ghi trong docstring C9, và là residual R11 |
