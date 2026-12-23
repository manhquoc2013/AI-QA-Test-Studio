---
id: F-116
name: "Recurrent Failure Optimizer"
slug: recurrent-failure-optimizer
module-id: M-035
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:01:54Z"
last-updated: "2026-12-23T02:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/learning/
  - services/agent-orchestrator/app/api/learning_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/tests/test/test_f116_recurrent_failure_optimizer.py
---

# Feature: Recurrent Failure Optimizer

## Description

F-116 là nửa "học và tối ưu vòng sau" của lỗi lặp, sau khi M-013/F-119 đã phát hiện chuỗi `FAIL`
liên tiếp cùng chữ ký và phân loại `locator`/`logic`/`data` (kèm đề xuất patch trong
`healing_patches` với envelope `repeat:v1:`). F-116 tiêu thụ phân loại đó (outcome
`recurrent_healing` hoặc row `healing_patches` đọc qua `Repository.list_healing_patches`), ghi
pattern lỗi lặp vào learning store tái dùng `project_memories` (M-023/F-081 `MemoryStore`, 0
bảng/cột/migration mới) với `source_kind` nhận diện lỗi lặp, dedupe theo (project, `patch_kind`,
`failure_signature`), nội dung đã mask + provenance (case/run/patch/evidence_refs); rồi ở vòng
kế tiếp (heal hoặc sinh bù) lấy các entry active cùng project khớp ngữ cảnh chèn vào prompt như
guidance để tránh lặp lỗi. F-116 không phân loại lại, không tạo/sửa/duyệt `healing_patches`,
không đổi verdict, không áp patch; nằm trong `app/learning/`, opt-in `learning.enabled=false`.

## Business Intent

F-119 biến chuỗi `FAIL` lặp thành đề xuất một lần cho người duyệt, nhưng tri thức "lỗi kiểu này
đã từng lặp" chưa được giữ lại cho các vòng sau, nên case/đợt sinh khác có thể mắc lại cùng lỗi
locator/logic/data. F-116 lưu pattern đã chuẩn hoá (masked, chống trùng, có provenance) vào
learning store tái dùng `memory/` và đưa lại vào prompt vòng kế tiếp — phần "tự tối ưu lỗi lặp"
của mục tiêu harness tự học/tự tối ưu (mục tiêu 6).

## Flow Summary

**Main:** F-119 chạy trong `RunnerHealer` (lượt `FAIL` đủ streak, cùng chữ ký) trả phân loại
`label ∈ {locator, logic, data}` + `evidence_refs` (và patch `repeat:v1:` cho logic/data) → F-116
ingest outcome/row khi `learning.enabled=true` → ghi đúng 1 learning entry active vào
`project_memories` qua `MemoryStore` (masked; `kind` theo ánh xạ OD-3; `source_kind` lỗi lặp;
provenance case_id, run_id, patch_id, patch_kind, failure_signature, evidence_refs) → vòng sau,
trước heal proposal hoặc sinh case bù, F-116 lấy entry active cùng project khớp ngữ cảnh
(FTS/top-K/token-budget như recall — OD-7) chèn block guidance đã mask vào prompt để tránh lặp
lỗi. **Alternate:** cùng (project, `patch_kind`, `failure_signature`) lặp lại ⇒ trả entry cũ
(`created=false`, 0 dòng mới); không có entry khớp ⇒ prompt y hệt baseline không guidance; chưa
có phân loại ⇒ 0 entry. **Error:** phân loại `insufficient_evidence`/không có phân loại/evidence
không resolve ⇒ 0 entry; ghi store lỗi ⇒ không ghi dở, kết quả heal/lượt chạy không đổi (advisory,
không ném lỗi); `learning.enabled` thiếu/false ⇒ typed `disabled`, 0 ghi, 0 đổi prompt/LLM; sai
bearer ⇒ 401 trước đọc DB.

## Acceptance Criteria

