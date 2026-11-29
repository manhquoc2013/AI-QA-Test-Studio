# SDLC WORKSPACE — AI QA Test Studio

> Không gian SDLC của dự án: thư mục/tệp nào đại diện cho giai đoạn nào, `_state.md` có hợp đồng gì, và cách tiến một module qua pipeline.
> Kế hoạch triển khai: `docs/MODULE_PLAN.md`. Đặc tả kỹ thuật: MS v2.0 trong `docs/`.

---

## 1. Cấu trúc hiện có

```text
docs/
├── SDLC_WORKSPACE.md                     ← tệp này: quy ước & cách vận hành
├── MODULE_PLAN.md                        ← kế hoạch (8 module · 27 feature · 4 giai đoạn)
├── intel/README.md                       ← vùng tri thức dẫn xuất (công cụ ghi, không sửa tay)
├── AI QA TEST STUDIO … MASTER SPECIFICATION   ← nguồn uy quyền v2.0.0-DETAILED
├── AI QA Test Studio — Tài Liệu Thiết Kế …     ← v1.0, chỉ để đối chiếu
└── modules/
    ├── M-001-nen-tang-monorepo/_state.md
    ├── M-002-luu-tru-va-mo-hinh-sop/_state.md
    ├── M-003-bao-mat-outbound/_state.md
    ├── M-004-tiep-nhan-va-chunking/_state.md
    ├── M-005-dich-vu-orchestrator/_state.md
    ├── M-006-lop-mcp-runtime/_state.md
    ├── M-007-self-healing-va-bang-chung/_state.md
    └── M-008-desktop-app-tauri/_state.md
```

Ngoài `docs/`: `INDEX.md` (điều hướng tri thức), `KNOWLEDGE_BASE.md` (KB-001..KB-120), `knowledges/` (20 repo tham khảo — chỉ đối chiếu, không import vào sản phẩm).

## 2. Ánh xạ giai đoạn SDLC → thư mục/tệp

| Giai đoạn | Sản phẩm nằm ở | Ghi ở `_state.md` |
|---|---|---|
| 0. Intake / đặc tả | MS v2.0, `KNOWLEDGE_BASE.md`, `docs/MODULE_PLAN.md` | `current-stage: intake` |
| 1. Phân tích (BA) | `_features/<F>/feature-brief.md` — *Description / Business Intent / Acceptance Criteria* | `current-stage: ba` |
| 2. Thiết kế (SA, tech-lead) | `_feature.md` — *Entities / Business Rules*; ADR ở `docs/adr/` | `sa` → `tech-lead` |
| 3. Triển khai | mã nguồn theo monorepo KB-014 (`apps/`, `crates/`, `services/`) | `dev-wave-1` |
| 4. Kiểm thử | `docs/modules/<module>/qa/` | `qa-wave-1` |
| 5. Rà soát | `docs/reviews/` | `reviewer` |
| 6. Nghiệm thu & phát hành | `_evidence.json` của module + release notes | `verified → accepted → released` |

## 3. Vòng đời trạng thái

Trạng thái **không viết tay** — suy ra từ bằng chứng trên đĩa:

```text
proposed → in_design → in_development → verified → accepted → released
                                       overlay: blocked / deprecated (viết tay, kèm lý do)
```

Module chỉ lên bậc khi bằng chứng của bậc đó tồn tại, và tụt xuống khi bằng chứng mất. Tạo tệp không làm module "tiến"; chạy đúng giai đoạn mới làm.

## 4. Hợp đồng `_state.md`

Mỗi module có đúng một tệp ở `docs/modules/<module-id>-<slug>/_state.md`: YAML frontmatter + thân Markdown.

| Trường | Ý nghĩa |
|---|---|
| `feature-id` / `feature-name` | `M-00N` và tên người đọc |
| `pipeline-type` | `sdlc` |
| `status` | trạng thái suy ra (§3); giá trị khởi tạo `proposed` |
| `depends-on` / `blocked-by` | module phụ thuộc — cơ sở để biết module nào chạy song song được |
| `current-stage` | giai đoạn đang đứng |
| `stages-queue` | giai đoạn còn lại: `ba → sa → tech-lead → dev-wave-1 → qa-wave-1 → reviewer` |
| `completed-stages` | giai đoạn đã xong, kèm verdict + thời điểm |
| `docs-path` / `intel-path` | nơi chứa tài liệu module và tri thức dẫn xuất |
| `version` | tăng khi cấu trúc tệp đổi |

Thân tệp giữ 4 mục bắt buộc: **Business Goal**, **Stage Progress** (bảng #/Stage/Agent/Verdict/Artifact/Date), **Next Action**, **Active Blockers**. Không mục nào để trống mà không ghi "none".

## 5. Feature

Khi module vào giai đoạn BA, mỗi feature nhận thư mục riêng:

```text
docs/modules/M-00N-<slug>/_features/F-0NN-<feature-slug>/feature-brief.md
```

Frontmatter: `id`, `name`, `slug`, `module-id`, `status`, `classification`, `priority`. Thân: *Description · Business Intent · Flow Summary · Acceptance Criteria · In Scope · Out of Scope · Roles + Permissions · Entities · Business Rules · Testing Strategy*. Phần chưa có nội dung để nguyên marker `[CẦN BỔ SUNG …]` — không viết suy diễn mà không gắn cờ.

> Ở bản kế hoạch này, danh sách feature/task nằm trong `docs/MODULE_PLAN.md` §4. Thư mục `_features/` được tạo ở bước scaffold khi module vào pipeline, để đặc tả đã chốt là nguồn duy nhất của nội dung feature.

## 6. Vận hành

Workspace dùng bộ công cụ **ai-kit SDLC** — cũng là thứ SDLC Studio đọc để vẽ bảng. Hai cách tương đương: bấm nút trên bảng SDLC Studio, hoặc yêu cầu agent chạy lệnh tương ứng.

| Việc cần làm | Lệnh (qua công cụ SDLC) |
|---|---|
| Kiểm tra cấu trúc | `ai-kit sdlc verify --scopes all` |
| Xem module/feature + trạng thái | `ai-kit sdlc query --preset module-status-summary` |
| Tạo `_features/` cho một module | `ai-kit sdlc scaffold --scope feature --module M-00N` |
| Module nào chạy song song được | `ai-kit sdlc query --preset modules-ready-set` |
| Giữ module cho một phiên | `ai-kit sdlc claim pick --module M-00N` |

Nguyên tắc: **không sửa tay** cột trạng thái hay `docs/intel/` — đó là dữ liệu dẫn xuất; chỉ sửa nguồn rồi để công cụ tính lại.

## 7. Việc còn thiếu của không gian này

1. `_features/` chưa scaffold — chạy `scaffold --scope feature` cho từng module khi vào BA.
2. `docs/intel/` chưa có projection — dựng khi công cụ SDLC chạy lần đầu trên workspace.
3. Chưa có `AGENTS.md` gốc repo — chốt toolchain ở M-001 F-001 rồi ghi lệnh build/test/lint thật (hiện chưa có mã nên chưa có lệnh để ghi).
4. `docs/adr/`, `docs/contracts/`, `docs/reviews/` sẽ do task tương ứng tạo (M-001 F-002, M-005 F-016, M-007 F-023) — không tạo rỗng trước.
