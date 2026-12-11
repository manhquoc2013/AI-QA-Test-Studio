# MODULE_PLAN — AI-QA-Test-Studio

> Kế hoạch triển khai: ánh xạ 7 module / 25 feature MVP (GĐ0–GĐ4) về 4 giai đoạn của đặc tả,
> thứ tự phụ thuộc, và chỉ mục tiêu chí nghiệm thu; §1.1 ghi lộ trình tiếp nối P0–P5 (M-008..M-014),
> §1.2 ghi lộ trình P6 (M-015..M-020, đăng ký 2026-12-10; M-015 released, M-016..M-020 còn lại).
> **Nguồn uy quyền:** `docs/MASTER_SPECIFICATION.md` (v2.0.0-DETAILED — §4 schema, §5 agent,
> §6 self-healing, §7 bảo mật, §8 UI, §9 cấu trúc repo, §10 giao thức, §11 lộ trình,
> §12 checklist, §13 nhật ký quyết định).
> **Trạng thái SDLC (nguồn máy đọc):** `docs/modules/M-NNN-*/_state.md` +
> `docs/modules/M-NNN-*/_features/F-NNN-*/feature-brief.md`; đọc qua `ai-kit sdlc query`.
> Tài liệu này KHÔNG phải nguồn trạng thái — chỉ là kế hoạch. Trạng thái do `ai-kit` quản lý.

Sinh ngày 2026-11-30 (sau khi scaffold M-001..M-007 / F-001..F-025).

---

## 1. Ánh xạ module → giai đoạn

| Module | Tên | Feature | Giai đoạn (spec §11) |
|---|---|---|---|
| M-001 | Foundation & Repository Skeleton | F-001..F-004 | GĐ0 — trước mọi giai đoạn |
| M-002 | Core Storage (SQLite WAL + FTS5) | F-005..F-007 | GĐ1 |
| M-003 | Security & Document Ingestion | F-008..F-011 | GĐ1 |
| M-004 | Agent Runtime & TestArchitect | F-012..F-015 | GĐ1 |
| M-005 | Rust MCP Servers & IPC Contract | F-016..F-018 | GĐ2 |
| M-006 | Browser Automation & Self-Healing | F-019..F-022 | GĐ2 (F-019, F-020) → GĐ3 (F-021, F-022) |
| M-007 | Tauri Desktop UI & Supervisor | F-023..F-025 | GĐ4 |

### 1.1 Lộ trình sau v1.0.0 — P0–P5 (đăng ký 2026-12-08)

Số hiệu module dịch từ bản đề xuất `reports/s-2eed5c7abd90-a974bd9c2ac9/DE-XUAT-toi-uu-sdlc-agent-va-tu-sinh-test.md`
(đề xuất ghi M-008..M-013). P0 được đăng ký thành `M-009`; P1–P5 dịch thành `M-010..M-014`. Phạm vi
"Campaign & Verdict" mà đề xuất không có (phát sinh từ intake của phiên cũ) được gộp vào `M-013` thành
F-052/F-053, vì folder `M-008-campaign-verdict` chỉ tồn tại trên nhánh chết `ses_dab92c…` và
`ai-kit-scaffold` trả `MCP_E_ID_COLLISION` khi đăng ký lại trong cây này. Kế hoạch chi tiết từng feature,
cổng đo được và điều kiện vào/ra: `reports/s-1468b6e3801b-c75424ccd80b/KE-HOACH-trien-khai-P1-P5-va-dang-ky-SDLC.md`.

| Module | Tên | Feature | Giai đoạn | Phụ thuộc | Trạng thái |
|---|---|---|---|---|---|
| M-009 | Runtime Platform | F-026..F-029 | P0 | M-002, M-005 | **released** `da8b767b8` (2026-12-09) |
| M-010 | Page Analysis & SiteModel | F-030..F-035 | P1 | M-009 | **released** `3e1b47044` (2026-12-09) — đã có trên `main` |
| M-011 | Artifact Generation | F-036..F-040 | P2 | M-010 | **released** `a8c2a85d1` (2026-12-09); gate white-box chạy lại 2026-12-10 (`ai-kit sdlc gate --module M-011 --scope white_box`, 50 passed) |
| M-012 | Account & Test Data | F-041..F-044 | P3 | M-011 | **released** `428532f80` (2026-12-09) |
| M-013 | Execution & Healing | F-045..F-047, F-052..F-053 | P4 | M-012 | **released** `b00b5f6fa` (2026-12-09); nhánh release không land vào `main` — code phục hồi ở `132e96688`, gate ghi lại ở `64d8fd083` |
| M-014 | Extension Platform | F-048..F-051 | P5 | M-011, M-013 | **released** `1d9a6dd20` (2026-12-09) |