- **AC-14 (Must):** Given F-119 đã tạo một phân loại lỗi lặp cho case (`label`/`patch_kind` ∈ {`locator`, `logic`, `data`}, `failure_signature`, `evidence_refs` resolve được — từ outcome `recurrent_healing` hoặc row `healing_patches` `repeat:v1:` đọc qua `list_healing_patches`), when F-116 ingest với `learning.enabled=true`, then ghi đúng 1 learning entry active vào bảng hiện có `project_memories` qua `MemoryStore` (0 bảng/cột/migration mới) với `source_kind` nhận diện lỗi lặp, `kind` ∈ KINDS hiện có (OD-3), provenance (`case_id`, `run_id`, `patch_id`, `patch_kind`, `failure_signature`, `evidence_refs`) và nội dung pattern đã mask. [nguồn: ra-soat-kien-truc §4.6 "Ghi pattern vào learning store (tái dùng `memory/`) để lần sau tránh lặp lỗi"; F-119 out-of-scope "Ghi pattern lỗi lặp vào learning store (`memory/`) và tối ưu vòng sau — thuộc `M-035/F-116` (`app/learning/`)"]
- **AC-15 (Must):** Given đã có learning entry active cho cùng (project, `patch_kind`, `failure_signature`), when cùng lỗi lặp được ingest lại, then không tạo thêm dòng active trùng (`created=false`, trả entry cũ), 0 dòng trùng trong `project_memories`; `failure_signature` hoặc `patch_kind` khác tạo entry riêng; lifecycle TTL/supersede/feedback dùng nguyên `MemoryStore`. [derived: nguồn không nêu chống trùng khi lỗi lặp tái diễn; theo BR-5 module và dedupe sẵn có của F-081]
- **AC-16 (Must):** Given có entry learning active cùng project khớp ngữ cảnh case/target sắp heal hoặc sinh bù, when vòng kế tiếp dựng prompt với `learning.enabled=true`, then prompt gửi LLM chứa block guidance từ đúng các entry cùng `project_id` (FTS/top-K/token-budget như recall, đã mask — OD-7) và không chứa entry của project khác; khi không có entry khớp, prompt byte-identical với baseline không learning; prompt/entry không bị lưu thêm. [nguồn: ra-soat §4.6 "để lần sau tránh lặp lỗi"]
- **AC-17 (Must):** Given một pattern lỗi lặp được ghi nhận, when F-116 xử lý, then hành vi F-119/F-045/F-046, verdict lượt chạy (`FAIL` vẫn `FAIL`), `steps`/`test_data` của case, các dòng `healing_patches` `PENDING_APPROVAL`/`APPLIED` và ngưỡng 0.65/0.85 không đổi; F-116 không tạo/sửa/duyệt patch, không tự áp patch, không chuyển case sang `PASS`/`HEALED`; `locator` vẫn đi đường self-healing hiện có, F-116 chỉ ghi pattern. [nguồn: ra-soat §4.6 "locator → self-healing hiện có; logic → đề xuất diff sửa steps; data → đề xuất cập nhật test_data"; F-119 AC-63..AC-65; M-013 BR-13, BR-14]
- **AC-18 (Must):** Given `learning.enabled` thiếu/false (mặc định), when F-119 tạo phân loại/patch hoặc vòng heal/sinh bù chạy, then 0 learning row được ghi, prompt không đổi, 0 lời gọi LLM thêm, hành vi và test hiện có giữ nguyên; chỉ khi `learning.enabled=true` các đường ghi/đọc guidance của M-035 mới hoạt động, đồng thời tôn trọng cờ của F-114/F-115. [nguồn: phu-luc-P9 §5 "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9"]
- **AC-19 (Must):** Given không có phân loại (streak bị ngắt/`insufficient_evidence`), `evidence_refs` không resolve được, hoặc ghi learning store lỗi (DB/validation), when F-116 ingest/guidance chạy, then 0 learning entry được lưu (không ghi dở), kết quả heal/lượt chạy và verdict không đổi, lỗi không ném vào host flow (advisory) và trả trạng thái typed trong kết quả learning; chạy lại idempotent. [derived: F-119 fail-closed AC-66 + hook advisory NFR-7; F-116 là lớp học không được phá luồng thực thi]
- **AC-20 (Must):** Given route/entry point learning expose pattern theo project sau token gate loopback, when thiếu/sai bearer thì 401 + `WWW-Authenticate` trước mọi đọc DB; khi hợp lệ, then mọi SQL lọc `project_id`, `SecretMasker` chạy trước khi ghi store và trước khi chèn prompt (sentinel không tới DB/prompt ở dạng gốc), `learning.enabled` là key bool non-secret theo ladder M-015 + audit (422 sai kiểu, 0 row/0 audit), và không lưu prompt/response/evidence thô ngoài nội dung learning đã mask. [nguồn: phu-luc-P9 §5 "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù)"; module NFR-1]

## In Scope

- Ingest phân loại lỗi lặp của M-013/F-119 (outcome `recurrent_healing` hoặc row `healing_patches` repeat:v1 qua `list_healing_patches`) trong `app/learning/` (recurrent optimizer)
- Ghi pattern vào `project_memories` qua `MemoryStore` (reuse `memory/`, masked, provenance, dedupe theo (project, `patch_kind`, `failure_signature`) — OD-3)
- Lấy entry active cùng project khớp ngữ cảnh (FTS/top-K/token-budget — OD-7) chèn guidance vào prompt heal/sinh bù vòng kế tiếp
- Entry point theo yêu cầu (seam + route sau token gate); settings `learning.enabled` (default `false`, non-secret, M-015)
- Test Python tại `services/agent-orchestrator/tests/test/`

