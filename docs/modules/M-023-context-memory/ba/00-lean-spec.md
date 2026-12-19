---
module: M-023
stage: engineering-business-analyst
verdict: Pass
source: docs/modules/M-023-context-memory/module-brief.md (Purpose); docs/intel/_intake/TRI-1797650030486-a282.json; kế hoạch P7 §4 + phụ lục P7 §C/§D/§F/§G (reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md, phu-luc-P7-dang-ky-module-feature.md); ADR-006/ADR-013/ADR-015; KB-113
features: F-080 Context Compression (trong phạm vi P7.1); F-081 Project Memory (hoãn P7.2, giữ proposed)
depends-on: M-002, M-003 (SecretMasker), M-004 (AgentRuntime), M-015 (settings registry/store); không đổi M-017
---
# Lean Spec — M-023 Context Compression & Project Memory
Mục tiêu P7.1 (module-brief Purpose, nguyên văn một phần): "Nén context trước mỗi lượt gọi LLM (lossless sau SecretMasker, mode off|lossless, metrics tokens_before/after/saved, không sửa placeholder [REDACTED_*])"; F-081 hoãn P7.2 chờ migration v7 do F-074/M-021 land.
## Phạm vi & Non-goals
- **Trong phạm vi (P7.1, chỉ F-080):** module nén lossless mới trong `app/agents/` + restore markers; pre-call hook `app/agents/runtime.py:652-763` theo thứ tự **mask → compress → budget**; settings key `context_compression.mode` enum `off|lossless` default `off` qua `create_app(settings_keys=...)` (`app/api/server.py`); metrics `tokens_before/after/saved`; trace `compression.failed` + fallback gửi nguyên bản; test bắt buộc `test_context_compression.py`, `test_compression_zero_leak.py`.
- **Non-goals / deferred:** F-081 Project Memory (SQLite+FTS5, bảng v7, API `/projects/{id}/memories`, recall) — hoãn P7.2, giữ `proposed`, không AC/design/implementation trong P7.1; nén lossy/ML/vector DB; bảng/migration mới (`SCHEMA_VERSION` = 6, không chạm `app/storage/migrations.py`); đổi M-017 (reasoning/complexity/effort); sửa `app/cli`, `app/ingestion`, `app/extensions/skills`, `app/evidence/report.py`, `app/evidence/campaign_report.py`; route HTTP/UI/CLI/IPC mới; copy mã `knowledges/` (D-10); sửa `_state.md`, `docs/intel/**`.
## Actors & Flows
- **Actors:** `AgentRuntime.run_step` (đọc settings, nén mỗi attempt, tính charge); module compressor mới (thuần, lossless, restore markers); `SettingsStore`/`RegistryCatalog` M-015 (key enum); operator HTTP + Bearer TM-1 (`/settings/*`); `SecretMasker` M-004 (chạy trước compressor); adapter LLM (nhận text sau nén).
- **Main:** attempt → `masked_system = mask(system)`, `masked_user = mask(user)` → (skill gate như hiện tại) → đọc `context_compression.mode`: `off`/key vắng ⇒ giữ nguyên; `lossless` ⇒ `compress(masked_system, masked_user)` thay vùng lặp bằng restore marker, giữ `[REDACTED_*]` → ghi metrics `tokens_before/after/saved` → cổng budget + `attempt_charge` trên text sau nén → adapter nhận text sau nén → post-call như cũ. Retry: `prompt_user = mask(masked_user + _retry_suffix(errors))` rồi lặp lại bước nén trước budget.
- **Alternate:** `mode=off` hoặc app không khai báo key (`create_app()` mặc định) ⇒ delta 0, hành vi M-017 hiện tại y hệt; prompt không có vùng lặp ⇒ `tokens_after == tokens_before`, `tokens_saved = 0`; `mode=lossless` + retry ⇒ mỗi attempt nén bản đã mask kèm retry suffix.
- **Error:** compressor ném exception (hoặc output sai đếm placeholder/round-trip) ⇒ gửi nguyên bản đã mask, trace event `compression.failed`, `tokens_charged` = baseline, step không fail; giá trị `mode` ngoài enum ⇒ 422 `enum_violation` (M-015), 0 row ghi; secret raw không bao giờ có trong đầu ra nén / trace.
## Acceptance Index