M-009..M-014 đều đã đóng stage và release; nợ kỹ thuật còn lại của từng module nằm trong
`docs/modules/M-NNN-*/issues/` (riêng M-014: `issues/RISK-open-residuals.md`).

`proposed` = đã có record SDLC nhưng **chưa mở stage nào**: ràng buộc 2026-12-08 là không tạo module
`in-progress` khi chưa có code thực tế bắt đầu. F-052/F-053 là phạm vi Campaign & Verdict (campaign
lifecycle + verdict/machine checks); F-024/F-025 đã thuộc M-007, F-026..F-029 thuộc M-009 nên phạm vi
này không thể giữ id cũ.

### 1.2. Lộ trình P6 — cấu hình, mô hình, reasoning, MCP/skill và UX/UI (đăng ký 2026-12-10)

Sáu tính năng được yêu cầu ngày 2026-12-10 tách thành 6 module `M-015..M-020` / 20 feature
`F-054..F-073`, chạy 5 đợt theo file-disjoint. Kế hoạch chi tiết:
`reports/s-8fe2ad1ed3fc-272443114a54/ke-hoach-sdlc-p6-cau-hinh-va-ux.md`; đăng ký feature, schema v6,
hợp đồng API và acceptance seed: `reports/s-8fe2ad1ed3fc-272443114a54/phu-luc-p6-dang-ky-module-feature.md`.
Trạng thái đo tại projection 2026-12-10 (14 module verified / 5 proposed, 56 feature verified / 17 proposed).

| Module | Tên | Feature | Đợt | Phụ thuộc | Trạng thái |
|---|---|---|---|---|---|
| M-015 | Configuration Core | F-054..F-056 | P6.1 | M-002, M-009 | **released** `90cd51d0e` (2026-12-10) — 10 stage Pass, white-box gate xanh, không có known defect |
| M-016 | Model Connections | F-057..F-060 | P6.2 | M-015, M-004 | proposed — record đã mint, chưa chạy stage nào |
| M-017 | Adaptive Reasoning | F-061..F-063 | P6.3 | M-016, M-004 | proposed — chưa chạy stage nào |
| M-018 | MCP Connections & Policies | F-064..F-066 | P6.2 | M-015, M-014 | proposed — chưa chạy stage nào |
| M-019 | Skill Packages | F-067..F-069 | P6.3 | M-015, M-014, M-018 | proposed — chưa chạy stage nào |
| M-020 | Workbench UX & Configuration Center | F-070..F-073 | P6.1–P6.4 | M-007, M-015..M-019 | proposed — record đã mint; code P6.0 đã land trước pipeline (xem đối chiếu bên dưới) |

Nguyên tắc: một settings store có kiểu (`app_settings`, ladder v6 — bước migration duy nhất của P6) làm
nền chung; secret chỉ là tham chiếu `$secret` (`keyring://`, `env://`); provider/binding/policy là giá trị
JSON có schema nên không module nào khác chạm `migrations.py`. P6.0 phải chốt ADR-014 (shell: rail +
topbar + 3 pane) và sửa §8/F-023 AC cùng `apps/desktop-ui/tests/app_shell.test.ts` trước khi M-020 viết
code. Đăng ký module/feature qua `ai-kit-scaffold` ở seat điều phối, không chạy qua shell.

**Trạng thái P6.0 (chốt 2026-12-10):** ADR-014..ADR-017 đã Accepted; §8 + F-023 AC-1 đã sửa (rail + topbar +
3 pane, Settings là popup); `apps/desktop-ui/src/styles/tokens.css` + shell + popup settings + catalog
provider đã land; `app/agents/complexity.py` chọn mức suy nghĩ tự động, adapter nhận `reasoning_effort`
(ADR-016). **Đăng ký xong**: M-015..M-020 + F-054..F-073 đã được mint qua `ai-kit-scaffold` trong lane
sdlc-studio (`docs/intel/_intake/LANE-1796881593378-72e4.json`).

**Trạng thái P6 (đo 2026-12-10, `scripts/rebuild-projection.ps1`, `rebuilt_at` 08:35:25Z):** projection
**19 module / 73 feature** = 14 verified + 5 proposed, 56 verified + 17 proposed; không stage nào đang chạy;
`main` ở `d74ecc869`. M-015 Configuration Core **đã release** (`90cd51d0e`) và land `main`. Việc còn lại là
P6.2–P6.4 (M-016..M-020). Thứ tự chạy được ngay: **M-016 và M-018 song song** (cùng phụ thuộc M-015,
file-disjoint: `services/**` provider/binding vs `app/mcp/**` policy), rồi M-017 (cần M-016) và M-019
(cần M-018), M-020 sau cùng vì phụ thuộc cả năm.

