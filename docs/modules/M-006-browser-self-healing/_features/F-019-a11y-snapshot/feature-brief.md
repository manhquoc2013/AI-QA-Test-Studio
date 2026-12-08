---
id: F-019
name: Accessibility Snapshot (max_nodes ≤ 150)
slug: a11y-snapshot
module-id: M-006
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:10:59Z
last-updated: 2026-12-07T08:35:21Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/browser/a11y_snapshot.py
  - services/agent-orchestrator/tests/test_a11y_snapshot.py
  - services/agent-orchestrator/tests/test/test_storage.py
---

# Feature: Accessibility Snapshot (max_nodes ≤ 150)

## Description

Lớp rút gọn snapshot Accessibility Tree (spec §6.1): thay vì gửi `outerHTML` thô cho LLM (ADR-003), `flatten_snapshot` biến cây a11y của Playwright thành danh sách node gọn — mỗi node giữ `role`, `name` (accessible name), `value`, `depth`, `parent_ref` và mã tham chiếu ngắn `[e1]`, `[e2]`, ... theo thứ tự DFS pre-order. Wrapper vô danh một con bị gộp (không tốn node), cây con `iframe`/`shadowroot` chỉ mở khi bước test nhắm đúng vùng, và kết quả bị chặn cứng ở `max_nodes` ≤ 150 kèm cờ `truncated` thay vì âm thầm cắt đuôi. `render_compact` xuất một dòng mỗi node để đưa thẳng vào prompt LLM. Đã giao: `services/agent-orchestrator/app/browser/a11y_snapshot.py` + `tests/test_a11y_snapshot.py`.

## Business Intent

Giữ prompt LLM gọn và sạch nhiễu để BrowserCoderAgent/RunnerHealerAgent so khớp bước test với UI thật chính xác: không phình hàng chục nghìn token như khi gửi DOM thô, không rò rỉ HTML nhạy cảm cho model, và có giới hạn cứng 150 node mỗi snapshot để chi phí token luôn dự đoán được.

## Flow Summary

Main: cây a11y thô (dict từ `@playwright/mcp`) → `flatten_snapshot` → duyệt DFS pre-order, gán ref `[e1]`, `[e2]`, ... → gộp wrapper vô danh một con (`generic`/`none`/`presentation`/`group`) → đóng cây con `iframe`/`shadowroot` khi không được nhắm → chặn tại `max_nodes` (mặc định 150), đặt `truncated=true` nếu dư → trả `{nodes, truncated, visited}` → `render_compact` thành văn bản một dòng mỗi node. Alternate: `include_iframes=True` hoặc `target_roles=["iframe"]` → mở cây con iframe/shadowroot. Error: raw không phải dict → `TypeError`; `max_nodes < 1` → `ValueError` — không bao giờ sinh snapshot lệch.

## Acceptance Criteria