## Out of Scope

- Phân loại lỗi lặp, tạo/sửa/duyệt/áp patch, đổi verdict hay ngưỡng heal — thuộc M-013/F-119 và M-006/F-045/F-046; không sửa `app/agents/recurrent_healer.py`/hành vi `RunnerHealer`
- Tự sửa `steps`/`test_data`/file test, tự đặt `PASS`/`HEALED`, tự clear `review_flag`
- Thêm bảng/cột/index/migration; sửa `MemoryStore`/`recall`/API memory hoặc gating `memory.enabled` (M-023); ghi learning entry hiểu sai/gap (F-115/F-114 sở hữu)
- UI mới, Rust, đổi route/settings hiện có; copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Q-04, Bearer TM-1) | trigger/read | Gọi ingest/đọc pattern theo yêu cầu sau token gate; 401 khi thiếu/sai token |
| `app/learning` recurrent optimizer | orchestrate/write | Ingest phân loại F-119, ghi learning entry (`project_memories`) đã mask, cung cấp guidance cho prompt |
| F-119 `RunnerHealer` / `healing_patches` (M-013) | source (read-only) | Nguồn phân loại + patch repeat:v1; không bị F-116 sửa |
| `MemoryStore` / `project_memories` (M-023) | learning store | Lưu entry đã mask + fingerprint dedupe; không thêm schema |
| `heal_provider` / generator qua `AgentRuntime` (M-016/M-011) | LLM consumer | Nhận prompt đã có guidance masked; không ghi DB |
| Settings registry M-015 | validate/audit | `learning.enabled` bool non-secret default `false`; ladder + audit |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| Recurrent learning entry (`project_memories`) | `id`/`fingerprint`, `project_id`, `kind` ∈ KINDS (OD-3), `source_kind` lỗi lặp, content masked (patch_kind + signature + target + hướng tránh), `provenance_json` {case_id, run_id, patch_id, patch_kind, failure_signature, evidence_refs} |
| F-119 repeat classification / patch | `patch_id`/`(case_id, run_id)`, `label`/`patch_kind` ∈ {`locator`, `logic`, `data`}, `failure_signature`, `target`, `evidence_refs[]`, `unified_diff` (logic/data), `approval_status=PENDING_APPROVAL` (đọc từ repeat:v1 envelope / outcome) |
| Learning guidance block | Đoạn text đã mask từ entry active cùng project khớp ngữ cảnh, chèn vào prompt heal/sinh bù vòng kế tiếp; rỗng ⇒ không chèn (baseline y hệt) |
| `learning.enabled` (settings) | bool default `false`, opt-in, non-secret; thiếu/false ⇒ fail-closed |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-17 | Chỉ tiêu thụ phân loại/đề xuất của F-119 (outcome `recurrent_healing` hoặc row `healing_patches` repeat:v1 qua `list_healing_patches`); không phân loại lại, không tạo/sửa/duyệt `healing_patches`, không đổi verdict/`steps`/`test_data`, không áp patch, không đổi ngưỡng 0.65/0.85; `locator` giữ đường F-045/F-046 | AC-14, AC-17 | F-119 out-of-scope; M-013 BR-13/BR-14; ra-soat §4.6 |
| BR-18 | Ghi pattern vào learning store = tái dùng `project_memories` qua `MemoryStore` (0 bảng/cột/migration mới); 1 active entry/dedupe theo (project, `patch_kind`, `failure_signature`) (OD-3) idempotent; content masked trước store; project-scoped | AC-14, AC-15 | ra-soat §4.6 "Ghi pattern vào learning store (tái dùng `memory/`)"; module BR-1 |
| BR-19 | "Lần sau tránh lặp lỗi": chỉ entry active cùng project khớp (FTS/top-K/token-budget như recall — OD-7) được chèn vào prompt heal/sinh bù kế tiếp, đã mask; không khớp ⇒ prompt y hệt baseline; không lưu prompt; không đọc project khác | AC-16 | ra-soat §4.6 "để lần sau tránh lặp lỗi" |
| BR-20 | Advisory & opt-in: hook ingest/guidance không bao giờ ném lỗi làm hỏng lượt chạy/heal/generate; thiếu evidence/lỗi store ⇒ 0 entry, không ghi dở; `learning.enabled` default `false` (M-015 ladder + audit) ⇒ 0 ghi/0 đổi prompt; route sau token gate 401 trước DB, SecretMasker trước store/prompt, project-scoped | AC-18, AC-19, AC-20 | phu-luc-P9 §5; F-119 NFR-7 (advisory) |

## Testing Strategy

(populated by qa stage)