**Code trước pipeline của M-020 (đối chiếu 2026-12-10, trước khi mở P6.1):** phần P6.0 đã land nằm trong
scope F-070/F-071 nhưng **chưa qua stage nào**, nên record vẫn `proposed`. Đã đáp ứng: F-070 đủ 12 primitive
+ một tầng token `--theme-*` (`node scripts/check-tokens.mjs` xanh: 0 colour literal ngoài `tokens.css`,
contrast 4.88–17.63:1 ở cả hai theme, 6 component cũ đã chuyển sang primitive); F-071 có shell rail 56px +
topbar 48px + 3 pane (280/1fr/340), Settings là popup có focus trap + Esc, responsive 1200/1024/760, rail
đứng trước topbar trong DOM. Còn thiếu/lệch: `app.windows` + min 1100×720 trong `src-tauri/tauri.conf.json`
(hiện không có mục `windows` nào), Ctrl/Cmd+K command palette, project switcher thật (đang là `<span>`
"Chưa chọn dự án"), control chuyển theme (`data-theme` không được set ở đâu — dark chỉ theo OS), và việc
dùng lại primitive trong `App.tsx` (tab strip tự viết bằng inline style) và `SettingsDialog.tsx` (tự định
nghĩa `Field` thay vì import từ `src/ui`); `Tabs`/`Card`/`Table`/`Dialog`/`Switch`/`Select` hiện chưa được
dùng ở đâu. BA/design của M-020 phải tính các phần này là "đã có" thay vì làm lại. Chi tiết từng mục:
`reports/s-d8891c34ee47-d55337f12e0e/doi-chieu-M-020-code-voi-F-070-F-071.md`.

## 2. Thứ tự phụ thuộc

```text
M-001 foundation
  └── M-002 core-storage
        ├── M-003 security-ingestion
        │     └── M-004 agent-runtime
        │           ├── M-005 rust-mcp-servers   (cần hợp đồng IPC của M-004)
        │           └── M-006 browser-self-healing (cần SOP model + runner)
        └──────────────── M-007 tauri-desktop-ui (cần API/WebSocket của M-004,
                                                supervisor bọc M-005)
```

Ghi chú: `_state.md` của M-005/M-006/M-007 hiện khai `depends-on: []` (giá trị mặc định
của scaffold). Quan hệ thật là như sơ đồ trên; việc sửa `_state.md` thuộc quyền `ai-kit`
(owner: `pmo-software-project-manager`), không sửa tay.

## 3. Chỉ mục tiêu chí nghiệm thu

Tiêu chí từng feature nằm trong `feature-brief.md` (mục *Acceptance Criteria*), do stage
`engineering-business-analyst` điền. Bảng dưới là mốc nghiệm thu cấp giai đoạn mà mọi tiêu
chí feature phải truy vết về.

| Giai đoạn | Điều kiện nghiệm thu (nguyên văn §11) | Feature chịu trách nhiệm |
|---|---|---|
| GĐ1 | Nhập 1 đoạn chat hoặc 1 file spec đều sinh cây `Story → Scenario → TestCase` hợp lệ trong SQLite ở trạng thái `UNBOUND`, không đứt gãy batch (15–25 case/batch). | F-005..F-015 |
| GĐ2 | Ánh xạ test case lên màn hình web thật (`BOUND`), sinh file test/POM chuẩn và chạy được ít nhất 1 test case qua `qa-runner-mcp`. | F-016..F-020 |
| GĐ3 | Đổi tên/attribute một locator trên trang mẫu: hệ thống tự phục hồi lượt chạy (`≥ 0.65`) và tạo diff sửa script (`≥ 0.85`) để duyệt áp dụng. | F-021, F-022 |
| GĐ4 | Mở ứng dụng Desktop duy nhất, thao tác xuyên suốt chat/tài liệu → sinh case → bind UI → sinh script → chạy → duyệt diff, không treo UI, không tiến trình con mồ côi. | F-023..F-025 |

Checklist vận hành (§12) là bộ kiểm thử chấp nhận cuối cùng: không đơ UI với 500+ case;
không sót tiến trình con khi Stop/đóng app; sinh test từ cả chat (cờ
`ASSUMPTION_NEEDS_REVIEW`) và tài liệu dài (>40 case); `SecretMasker` che sạch dữ liệu nhạy
cảm; self-healing đúng ngưỡng `0.65`/`0.85`.

