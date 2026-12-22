---
module: M-013
feature: F-119
stage: engineering-business-analyst
output: lean
source: "Rà soát kiến trúc & đề xuất tối ưu — AI-QA-Test-Studio (2026-12-22) §4.6 'Tự tối ưu lỗi lặp'; Phụ lục P9 dòng M-013/F-119; M-013 ba/00-lean-spec BR-13/BR-14/BR-15"
features: F-119
depends-on: M-013/F-045 + F-046 (locator heal, Analyzer/evidence); M-002/F-106 (bước v9→v10 cho `healing_patches`)
---
## Scope & Non-Goals
In: phát hiện case `FAIL` ≥ N=3 lượt liên tiếp cùng chữ ký lỗi (BR-21); phân loại `locator`/`logic`/`data` kèm `evidence_ref`; `locator` → self-healing hiện có F-045/F-046; `logic` → đề xuất unified diff sửa `steps` (chỉ `step_no`); `data` → đề xuất cập nhật `test_data` (chỉ khoá); ghi đề xuất thành dòng `healing_patches` `PENDING_APPROVAL` (mở rộng sang patch bước/dữ liệu).
Out: ghi pattern vào learning store/`memory/` và tối ưu vòng sau (`M-035/F-116`, `app/learning/`); tự áp patch đã duyệt vào `test_cases.steps`/`test_data` hay file nguồn (OD-4); UI duyệt patch (`M-007`, `M-020/F-121`); đổi ngưỡng 0.65/0.85 hay `max_attempts` của F-045; lỗi hạ tầng/policy-blocked/timeout thành `logic`/`data`; sửa `app/storage/migrations.py`.
## Actors & Flows
Actors: kỹ sư QA (owner — duyệt/từ chối patch qua API `healing_patches` hiện có); `RunnerHealer` (phát hiện lỗi lặp, phân loại, đề xuất); `Analyzer` + evidence bundle (nguồn `evidence_ref`, verify `sha256`); `heal_provider` (model đề xuất qua seam F-045, không phán verdict, không ghi DB); `M-035/F-116` (tiêu thụ phân loại, ngoài quyền ghi).
Main: case `FAIL` trong campaign → `RunnerHealer` đọc các lượt `execution_runs` gần nhất của case → thấy ≥3 lượt `FAIL` liên tiếp cùng chữ ký → đọc bundle lượt mới nhất (verify hash) → phân loại kèm `evidence_ref` → `locator`: đường heal F-045/F-046 cũ; `logic`: unified diff `steps` + `step_no`; `data`: cập nhật khoá `test_data` → đúng một dòng `healing_patches` `PENDING_APPROVAL` → verdict lượt chạy giữ `FAIL` → người duyệt `APPLIED`/`REJECTED`.
Alternate: <3 lượt `FAIL` liên tiếp, có `PASS` xen giữa, hoặc khác chữ ký ⇒ không phân loại, không patch; `locator` ⇒ không sinh patch bước/dữ liệu, đường F-045 (HEALED ≥0.65, diff ≥0.85) giữ nguyên; đã có patch `PENDING_APPROVAL` cùng (case, chữ ký, loại) ⇒ không tạo trùng.
Error: bundle thiếu/đọc lỗi/hash lệch hoặc lỗi không quy được về đúng một nhãn ⇒ fail closed, không phân loại, không ghi `healing_patches`; đề xuất rỗng/sai đích (`step_no`/khoá `test_data` không tồn tại) ⇒ từ chối, không ghi dòng; lỗi ghi ⇒ không để dòng dở.
## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng | Unhappy-path · edge |
|---|---|---|---|---|
| F-119 Recurrent Failure Self-Healing | AC-61..AC-67 (Must) | `app/agents/runner_healer.py` (self-healing/runner healer), `app/repository/repository.py` (`healing_patches`), `app/storage/migrations.py` (chỉ qua `M-002/F-106`) | streak 3 lượt ⇒ phân loại; `locator` ⇒ F-045 không đổi; `logic`/`data` ⇒ 1 dòng `PENDING_APPROVAL`, verdict vẫn `FAIL` | boundary (AC-62), empty/absent (AC-66), fail-closed (AC-66), tampered/hash lệch (AC-66), idempotency/duplicate (AC-67) |
## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-21 | Lỗi lặp = cùng case `FAIL` ≥ N lượt liên tiếp cùng chữ ký lỗi chuẩn hoá [CẦN BỔ SUNG: giá trị N và định nghĩa "cùng nguyên nhân"]; streak bị ngắt (PASS/khác chữ ký/thiếu lượt) ⇒ không phân loại | review §4.6; Phụ lục P9 dòng F-119 (N mặc định 3 — OD-1) |
| BR-22 | Nhãn ∈ {`locator`, `logic`, `data`}; `locator` → self-healing hiện có F-045/F-046 (0.65/0.85 không đổi); `logic`/`data` chỉ đề xuất dòng `healing_patches` `PENDING_APPROVAL`, không tự áp, không đổi verdict (`FAIL` vẫn `FAIL`), không heal lỗi sản phẩm thành xanh | review §4.6; Phụ lục P9; M-013 BR-13, BR-14 |
| BR-23 | Mỗi phân loại/đề xuất phải dẫn `evidence_ref` resolve được từ bundle lượt `FAIL` mới nhất; thiếu/hash lệch/mơ hồ ⇒ `insufficient_evidence`, không phân loại, không ghi patch (fail closed) | M-013 BR-15 |
| BR-24 | Mở rộng `healing_patches` additive (loại patch + đích + diff); dòng mới luôn `PENDING_APPROVAL` khi insert, duyệt qua API hiện có; hình dạng/hành vi dòng `locator` cũ giữ nguyên; mọi DDL chỉ nằm trong bước v9→v10 của `M-002/F-106` | review §4.6 "mở rộng `healing_patches`"; Phụ lục P9 §4; M-006/F-021 |
| BR-25 | Tối đa một patch `PENDING_APPROVAL` cho mỗi (case, chữ ký lỗi, loại `logic`/`data`); lặp lại y hệt không sinh dòng trùng | [derived từ "đề xuất patch" + không tự áp dụng] |
## NFRs
| ID | Quality characteristic | Requirement | Target | Source |
|---|---|---|---|---|
| NFR-5 | Compatibility | Khi không có lỗi lặp, hành vi F-045/F-046 và mọi consumer dòng `healing_patches` hiện có không đổi | 0 khác biệt trên AC-42..AC-46 và hình dạng dòng `locator` cũ | M-013 BR-13, BR-14 |
| NFR-6 | Determinism / Audit | Cùng `execution_runs` + evidence + phản hồi provider ⇒ cùng nhãn và cùng diff; mọi phân loại có ≥1 `evidence_ref` resolve được | 2 lần chạy cùng input ⇒ 0 khác biệt; 100% ref resolve | review §4.6; M-013 BR-15 |
| NFR-7 | Safety / Reliability | Lỗi phân loại/đề xuất không làm crash lượt chạy; không ghi `steps`/`test_data`/file nguồn; verdict bất biến | 0 lần ghi case/nguồn tự động; 0 crash | M-013 BR-13, BR-14 |
| NFR-8 | Security | Nội dung evidence/đề xuất gửi model phải qua `SecretMasker`; không kênh outbound mới; patch chỉ lưu SQLite cục bộ | 0 secret thô trong evidence/đề xuất; 0 outbound mới | ADR-006; M-013 NFR-4 |
## Constraints & Data / Permission Boundaries
- `app/storage/migrations.py` chỉ thuộc `M-002/F-106`: nhu cầu cột `healing_patches` phải được F-106 gom vào một bước v9→v10 (hoặc thiết kế không DDL — OD-2); lane F-119 không sửa `migrations.py` [CẦN BỔ SUNG: hợp đồng cột `healing_patches` trong v9→v10 từ `M-002/F-106`].
- Ứng dụng cục bộ một người dùng (Q-04): chỉ con người qua API `healing_patches` hiện có chuyển `PENDING_APPROVAL → APPLIED|REJECTED`; không RBAC mới.
- Đọc: `execution_runs` của case/project, evidence bundle lượt mới nhất (verify `sha256`), `steps`/`test_data` của case. Ghi: chỉ bảng `healing_patches`; không ghi `app/learning/*`, `memory/`, file test/POM.
## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Ngưỡng N và định nghĩa chính xác "cùng nguyên nhân" (chữ ký lỗi chuẩn hoá) | N=3; chữ ký = `error_kind` + dòng lỗi chuẩn hoá theo F-046 | business-analyst (chủ dự án bác được) |
| OD-2 | Lưu patch `logic`/`data` trong `healing_patches`: thêm cột additive trong v9→v10 (F-106) hay không DDL (tái dùng cột cũ) | Cột additive trong bước v9→v10 của `M-002/F-106` + hàm repo mở rộng, dòng cũ giữ nguyên | engineering-solution-designer (phối hợp `M-002/F-106`) |
| OD-3 | Nội dung đề xuất `logic`/`data` do đâu (seam `heal_provider` như F-045 hay dựng diff tất định từ evidence) và định dạng diff trên JSON `steps`/`test_data` | Seam `heal_provider` + unified diff trên JSON serialize ổn định | engineering-solution-designer |
| OD-4 | Patch `logic`/`data` đã `APPLIED` có tự ghi vào `test_cases.steps`/`test_data` không | Không — feature chỉ đề xuất + trạng thái duyệt (M-006 không tự áp dụng; M-013 out-of-scope "áp patch sau duyệt") | business-analyst (chủ dự án bác được) |