| Feature | AC (ưu tiên) — taxonomy edge | Đích kiểm | Đối chứng âm |
|---|---|---|---|
| F-080 Context Compression | F-080-AC-1..AC-7 (Must) — default-off/absent-key zero-delta (AC-1), repeat fixture ≥20% + metrics (AC-2), lossless round-trip/tất định (AC-3), placeholder `[REDACTED_*]` bất biến + leak-scan 0 raw (AC-4), compressor-exception fallback + `compression.failed` + baseline charge (AC-5), hook order mask→compress→budget + charge/adapter + M-017 unchanged (AC-6), enum key schema/422/boot-default (AC-7) | `services/agent-orchestrator/tests/test/test_context_compression.py`, `test_compression_zero_leak.py` (mới) | `mode=off` vẫn nén/đổi text; nén làm mất placeholder hoặc lộ secret; round-trip lệch gốc; compressor lỗi làm fail step hoặc charge khác baseline; compress trước mask; key enum nhận giá trị lạ hoặc thiếu trong schema |

Toàn văn tiêu chí ở `_features/F-080-context-compression/feature-brief.md` (nguồn duy nhất). F-081 không có AC trong P7.1 (deferred note ở `_features/F-081-project-memory/feature-brief.md`). **Cổng kiểm** (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q`; `python -m ruff check app tests`; `python scripts/check_layers.py`.
## Cross-feature Business Rules & NFR

| ID | Rule / NFR | Nguồn |
|---|---|---|
| BR-1 | **Thứ tự cố định mask → compress → budget.** Compressor chỉ nhận text đã mask; cổng budget/`attempt_charge` và adapter dùng text sau nén; `mode=off` ⇒ delta 0. | Product constraints; kế hoạch P7 §2/§4; ADR-020 (mask → nén → budget) |
| BR-2 | **Lossless tuyệt đối + restore markers.** `restore(compress(masked)) == masked`; tất định; prompt không lặp ⇒ không tăng token. | Phụ lục §D F-080(2); "Lossless transforms + restore markers" |
| BR-3 | **Zero-leak placeholder bất biến.** Không sửa `[REDACTED_*]` (5 loại), số đếm trước = sau, byte-for-byte; leak-scan 0 secret raw trong prompt nén gửi LLM. | Phụ lục §D F-080(2); §A.4; KB-006/ADR-006 |
| BR-4 | **Fail-open an toàn.** Compressor lỗi/không đạt kiểm tra ⇒ gửi nguyên bản đã mask, trace `compression.failed`, `tokens_charged` = baseline. | Phụ lục §D F-080(3) |
| BR-5 | **Opt-in mặc định tắt.** `context_compression.mode` enum `off|lossless` default `off`, không lossy; đăng ký qua `create_app(settings_keys=...)`; `DEFAULT_SETTING_KEYS` giữ `()`; không mất key module khác. | Phụ lục §F; kế hoạch P7 §6.5; `app/api/server.py:111-118` |
| BR-6 | **Bất biến & defer.** Không bảng/migration mới (`SCHEMA_VERSION` = 6), không ML/vector DB, không đổi M-017, không sửa file module khác (`migrations.py`, `app/cli`, `app/ingestion`, `app/extensions/skills`, `report.py`, `campaign_report.py`), D-10; F-081 giữ `proposed` tới P7.2. | Product constraints; kế hoạch P7 §3/§4; triage TRI-1797650030486-a282 |
| NFR-1 | **Hiệu quả token:** fixture log/JSON lặp ≥10k token giảm ≥20% (`tokens_after ≤ 0,80 × tokens_before`); metrics đủ `tokens_before/after/saved`. | Phụ lục §D F-080(1); kế hoạch P7 §4 cổng P7.1 |
| NFR-2 | **An toàn dữ liệu:** 0 secret raw trong prompt sau nén, metrics và trace; 100% placeholder `[REDACTED_*]` bảo toàn; round-trip 100% bằng gốc. | ADR-006; phụ lục §A.4, §D F-080(2) |
| NFR-3 | **Ổn định/chi phí:** compressor lỗi không làm fail step (0 step FAILED vì nén); `tokens_charged` không vượt baseline khi fallback; `mode=off` delta 0 tuyệt đối. | Phụ lục §D F-080(1)(3) |
| NFR-4 | **Hiệu năng & tất định:** biến đổi thuần stdlib (không network/model/DB), cùng input ⇒ cùng output; chạy trong pre-call hook, 0 lời gọi LLM/DB thêm. | KB-113; kế hoạch P7 §A.7 "stdlib + SQLite"; "Lossless transforms" |
## Constraints & Data/Permission Boundaries
- **Seam files:** `services/agent-orchestrator/app/agents/runtime.py:652-763` (pre-call hook; thứ tự mask → compress → budget, giữ `estimate_tokens`/`attempt_charge` là nguồn charge), `services/agent-orchestrator/app/agents/` (module nén mới), `app/api/server.py` (`SHIPPED_SETTING_KEYS`/`create_app(settings_keys=...)`), `app/settings/registry.py` (SettingKey enum — dùng, không sửa), `app/security/secret_masker.py` (`mask`/`mask_value` — dùng nguyên), `app/agents/reasoning_settings.py` (mẫu module-key; không đổi logic M-017). Test mới: `services/agent-orchestrator/tests/test/test_context_compression.py`, `test_compression_zero_leak.py`.
- **Người dùng & dữ liệu:** Q-04 một người dùng cục bộ, không RBAC; ghi `context_compression.mode` chỉ qua settings API M-015 sau `_require_settings_token` (TM-1), audit/CAS của M-015; key không secret, không bảng mới; prompt gốc/secret không lưu vào trace hay log; D-10 chỉ đọc `knowledges/`.
- **KB tham chiếu:** KB-113 (Headroom — nén context); KB-006/ADR-006 (zero-leak); ADR-013 (charge gate); ADR-015 (typed settings); KB-127/KB-116/KB-121 chỉ cho F-081 tương lai, không dùng trong P7.1.
## Open Decisions

| ID | Quyết định | Đã chọn mặc định (ai có thể lật) |
|---|---|---|
| OD-1 | ADR-020 (thứ tự mask → nén → budget) được kế hoạch P7 §4 / phụ lục §A.4 nêu nhưng chưa có file `docs/adr/ADR-020*.md` trong checkout này | Giữ hợp đồng "mask → compress → budget" theo kế hoạch P7 §2/§4 + product constraint; `engineering-solution-designer` + ADR owner có thể bổ sung ADR-020, không đổi thứ tự |
| OD-2 | Tên field/container của metrics & trace nén và tên module nén trong `app/agents/` | Đề xuất `tokens_before`/`tokens_after`/`tokens_saved` + event `compression.failed`; container/tên file do `engineering-solution-designer` chốt, miễn AC-2/AC-5/AC-6 đo được |
| OD-3 | Tín hiệu M-017 (`prompt_chars` cho complexity) nhìn prompt đã mask trước nén hay sau nén | Mặc định giữ theo prompt đã mask trước nén để M-017 không đổi hành vi giữa hai mode ("no changes to M-017"); `engineering-solution-designer` + product owner có thể lật nếu muốn phản ánh token thật |
| OD-4 | Định dạng restore marker và tập transform lossless cụ thể | Do `engineering-solution-designer` chốt trong design-plan (phải lossless round-trip, bất biến `[REDACTED_*]`, stdlib, không copy knowledges) |
