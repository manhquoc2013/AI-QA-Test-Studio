---
id: F-002
name: Architecture Decision Records (ADR-007 no-AutoGen)
slug: adr-records
module-id: M-001
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:08:28Z
last-updated: 2026-12-07T11:29:51Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - docs/adr/ADR-007-no-autogen.md
  - docs/INDEX.md
  - docs/modules/M-001-foundation/test/test_m001_acceptance.py
---

# Feature: Architecture Decision Records (ADR-007 no-AutoGen)

## Description

Ghi nhận chính thức quyết định kiến trúc "không AutoGen" vào `docs/adr/ADR-007-no-autogen.md` — tệp đang được AGENTS.md và MODULE_PLAN.md tham chiếu nhưng chưa tồn tại trong workspace. Nội dung ADR chốt: bỏ AutoGen (D-02); điều phối bằng `AgentRuntime` nội bộ gồm 4 vai Orchestrator/TestArchitect/BrowserCoder/RunnerHealer với `TaskStep` DAG; giao tiếp giữa agent qua SOP JSON Artifact; gọi LLM qua adapter OpenAI-compatible (Q-02/Q-03). Kèm theo: cập nhật tham chiếu trong AGENTS.md/MODULE_PLAN.md để resolve tới tệp mới và sửa các mô tả còn ghi AutoGen là công nghệ điều phối của v2.0.

## Business Intent

AutoGen đã bị archive; phụ thuộc thư viện điều phối ngoài gây rủi ro bảo trì và khó debug/replay từng step. ADR-007 là nguồn sự thật để mọi module sau (M-003..M-006) không quay lại dùng AutoGen, đồng thời dứt điểm trạng thái tham chiếu mồ côi đang làm hỏng tính toàn vẹn tài liệu (AGENTS.md tự ghi chú tệp chưa tồn tại).

## Flow Summary

Main: (1) tổng hợp nội dung quyết định từ §13 Q-02/Q-03 và MODULE_PLAN §4 D-02 → (2) tạo thư mục docs/adr/ và tệp ADR-007-no-autogen.md gồm quyết định, ngữ cảnh, hệ quả, trạng thái Accepted và nguồn quyết định → (3) cập nhật AGENTS.md (dòng 36, gỡ ghi chú "chưa tồn tại") và MODULE_PLAN.md (§4, §6) → (4) sửa mô tả v2.0 trong INDEX.md (dòng 20). Alternate: ADR đã tồn tại → chỉ cập nhật tham chiếu cho khớp. Error: nguồn còn đoạn nói về AutoGen (kho knowledges/AutoGen) → giữ nguyên làm tài liệu tham khảo, không nhập sản phẩm; nội dung mâu thuẫn → ưu tiên Q-02 §13 và ghi chú khác biệt.

## Acceptance Criteria

- AC-5 (Must): Given thư mục docs/adr/ hiện chưa tồn tại trong workspace, when hoàn tất feature, then tệp `docs/adr/ADR-007-no-autogen.md` tồn tại và đọc được — Nguồn: MODULE_PLAN §6 "`docs/adr/ADR-007-no-autogen.md` (AGENTS.md tham chiếu) | Chưa tạo — thuộc M-001/F-002"; AGENTS.md "ADR-007-no-autogen.md **chưa tồn tại** ... việc viết ADR thuộc M-001/F-002".
- AC-6 (Must): Given ADR-007, when đọc nội dung, then ghi đầy đủ: bỏ AutoGen; `AgentRuntime` nội bộ; 4 vai `Orchestrator/TestArchitect/BrowserCoder/RunnerHealer` + `TaskStep` DAG sau interface `AgentRuntime`; giao tiếp qua SOP JSON Artifact; adapter OpenAI-compatible — Nguồn: §13 Q-02 "**Bỏ AutoGen**; giữ 4 vai (`Orchestrator/TestArchitect/BrowserCoder/RunnerHealer`) + `TaskStep` DAG sau interface `AgentRuntime`, giao tiếp qua SOP JSON Artifact"; Q-03 "Adapter **OpenAI-compatible**"; MODULE_PLAN §4 Q-02 "**Bỏ AutoGen** — `AgentRuntime` nội bộ, 4 vai + `TaskStep` DAG, giao tiếp qua SOP JSON".
- AC-7 (Must): Given tham chiếu ADR-007 trong AGENTS.md (dòng 36) và MODULE_PLAN.md (§4 D-02 "Không AutoGen (`AgentRuntime` nội bộ), xem ADR-007"), when kiểm tra, then cả hai tham chiếu resolve tới tệp vừa tạo và ghi chú "chưa tồn tại" trong AGENTS.md được gỡ — Nguồn: MODULE_PLAN §4 D-02, §6.
- AC-8 (Should): Given mô tả kiến trúc v2.0 trong INDEX.md dòng 20 còn ghi "Python (AutoGen multi-agent + FastAPI)", when quét hoàn tất, then mô tả được sửa theo Q-02 (`AgentRuntime` nội bộ, không AutoGen) [derived: khuyết tật liền kề phát hiện khi BA đối chiếu INDEX.md với Q-02/D-02].
- AC-9 (Must): Given ADR-007, when đọc mục trạng thái và nguồn, then ghi trạng thái "Accepted" và dẫn nguồn Q-02 (§13), D-02 (AGENTS.md) [derived: quy ước ADR — workspace chưa có template ADR, lấy theo thực hành ADR chuẩn].

## In Scope

- Tạo tệp docs/adr/ADR-007-no-autogen.md với đủ quyết định, ngữ cảnh, hệ quả, trạng thái, nguồn.
- Cập nhật tham chiếu trong AGENTS.md và MODULE_PLAN.md.
- Sửa mô tả AutoGen trong INDEX.md (dòng 20).
- Trích dẫn nguồn Q-02/Q-03/D-02.

## Out of Scope

- Tạo ADR khác ngoài ADR-007.
- Sửa lại §5/§13 của đặc tả.
- Thay đổi mã điều phối thực tế (thuộc M-003 về sau).
- Xoá hoặc đổi tên knowledges/AutoGen (kho tham khảo, D-10).
- Phát minh nội dung cho D-01/D-03/D-06/D-07/D-09/D-11.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Chủ dự án (business-owner) | owner | Chốt nội dung và phạm vi quyết định ADR |
| Kỹ sư phát triển (repo owner) | repo-write | Viết ADR, cập nhật tham chiếu tài liệu |
| AI agent lane (SDLC) | pipeline | Ghi trong phạm vi feature-brief |
| Người dùng cuối | none | Không tham gia — Q-04 một người dùng local, không auth/RBAC |

## Entities

Không có entity runtime; artifact: 1 tệp ADR mới + 3 tài liệu được cập nhật tham chiếu (AGENTS.md, MODULE_PLAN.md, INDEX.md).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-2 | Không AutoGen trong sản phẩm — AgentRuntime nội bộ, 4 vai + TaskStep DAG, SOP JSON Artifact, adapter OpenAI-compatible | F-002 | §13 Q-02/Q-03, MODULE_PLAN §4 D-02 |
| BR-3 | knowledges/AutoGen chỉ để đọc tham khảo, không import, không copy | F-002 | AGENTS.md D-10, §13 Q-09 |

## Testing Strategy

(populated by qa stage)