- AC-1 (Must): Given một cây accessibility tree thô (dict) từ Playwright, when `flatten_snapshot` chạy, then mọi node giữ lại có mã tham chiếu ngắn `[e1]`, `[e2]`, ... liên tục theo thứ tự DFS pre-order, cùng `role`, `name` (accessible name), `value`, `depth` và `parent_ref` nối đúng nút cha. Nguồn: §6.1 ("gán mã tham chiếu ngắn [e1], [e2]").
- AC-2 (Must): Given node có role tương tác/ngữ nghĩa (`button`, `textbox`, `link`, `combobox`, `checkbox`, `alert`, `dialog`, `tab`, `menuitem`) kèm `name`/`testId`/trạng thái, when rút gọn, then các node này được giữ lại; wrapper vô danh một con (`generic`/`none`/`presentation`/`group`) bị gộp và không tốn node nào. Nguồn: §6.1.
- AC-3 (Must): Given snapshot có nhiều hơn `max_nodes` (mặc định 150), when `flatten_snapshot` chạy, then danh sách node bị chặn đúng tại 150 và `truncated = true` được báo thay vì âm thầm cắt đuôi; `render_compact` gắn dòng `[truncated at 150 nodes]`. Nguồn: §13 bổ sung kỹ thuật "Giới hạn `max_nodes ≤ 150` mỗi Accessibility snapshot".
- AC-4 (Must): Given node `iframe`/`shadowroot`, when không nhắm vùng đó, then cây con không được mở (không có node con nào lọt vào); khi `include_iframes=True` hoặc `target_roles` chứa role đó, then cây con được mở đầy đủ. Nguồn: §13 "chỉ mở Iframe/Shadow DOM khi bước test nhắm đúng vùng".
- AC-5 (Must): Given snapshot đã rút gọn, when `render_compact` chạy, then mỗi node nằm đúng một dòng dạng `[eN] role "name" value="..."` để đưa thẳng vào prompt LLM. Nguồn: §5.3 (BrowserCoderAgent lấy Accessibility Tree rút gọn) [derived: dạng văn bản compact theo mã đã giao].
- AC-6 (Must): Given đầu vào không hợp lệ (raw không phải dict, hoặc `max_nodes < 1`), when gọi `flatten_snapshot`, then hàm từ chối bằng `TypeError`/`ValueError` — không sinh snapshot sai lệch, không crash. Nguồn: [derived: edge invalid-input của mã đã giao].
- AC-7 (Must): Given `services/agent-orchestrator/tests/test_a11y_snapshot.py`, when chạy `python -m pytest services/agent-orchestrator/tests/test_a11y_snapshot.py -q`, then toàn bộ test pass (đánh số DFS, gộp wrapper, iframe opt-in, chặn 150 + `truncated`, render compact, input sai bị từ chối). Nguồn: [derived: oracle thực thi từ mã đã giao].

## In Scope

- Đã giao: `app/browser/a11y_snapshot.py` (`flatten_snapshot`, `render_compact`, `A11yNode`, `DEFAULT_MAX_NODES=150`, `PASS_THROUGH_ROLES`, `OPAQUE_SCOPE_ROLES`) + `tests/test_a11y_snapshot.py`.
- Chặn cứng `max_nodes ≤ 150` với cờ `truncated`; gộp wrapper vô danh; iframe/shadowroot opt-in.
- Adapter `@playwright/mcp` nằm ở F-020 (`playwright_binding.py`): F-019 chỉ nhận cây thô dạng dict, không phụ thuộc việc MCP chạy được trong sandbox hay chưa.

## Out of Scope

- Gửi DOM/`outerHTML` thô cho LLM (ADR-003 cấm).
- Sinh locator và quyết định chữa lỗi — F-020 / F-021.
- Shadow DOM sâu ngoài các scope role (`iframe`/`shadowroot`/`shadow-root`).
- Mọi bề mặt UI; single local user, không auth/RBAC (Q-04).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| BrowserCoderAgent / RunnerHealerAgent | consumer | Lấy snapshot rút gọn để bind locator / chữa lỗi (§5.3, §6.2) |
| @playwright/mcp | provider | Cung cấp cây accessibility thô (§11 GĐ2) |
| LLM | consumer | Chỉ nhận văn bản compact từ `render_compact` (ADR-003) |

## Entities

- `A11yNode {ref, role, name, value, depth, parent_ref}`.
- `Snapshot {nodes[], truncated, visited}` — kết quả rút gọn.
- Hằng số bộ lọc `PASS_THROUGH_ROLES {generic, none, presentation, group}` và `OPAQUE_SCOPE_ROLES {iframe, shadowroot, shadow-root}`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-019-BR-1 | Không bao giờ gửi HTML/DOM thô cho LLM — chỉ a11y snapshot rút gọn | flatten_snapshot / render_compact | ADR-003; AGENTS.md |
| F-019-BR-2 | `max_nodes ≤ 150`; khi vượt phải đặt `truncated=true` thay vì âm thầm cắt | flatten_snapshot | §13 bổ sung |
| F-019-BR-3 | Cây con `iframe`/`shadowroot` chỉ mở khi `include_iframes` hoặc `target_roles` nhắm đúng | flatten_snapshot | §13 bổ sung |
| F-019-BR-4 | Wrapper vô danh một con bị gộp, không tốn node | flatten_snapshot | §6.1 |

## Testing Strategy

(populated by qa stage)