## 4. Quyết định đã chốt

| Mã | Nội dung | Nguồn |
|---|---|---|
| Q-01 | Đăng ký đủ 4 intent mode; GĐ1 chỉ thực thi `CHAT_QUICK_CASE` + `DOC_INGEST_AND_GENERATE` | §13 |
| Q-02 | **Bỏ AutoGen** — `AgentRuntime` nội bộ, 4 vai + `TaskStep` DAG, giao tiếp qua SOP JSON | §13, AGENTS.md |
| Q-03 | Adapter OpenAI-compatible, `max_tokens` động, batch 15–25 case | §13 |
| Q-04 | Một người dùng local, không auth/RBAC trong MVP | §13 |
| Q-05 | Nền tảng macOS + Windows (Tauri v2 + Python sidecar + Rust MCP) | §13 |
| Q-06 | MVP chỉ sinh `playwright-python` | §13 |
| Q-07 | Evidence mặc định `<app_data_dir>/evidence/<project_id>/<run_id>/<case_id>/`, có `projects.evidence_root_dir` | §13 |
| Q-08 | Đặc tả tên chuẩn `docs/MASTER_SPECIFICATION.md` (đã thực thi) | §13 |
| Q-09 | `knowledges/` chỉ tham khảo, không copy mã | §13, AGENTS.md |
| Q-10 | Không deadline cứng; tuần tự GĐ1 → GĐ4, nghiệm thu sạch từng giai đoạn | §13 |
| D-02 | Không AutoGen (`AgentRuntime` nội bộ), xem ADR-007 | AGENTS.md |
| D-04 | Khoá idempotency `batch_key`/`step_key`; prompt batch kế tiếp mang `batch_index` + `generated_case_codes` | §13 |
| D-05 | `AgentRuntime` có pre-call hook (SecretMasker + budget) và post-call hook (validate + retry ≤ 2 ⇒ `FAILED`) | §13 |
| D-08 | Đổi tên đặc tả thành `docs/MASTER_SPECIFICATION.md` (trùng Q-08) | AGENTS.md |
| D-10 | Không copy mã từ `knowledges/` | AGENTS.md |
| D-12 | Bằng chứng kiểm thử ghi ra `~/.ai-qa-test-studio/evidence/` | AGENTS.md |
| — | Single Writer Queue ở tầng repository, tách FTS5 rebuild/optimize khỏi luồng ghi | §13 |
| — | `max_nodes ≤ 150` mỗi Accessibility snapshot; chỉ mở iframe/shadow DOM khi bước test nhắm đúng vùng | §13 |
| — | Một nguồn hợp đồng IPC dùng chung (JSON Schema/OpenAPI) giữa Rust và Python, có contract test trong CI | §13 |

## 5. Quyết định được nhắc nhưng KHÔNG có trong workspace

AGENTS.md khẳng định `docs/MODULE_PLAN.md §2.1` chứa D-01..D-12, nhưng tài liệu đó trước
đây không tồn tại và không nơi nào trong workspace ghi nội dung các mã sau. **Không suy
diễn, không tự đặt nội dung** — cần người quyết định bổ sung:

| Mã | Trạng thái |
|---|---|
| D-01, D-03, D-06, D-07, D-09, D-11 | Chưa có trong workspace — cần chủ dự án xác nhận |

## 6. Việc còn thiếu để "thiết lập SDLC" khép kín

| Hạng mục | Trạng thái | Owner |
|---|---|---|
| 25 `feature-brief.md` (đang là placeholder `[CẦN BỔ SUNG]`) | Chờ stage Business Analyst điền | `engineering-business-analyst` (trong pipeline từng module) |
| `docs/intel/_meta.json` + `inheritance-policy.json` | Thiếu — cần `ai-kit sdlc scaffold workspace` (chỉ có ở CLI/seat giữ tool scaffold) | `pmo-software-project-manager` / CLI `ai-kit` |
| Projection drift (`docs/intel` so với `docs/modules`) | Cần rebuild projection sau khi scaffold | `ai-kit` (query/projection) |
| `docs/SDLC_WORKSPACE.md` (AGENTS.md tham chiếu) | Chưa tạo | lane document/SDLC |
| `docs/adr/ADR-007-no-autogen.md` (AGENTS.md tham chiếu) | Đang được tạo trong M-001/F-002 (wave-1, WO-F002) — có mặt trên đĩa trước khi M-001 đóng stage | M-001 |
| `scripts/check_layers.py` (AGENTS.md tham chiếu) | Đã có — `scripts/check_layers.py` (M-001/F-003; verify-only, chạy `python scripts/check_layers.py`) | M-001 |
