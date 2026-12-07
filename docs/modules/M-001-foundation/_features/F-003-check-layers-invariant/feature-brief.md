---
id: F-003
name: check_layers Invariant Script
slug: check-layers-invariant
module-id: M-001
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:08:32Z
last-updated: 2026-12-07T11:29:52Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - scripts/check_layers.py
  - docs/modules/M-001-foundation/test/test_m001_acceptance.py
---

# Feature: check_layers Invariant Script

## Description

Script `scripts/check_layers.py` là invariant bảo vệ phân tầng monorepo: mọi import bên trong services/agent-orchestrator/app/ phải resolve về `app.*`, import tương đối, stdlib hoặc gói third-party đã cài; cấm import `knowledges/` (D-10) và mọi cross-import ra ngoài app/ (tests/, scripts/, services khác). Chạy từ gốc repo bằng `python scripts/check_layers.py`: exit 0 = sạch, exit 1 = in danh sách vi phạm kèm file:line. Script đã tồn tại trên đĩa; feature xác minh hành vi này không hồi quy trong Phase-1 (GĐ1).

## Business Intent

Phân tầng monorepo là điều kiện để Rust (Tauri/MCP), Python (AgentRuntime) và kho tham khảo phát triển độc lập, không vướng phụ thuộc chéo. Một script rẻ, chạy trong vài giây ngăn "import lậu" kho tham khảo (rủi ro pháp lý và style, Q-09/D-10) và cross-import phá kiến trúc trước khi vào commit — công cụ nghiệm thu sạch từng giai đoạn theo Q-10.

## Flow Summary

Main: chạy `python scripts/check_layers.py` từ gốc repo → xác định APP_DIR = services/agent-orchestrator/app → quét mọi *.py bằng AST → mọi import hợp lệ → in "check_layers: OK — N file(s) scanned, imports clean" → exit 0. Alternate (vi phạm): gặp import `knowledges` hoặc module local ngoài app/ → in từng dòng vi phạm kèm vị trí file:line → in "check_layers: FAIL — N violation(s)" → exit 1. Error: thư mục app/ không tồn tại → in "FAIL — app directory not found" → exit 1; chạy sai cwd → đọc hướng dẫn chạy từ gốc repo trong docstring.

## Acceptance Criteria

- AC-10 (Must): Given script tại scripts/check_layers.py và cây mã hiện tại, when chạy `python scripts/check_layers.py` từ gốc repo, then exit code = 0 và in "check_layers: OK — N file(s) scanned, imports clean" — Nguồn: AGENTS.md "Invariant check | `python3 scripts/check_layers.py` | chạy được (exit 0 = sạch, exit 1 = vi phạm)"; docstring script "Exit 0 = clean; exit 1 = violations printed".
- AC-11 (Must): Given một vi phạm D-10 được tiêm tạm (một file trong app/ import `knowledges`), when chạy script, then exit code = 1 và in dòng vi phạm nêu rõ module `knowledges` ngoài app/; sau khi revert, exit 0 — Nguồn: docstring script "Forbidden: `knowledges/` (D-10)"; AGENTS.md "không import, KHÔNG copy".
- AC-12 (Must): Given một cross-import ra ngoài app/ được tiêm tạm (import tests/, scripts/ hoặc sibling services/), when chạy script, then exit 1 và in tên module vi phạm kèm vị trí file:line — Nguồn: docstring script "any cross-import out of app/ (tests/, scripts/, services/…)".
- AC-13 (Must): Given cây mã sạch GĐ1, when chạy script 2 lần liên tiếp, then cả hai lần exit 0, `git status` không xuất hiện tệp mới/sửa (script read-only) và lệnh nghiệm thu GĐ1 (`python -m pytest services/agent-orchestrator/tests/test_storage.py -q`) vẫn chạy bình thường — Nguồn: MODULE_PLAN §3 GĐ1 "Nhập 1 đoạn chat hoặc 1 file spec đều sinh cây `Story → Scenario → TestCase` hợp lệ trong SQLite ở trạng thái `UNBOUND`, không đứt gãy batch"; §13 Q-10 "nghiệm thu sạch từng giai đoạn".

## In Scope

- Script scripts/check_layers.py (đã có trên đĩa).
- Phạm vi quét services/agent-orchestrator/app/.
- Phát hiện import knowledges (D-10) và cross-import ngoài app/.
- Giữ hợp đồng exit 0/1; script không sửa tệp nào khi chạy.

## Out of Scope

- Mở rộng quét sang apps/ hoặc crates/ (chưa có yêu cầu nguồn).
- Tích hợp vào CI pipeline (AGENTS.md liệt kê là lệnh chạy tay).
- Kiểm tra phiên bản phụ thuộc (cargo/pip).
- Sửa vi phạm tầng ở module khác (thuộc module sở hữu mã đó).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư phát triển (repo owner) | repo-write | Chạy và duy trì script |
| QA engineer | pipeline | Dùng làm oracle nghiệm thu giai đoạn |
| AI agent lane (SDLC) | pipeline | Chạy trong gate pipeline |
| Người dùng cuối | none | Không tham gia — Q-04 một người dùng local, không auth/RBAC |

## Entities

Không có entity runtime; đầu vào là cây mã Python (app/*.py); đầu ra là stdout + exit code.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-3 | Import knowledges/ là vi phạm tầng (D-10) | F-003 | AGENTS.md D-10 |
| BR-4 | Mọi import trong app/ phải resolve về app.*, relative, stdlib hoặc third-party cài đặt; exit 0/1 là hợp đồng | F-003 | scripts/check_layers.py docstring, AGENTS.md |

## Testing Strategy

(populated by qa stage)
