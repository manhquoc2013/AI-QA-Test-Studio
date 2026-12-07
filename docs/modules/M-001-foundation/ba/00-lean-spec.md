---
module: M-001
stage: engineering-business-analyst
output: lean
source: MASTER_SPECIFICATION §9/§11/§13 (Q-02/Q-03/Q-08/Q-09/Q-10), MODULE_PLAN §3/§4/§5/§6, AGENTS.md (KB-014/D-02/D-10), TRI-1796638833669-085e
features: F-001, F-002, F-003, F-004
---
# Lean Spec — M-001 Foundation & Repository Skeleton
## Scope & Non-Goals
Scope: F-001 quét tham chiếu tên đặc tả (Q-08; đổi tên đã xong ở commit b209f57d5, quét 4 tài liệu AGENTS.md/MODULE_PLAN.md/INDEX.md/KNOWLEDGE_BASE.md); F-002 tạo docs/adr/ADR-007-no-autogen.md + resolve tham chiếu đang mồ côi; F-003 xác minh scripts/check_layers.py (đã có; exit 0/1); F-004 xác minh bộ xương monorepo 7 cây theo KB-014 + knowledges/ reference-only. Đã tồn tại trên đĩa: tên chuẩn, check_layers.py, 7 cây (thêm crates/qa-supervisor chưa có trong bản đồ).
Non-goals: sửa docs/intel/** và _state.md (ai-kit-owned); đổi H1 bên trong MASTER_SPECIFICATION.md; sửa §5/§13; xoá tài liệu v1.0 kế thừa (giữ đối chiếu lịch sử); xoá knowledges/AutoGen; dùng AutoGen (D-02); mở rộng check_layers sang apps//crates/ hay CI; nội dung bên trong M-002..M-007.
## Actors & Flows
Actors: Kỹ sư phát triển (repo owner) — chạy script, cập nhật tài liệu; Chủ dự án — chốt nội dung ADR và số phận qa-supervisor; AI agent lane (SDLC) — xác minh gate; người dùng cuối — không tham gia (Q-04: một người dùng local, không auth/RBAC).
F-001: grep tên cũ ngoài docs/intel/ → 4 tài liệu chỉ trỏ docs/MASTER_SPECIFICATION.md → nhãn lịch sử cho v1.0 kế thừa → cập nhật gap #7 INDEX.md. Alternate: gặp tên cũ → sửa về tên chuẩn. Error: tham chiếu trong docs/intel/ → bỏ qua.
F-002: tổng hợp Q-02/Q-03/D-02 → tạo docs/adr/ADR-007-no-autogen.md (quyết định + ngữ cảnh + hệ quả, Accepted) → resolve tham chiếu AGENTS.md/MODULE_PLAN.md → sửa INDEX.md dòng 20. Alternate: ADR đã có → chỉ cập nhật tham chiếu. Error: mâu thuẫn nguồn → ưu tiên Q-02 §13.
F-003: `python scripts/check_layers.py` từ gốc repo → quét app/*.py bằng AST → OK exit 0 | FAIL exit 1 (in file:line). Alternate: vi phạm knowledges/cross-import → exit 1. Error: thiếu app/ → FAIL exit 1.
F-004: đối chiếu 7 cây với KB-014 → kiểm tra tầng (Cargo members ⊆ crates/, services/, apps/) → knowledges/ vắng trong mọi manifest → check_layers exit 0. Alternate: cây thừa đúng tầng → cập nhật bản đồ. Error: thiếu cây → tạo theo §9; manifest import knowledges → gỡ (D-10).
## Acceptance Index (id gốc trong feature-brief; edge = cạnh theo taxonomy)
### F-001 (AC-1..AC-4)
AC-1 (Must) — hạnh phúc: 4 tài liệu chỉ dùng tên chuẩn, 0 tham chiếu tên cũ. · AC-2 (Must) — oracle: tuyên bố nguồn trỏ đúng tên. · AC-3 (Must) — boundary (trùng tên tài liệu): v1.0 luôn gắn nhãn lịch sử. · AC-4 (Should) — repeat: gap #7 INDEX.md ghi nhận Q-08 đã xong.
### F-002 (AC-5..AC-9)
AC-5 (Must) — hạnh phúc: ADR-007 tồn tại. · AC-6 (Must) — dữ liệu: nội dung đủ 5 điểm Q-02/Q-03. · AC-7 (Must) — hạnh phúc: tham chiếu resolve, gỡ ghi chú "chưa tồn tại". · AC-8 (Should) — sai-target: INDEX.md dòng 20 bỏ mô tả AutoGen. · AC-9 (Must) — policy: trạng thái Accepted + nguồn Q-02/D-02.
### F-003 (AC-10..AC-13)
AC-10 (Must) — hạnh phúc/oracle: exit 0 trên cây sạch. · AC-11 (Must) — boundary D-10: import knowledges → exit 1. · AC-12 (Must) — boundary: cross-import ngoài app/ → exit 1. · AC-13 (Must) — repeat: 2 lần chạy exit 0, read-only, GĐ1 không hồi quy.
### F-004 (AC-14..AC-17)
AC-14 (Must) — hạnh phúc: đủ 7 cây theo KB-014. · AC-15 (Must) — boundary tầng: members đúng tầng, cây thừa đúng tầng. · AC-16 (Must) — policy D-10: knowledges/ vắng trong manifest + check_layers 0. · AC-17 (Should) — repeat: bản đồ KB-014 khớp đĩa (qa-supervisor).
## Cross-feature Business Rules & NFRs
BR-1: Tên đặc tả chuẩn duy nhất `docs/MASTER_SPECIFICATION.md`; mọi tham chiếu mới dùng tên này; tài liệu v1.0 kế thừa chỉ nhắc kèm nhãn "đã bị v2.0 thay thế" (Q-08; AGENTS.md; INDEX.md). [F-001]
BR-2: Không AutoGen — AgentRuntime nội bộ, 4 vai + TaskStep DAG, SOP JSON Artifact, adapter OpenAI-compatible (Q-02/Q-03; MODULE_PLAN §4 D-02). [F-002]
BR-3: knowledges/ chỉ tham khảo; không import, không copy, không khai báo trong manifest sản phẩm (D-10/Q-09). [F-002, F-003, F-004]
BR-4: Mọi import trong services/agent-orchestrator/app/ phải resolve về app.*, relative, stdlib hoặc third-party; exit 0/1 là hợp đồng (check_layers docstring). [F-003]
BR-5: Bố cục theo KB-014 + §9; mỗi tầng một công cụ build riêng (cargo/python/npm) (AGENTS.md). [F-004]
NFR-1 Maintainability (bất biến tầng): check_layers exit 0 trên mọi cây sạch kể cả sau GĐ1 (AGENTS.md; AC-10/AC-13).
NFR-2 Consistency (truy vết tài liệu): 0 tham chiếu tên cũ trong 4 tài liệu sản phẩm; 100% tham chiếu ADR-007 resolve (Q-08; AC-1/AC-7).
NFR-3 Legal/Integrity (ranh giới tham khảo): 0 manifest/import sản phẩm chạm knowledges/ (D-10/Q-09; AC-11/AC-16).
NFR-4 Process (không hồi quy giai đoạn): script read-only, không làm bẩn git status; nghiệm thu GĐ1 không bị ảnh hưởng (Q-10; §3 GĐ1; AC-13).
## Constraints & Boundaries
- Baseline Phase-1: AC xác minh artefact đã có trên đĩa (tên chuẩn, check_layers.py, 7 cây); công việc tạo mới chỉ là ADR-007 + cập nhật tham chiếu (F-002).
- Boundary BA: chỉ docs/modules/M-001-foundation/** (4 feature-brief + ba/00-lean-spec.md); việc sửa AGENTS.md/MODULE_PLAN.md/INDEX.md/KNOWLEDGE_BASE.md là công việc dev wave, BA chỉ định AC.
- D-01/D-03/D-06/D-07/D-09/D-11: không có nội dung trong workspace (MODULE_PLAN §5) — ghi nhận open gap, không bịa nội dung.
- docs/intel/** và H1 trong MASTER_SPECIFICATION.md còn chứa tên cũ: ai-kit-owned / ngoài phạm vi quét (chỉ ghi chú).
## Open Decisions
- Giữ hay bỏ crates/qa-supervisor (có trong Cargo members, vắng trong KB-014). Owner: project lead (AC-17 chỉ yêu cầu bản đồ khớp đĩa).
- Tiêu đề H1 bên trong MASTER_SPECIFICATION.md còn mang tên dài cũ. Owner: project lead.
- Nội dung D-01/D-03/D-06/D-07/D-09/D-11 chưa tồn tại trong workspace. Owner: project lead (đã nêu tại MODULE_PLAN §5).
