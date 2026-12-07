---
id: F-001
name: Spec Rename & Reference Sweep (Q-08)
slug: spec-rename
module-id: M-001
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:08:22Z
last-updated: 2026-12-07T11:29:51Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - docs/MODULE_PLAN.md
  - KNOWLEDGE_BASE.md
  - docs/modules/M-001-foundation/test/test_m001_acceptance.py
---

# Feature: Spec Rename & Reference Sweep (Q-08)

## Description

Đảm bảo danh tính tài liệu đặc tả thống nhất sau quyết định Q-08: tên chuẩn duy nhất của đặc tả hiện hành là `docs/MASTER_SPECIFICATION.md` (việc đổi tên đã thực thi ở commit b209f57d5). Feature quét toàn bộ tham chiếu trong các tài liệu sản phẩm có thể sửa — AGENTS.md, MODULE_PLAN.md, INDEX.md, KNOWLEDGE_BASE.md — để không còn tham chiếu tên tệp dài cũ, mọi tuyên bố nguồn uy quyền trỏ đúng tên chuẩn, và tài liệu v1.0 kế thừa (`docs/AI QA Test Studio — Tài Liệu Thiết Kế & Triển Khai Chi Tiết (Python + Rust).markdown`) chỉ được nhắc tới với nhãn lịch sử "v1.0 đã bị v2.0 thay thế".

## Business Intent

Tên tài liệu là định danh chung cho con người và AI agent (RAG/FTS5/MCP); tham chiếu tên cũ làm lệch nguồn tra cứu và trích dẫn SDLC. Chuẩn hoá tên giúp chỉ mục, module plan và AGENTS.md luôn resolve về đúng một nguồn đặc tả, giảm rủi ro module M-002..M-007 đọc nhầm phiên bản cũ khi thực thi.

## Flow Summary

Main: (1) quét grep tên tệp dài cũ trên toàn bộ tài liệu sản phẩm ngoài docs/intel/ → (2) đối chiếu 4 tài liệu AGENTS.md, MODULE_PLAN.md, INDEX.md, KNOWLEDGE_BASE.md: mọi tuyên bố nguồn trỏ `docs/MASTER_SPECIFICATION.md` → (3) kiểm tra nhãn lịch sử cho tài liệu v1.0 kế thừa → (4) cập nhật mục gap #7 trong INDEX.md §4.1 ghi nhận Q-08 đã thực thi. Alternate: gặp tham chiếu tên cũ → sửa về tên chuẩn; tài liệu nhắc tới bản v1.0 → giữ kèm nhãn "đã bị v2.0 thay thế". Error: tham chiếu trong docs/intel/ hoặc tiêu đề H1 bên trong MASTER_SPECIFICATION.md → ngoài phạm vi, bỏ qua có ghi chú.

## Acceptance Criteria

- AC-1 (Must): Given đặc tả đã đổi tên thành `docs/MASTER_SPECIFICATION.md` (Q-08, commit b209f57d5), when quét toàn bộ tài liệu sản phẩm ngoài docs/intel/, then AGENTS.md, MODULE_PLAN.md, INDEX.md, KNOWLEDGE_BASE.md không còn tham chiếu tên tệp dài cũ của đặc tả hiện hành và `docs/MASTER_SPECIFICATION.md` là tên duy nhất được dùng — Nguồn: §13 Q-08 "Tên file chuẩn là **`docs/MASTER_SPECIFICATION.md`** (đổi tên thực thi ở M-001 F-001 kèm quét tham chiếu)"; AGENTS.md "mọi tham chiếu mới phải trỏ tên này, không dùng lại tên tệp dài cũ".
- AC-2 (Must): Given tuyên bố nguồn uy quyền trong 4 tài liệu (AGENTS.md dòng 6, MODULE_PLAN.md dòng 5, INDEX.md dòng 6, KNOWLEDGE_BASE.md dòng 11), when kiểm tra từng tuyên bố, then mỗi tuyên bố trỏ đúng `docs/MASTER_SPECIFICATION.md` — Nguồn: AGENTS.md "Nguồn uy quyền: `docs/MASTER_SPECIFICATION.md` (đã đổi tên theo quyết định Q-08)"; MODULE_PLAN §4 "Q-08 | Đặc tả tên chuẩn `docs/MASTER_SPECIFICATION.md` (đã thực thi)".
- AC-3 (Must): Given tài liệu v1.0 kế thừa vẫn nằm trong docs/, when tài liệu sản phẩm nào nhắc tới nó, then ghi rõ là bản v1.0 đã bị v2.0 thay thế và chỉ giữ để đối chiếu lịch sử, không bị nhầm là đặc tả hiện hành — Nguồn: INDEX.md "Đặc tả v1.0 sơ khai — đã bị v2.0 thay thế về nội dung, giữ để đối chiếu lịch sử"; KNOWLEDGE_BASE.md "là bản sơ khai, đã bị v2.0 thay thế về nội dung".
- AC-4 (Should): Given mục gap #7 trong INDEX.md §4.1 (dòng 202) còn ghi "Không nhất quán tên tài liệu gốc ... cần đặt đúng khi tạo repo", when quét tham chiếu hoàn tất, then mục này được cập nhật hoặc đánh dấu đã xử lý bởi Q-08 [derived: bất nhất tên đã hết trên đĩa từ commit b209f57d5 — hoàn thiện quét tham chiếu].

## In Scope

- Quét và sửa tham chiếu tên đặc tả trong AGENTS.md, MODULE_PLAN.md, INDEX.md, KNOWLEDGE_BASE.md (tài liệu sản phẩm, không thuộc docs/intel/).
- Xác nhận tên chuẩn `docs/MASTER_SPECIFICATION.md` là tên duy nhất được tham chiếu.
- Gán nhãn lịch sử cho mọi tham chiếu tới tài liệu v1.0 kế thừa.
- Cập nhật mục gap #7 trong INDEX.md §4.1.

## Out of Scope

- docs/intel/** (ai-kit sở hữu, không sửa tay).
- Thay đổi tiêu đề H1 bên trong MASTER_SPECIFICATION.md.
- Đổi tên tệp đặc tả (đã hoàn tất ở commit b209f57d5).
- Xoá tài liệu v1.0 kế thừa (giữ để đối chiếu lịch sử).
- Sửa nội dung kỹ thuật của đặc tả v2.0.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư phát triển (repo owner) | repo-write | Chạy quét, sửa tham chiếu trong tài liệu sản phẩm |
| AI agent lane (SDLC) | pipeline | Ghi trong phạm vi feature-brief đã phân công |
| Người dùng cuối | none | Không tham gia — Q-04 một người dùng local, không auth/RBAC |

## Entities

Không có entity runtime; đối tượng thao tác là tài liệu markdown trong docs/ (tên tệp đặc tả + tham chiếu chéo giữa tài liệu).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Tên đặc tả chuẩn duy nhất là `docs/MASTER_SPECIFICATION.md`; mọi tham chiếu mới dùng tên này; tài liệu v1.0 kế thừa chỉ nhắc kèm nhãn "đã bị v2.0 thay thế" | F-001 | §13 Q-08, AGENTS.md, INDEX.md |

## Testing Strategy

(populated by qa stage)
