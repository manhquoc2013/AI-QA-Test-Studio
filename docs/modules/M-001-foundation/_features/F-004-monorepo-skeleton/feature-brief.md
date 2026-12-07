---
id: F-004
name: Monorepo Skeleton Scaffolding
slug: monorepo-skeleton
module-id: M-001
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:08:36Z
last-updated: 2026-12-07T11:29:52Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - AGENTS.md
  - docs/modules/M-001-foundation/test/test_m001_acceptance.py
---

# Feature: Monorepo Skeleton Scaffolding

## Description

Bộ xương monorepo theo §9 và bản đồ KB-014 trong AGENTS.md: apps/desktop-ui (Tauri v2 + React + TypeScript), crates/qa-runner-mcp, crates/qa-workspace-mcp, crates/qa-core-py (Rust workspace), services/agent-orchestrator (FastAPI + SQLite), docs/ và knowledges/ (kho tham khảo). Feature xác minh 7 cây bắt buộc tồn tại đúng tầng, manifest gốc (Cargo.toml members, pyproject.toml, package.json) không khai báo knowledges/, và phân tầng được giữ bởi check_layers. Trên đĩa có thêm crates/qa-supervisor chưa được liệt kê trong bản đồ KB-014 — cần đối chiếu để bản đồ khớp thực tế.

## Business Intent

Mọi module sau (M-002..M-007) kỳ vọng một bố cục ổn định, đúng tầng để đặt mã và build/test độc lập từng tầng. Bộ xương chuẩn giúp CI gate và agent lane định vị đúng artefact ngay lần đầu, đồng thời ranh giới rõ giữa sản phẩm (apps/crates/services) và kho tham khảo (knowledges/) bảo vệ an toàn pháp lý và đồng nhất style (Q-09/D-10).

## Flow Summary

Main: (1) đối chiếu 7 cây bắt buộc với bản đồ KB-014 → (2) kiểm tra tầng: Cargo workspace members chỉ nằm trong crates/, Python trong services/, UI trong apps/ → (3) xác nhận knowledges/ vắng mặt trong mọi manifest sản phẩm → (4) chạy check_layers exit 0. Alternate: phát hiện cây thừa (crates/qa-supervisor) → xác nhận cây đó đúng tầng và cập nhật bản đồ KB-014 cho khớp. Error: thiếu cây bắt buộc → báo thiếu và tạo theo cấu trúc §9; manifest import knowledges → vi phạm D-10, gỡ khỏi manifest.

## Acceptance Criteria

- AC-14 (Must): Given bản đồ monorepo KB-014 trong AGENTS.md, when kiểm tra cây thư mục gốc repo, then đủ 7 cây: apps/desktop-ui, crates/qa-runner-mcp, crates/qa-workspace-mcp, crates/qa-core-py, services/agent-orchestrator, docs/ và knowledges/ — Nguồn: AGENTS.md "## Bố cục monorepo (KB-014)"; MASTER_SPECIFICATION §9 "Cấu Trúc Thư Mục Repo & Quy Tắc Kỹ Thuật".
- AC-15 (Must): Given manifest gốc Cargo.toml và cấu trúc §9, when kiểm tra, then mọi workspace member nằm trong crates/, Python service nằm trong services/, UI nằm trong apps/; các cây mở rộng (crates/qa-supervisor, scripts/, .github) nằm đúng tầng tương ứng và không phá vỡ phân tầng — Nguồn: §9; §11 GĐ2 "Rust MCP Servers (`qa-runner-mcp`, `qa-workspace-mcp`)"; MODULE_PLAN §3 GĐ2 "Ánh xạ test case lên màn hình web thật (`BOUND`) ... chạy được ít nhất 1 test case qua `qa-runner-mcp`" (crates + services phải độc lập tầng để nghiệm thu).
- AC-16 (Must): Given kho knowledges/, when kiểm tra mọi manifest sản phẩm (Cargo.toml, pyproject.toml, package.json) và chạy check_layers, then không manifest nào khai báo/import knowledges/ và check_layers exit 0 — Nguồn: §13 Q-09 "`knowledges/` **chỉ tham khảo tư duy/thiết kế**, không copy mã nguồn"; AGENTS.md "KHÔNG import, KHÔNG copy — D-10".
- AC-17 (Should): Given crates/qa-supervisor tồn tại trên đĩa và nằm trong Cargo workspace members nhưng chưa có trong bản đồ KB-014, when kiểm tra AGENTS.md, then bản đồ được cập nhật liệt kê đầy đủ các crate thực tế [derived: lệch giữa bản đồ KB-014 và đĩa phát hiện khi BA đối chiếu].

## In Scope

- Xác minh/đảm bảo 7 cây bắt buộc và manifest tầng gốc.
- Cập nhật bản đồ KB-014 khớp thực tế (crates/qa-supervisor).
- Xác nhận knowledges/ ngoài mọi manifest sản phẩm.

## Out of Scope

- Nội dung bên trong từng module (M-002..M-007).
- Đổi kiến trúc sâu hơn mức §9 quy định.
- Tạo mã chức năng.
- Quét dọn .DS_Store toàn repo (vệ sinh commit, không phải skeleton).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư phát triển (repo owner) | repo-write | Dựng/xác minh cây và manifest |
| Chủ dự án (business-owner) | owner | Quyết định giữ hay bỏ qa-supervisor |
| AI agent lane (SDLC) | pipeline | Xác minh bằng check_layers |
| Người dùng cuối | none | Không tham gia — Q-04 một người dùng local, không auth/RBAC |

## Entities

Không có entity runtime; đối tượng: cây thư mục + manifest (Cargo.toml, pyproject.toml, package.json).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-3 | knowledges/ chỉ tham khảo; không import, không copy, không khai báo trong manifest sản phẩm | F-004 | AGENTS.md D-10, §13 Q-09 |
| BR-5 | Bố cục theo KB-014 + §9; mỗi tầng một công cụ build riêng (cargo/python/npm) | F-004 | AGENTS.md, §9 |

## Testing Strategy

(populated by qa stage)
