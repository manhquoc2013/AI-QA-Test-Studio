---
id: F-125
name: "Role Catalog Tier & Complexity Inputs"
slug: role-catalog-tier-inputs
module-id: M-028
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:12Z"
last-updated: "2026-12-22T10:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/catalog.py
  - services/agent-orchestrator/app/agents/profiles.py
  - services/agent-orchestrator/app/agents/prompts.py
  - services/agent-orchestrator/app/agents/complexity.py
---

# Feature: Role Catalog Tier & Complexity Inputs

## Description

F-125 bổ sung "tầng" (tier 0–4) làm metadata của catalog vai trò một nguồn trong `app/agents/catalog.py` (M-028/F-094): `analyzer`=0 (tất định), `orchestrator`=1, `test_architect`=2, `optimizer`=3 (alias `browser_coder` dùng chung tầng), `runner_healer`=4 — tra cứu tầng luôn qua `normalize_role` để role chuẩn và alias không lệch nhau. Feature cung cấp thêm tín hiệu tầng hiệu lực cho model router M-034/F-112: hàm thuần tái dùng `app/agents/complexity.py` (M-017, `TaskSignals`/`score`/`level_for_score`) để lấy level complexity, cộng/trừ độ lệch tầng, clamp 1..4 cho role gọi LLM; không có tín hiệu thì trả tầng catalog. Cuối cùng, `agents.profiles` nhận thêm field tuỳ chọn `tier` (1..4 hoặc `null`) để operator ghim tầng từng role gọi LLM qua settings M-015, trong khi profile 9 field cũ, 5 role, `uses_llm`, prompt registry và `models.bindings` giữ nguyên tương thích.

## Business Intent

Đóng góp của M-028 vào mục tiêu 5 (quản lý provider/model, tự cấu hình và đề xuất theo tác nhân): cung cấp nguồn tín hiệu duy nhất role→tầng và tầng-hiệu-lực-theo-complexity để router M-034 chọn model theo tầng minh bạch, đồng thời cho operator ghim tầng từng role trong settings mà không phá vỡ module M-028 đã phát hành (F-093/F-094/F-095).

## Flow Summary

Luồng chính: (1) catalog khởi tạo cố định 5 role kèm `tier` mặc định theo bảng gán tầng và tra tầng qua `normalize_role` (role chuẩn hoặc alias `browser_coder` → `optimizer`). (2) Router M-034/F-112 đọc tín hiệu tầng hiệu lực của role: nếu profile hiệu lực có `tier` tường minh thì dùng ngay (override của operator); nếu không thì lấy tầng catalog; khi lời gọi có `TaskSignals` M-017 thì tính level bằng `score`/`level_for_score` rồi cộng độ lệch tầng và clamp 1..4 cho role `uses_llm=true`; role tất định giữ tầng catalog. (3) Operator ghi `agents.profiles` có `tier` qua `PUT /agents/profiles` (kèm `if_revision`, scope M-015) → `validate_profile_map` kiểm tra kiểu/miền → 1 row `app_settings` + 1 audit row → `GET /agents/profiles` đọc lại thấy `tier` (hoặc `null`). Luồng thay thế/lỗi: profile cũ không có `tier` ⇒ mặc định `tier: null`, hành vi giống hệt trước; `tier` sai kiểu/ngoài miền 1..4 (kể cả 0, bool, chuỗi) ⇒ 422 typed, 0 row + 0 audit; role tất định/role lạ vẫn bị từ chối như F-093; alias `browser_coder` luôn trả tầng 3.

## Acceptance Criteria

- AC-19 (Must): Given catalog vai trò một nguồn `app/agents/catalog.py` (5 role thứ tự cố định `test_architect`, `analyzer`, `optimizer`, `runner_healer`, `orchestrator`) và client có token, when đọc metadata tầng của role (field `tier` trên entry và hàm tra tầng nhận tên role hoặc alias, tên hàm do design chốt), then mỗi role có đúng một tầng cố định `analyzer=0`, `orchestrator=1`, `test_architect=2`, `optimizer=3`, `runner_healer=4`; tra bằng alias `browser_coder` trả `3` (cùng tầng `optimizer`); tra role lạ (ví dụ `ghost`) trả `None` không ném lỗi; cách khởi tạo vị trí 5 tham số hiện có của `RoleCatalogEntry(role, uses_llm, mcp_policy_role, prompt_id, prompt_version)` vẫn hợp lệ (field `tier` thêm additive, có default); 5 role/thứ tự, `uses_llm`, `mcp_policy_role`, `prompt_id`/`prompt_version`, `ROLE_ALIASES`, 5 khoá `models.bindings` và payload LLM mặc định giữ nguyên — không có bảng role/tầng thứ hai [nguồn: phu-luc-P9 §1 "Router theo tầng: `normalize_role` + `app/agents/complexity.py` + role catalog + usage/cost ledger"; phu-luc-P9 §2 "`M-028/F-125` ... `app/agents/catalog.py`, `profiles.py`, `prompts.py`: `normalize_role` → tầng, tín hiệu complexity cho router; giữ tương thích profile cũ"; ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22 §5 bảng "IntentRouter / Chunker / Coverage / Verdict | 0 — deterministic", "Orchestrator (lập kế hoạch, chia batch, tổng hợp) | 1 — rẻ", "TestArchitect (thiết kế ISO 29119) | 2 — trung bình", "BrowserCoder (map UI + sinh POM/code) | 3 — cao", "RunnerHealer + Vision fallback (M-025) | 4 — vision"; services/agent-orchestrator/app/agents/catalog.py:18-46; services/agent-orchestrator/tests/test/test_role_catalog.py:6] [derived: ánh xạ role catalog `analyzer` vào tầng 0 tất định, `runner_healer` vào tầng 4 vision; field tên `tier`; entry additive giữ construct vị trí cũ]

- AC-20 (Must): Given role gọi LLM (`uses_llm=true`: `test_architect` tầng 2, `optimizer` tầng 3), role tất định (`uses_llm=false`) và `TaskSignals` của M-017 (`app/agents/complexity.py`, POLICY_VERSION `m017.2`), when tính tầng hiệu lực qua hàm thuần (tên do design chốt; nhận base tier 1..4 + level ∈ `minimal|low|medium|high`, hoặc role + `signals`/`level`), then không truyền tín hiệu (`signals=None`) ⇒ trả tầng catalog mặc định; có tín hiệu ⇒ level lấy từ `complexity.score`/`level_for_score` (hoặc level hợp lệ truyền vào), cộng độ lệch `minimal=-1`, `low=0`, `medium=0`, `high=+1` [CẦN BỔ SUNG: bảng ánh xạ level → độ lệch tầng chính thức], clamp vào `1..4` (ví dụ base 1 + `minimal` ⇒ 1; base 4 + `high` ⇒ 4; `test_architect` + `minimal` ⇒ 1; `optimizer` + `high` ⇒ 4), cùng input ⇒ cùng output, 0 network/DB/clock/env/subprocess; role tất định trả đúng tầng catalog không điều chỉnh; không viết lại bộ chấm complexity của M-017 [nguồn: ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22 §5 "`complexity.py` (M-017) quyết định tăng/giảm tầng theo độ phức tạp task"; phu-luc-P9 §1 "Router theo tầng: `normalize_role` + `app/agents/complexity.py` + role catalog"; services/agent-orchestrator/app/agents/complexity.py:20,64,202-219] [derived: bảng độ lệch mặc định minimal=-1/low=0/medium=0/high=+1; sàn 1 cho role gọi LLM vì tầng 0 nghĩa là tất định/không gọi LLM; role tất định không điều chỉnh]

- AC-21 (Must): Given `agents.profiles` (M-028/F-093, schema đóng 9 field) và operator có token, when thêm field tuỳ chọn `tier` (int ∈ {1,2,3,4} hoặc `null`) vào bản ghi profile của một role gọi LLM và ghi qua `PUT /agents/profiles` (whole-map + `if_revision`, scope ladder M-015), then write hợp lệ ⇒ 1 row `app_settings` + 1 row audit, revision tăng, `GET /agents/profiles` trả `tier` đã lưu; `tier=null` hoặc vắng mặt ⇒ profile cũ đã lưu vẫn đọc/ghi hợp lệ (200), map hiệu lực có thêm khoá additive `tier: null`, 9 field còn lại và mọi hành vi giữ nguyên; resolver tầng hiệu lực dùng `tier` tường minh của profile làm tầng ghim (thắng tầng catalog và bỏ qua điều chỉnh complexity), còn `null` ⇒ theo tầng catalog + complexity (AC-20); sai kiểu (bool, chuỗi, float) ⇒ 422 typed `invalid_type`, ngoài miền (0, 5, −1) ⇒ 422 typed `out_of_range`, cả hai để lại 0 row `app_settings` + 0 row audit; role tất định/role lạ vẫn `unknown_role`, field lạ khác vẫn `unknown_field`, secret literal vẫn `secret_literal`; 0 subprocess/eval/network [nguồn: ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22 §5 "người dùng có thể override từng role trong settings (M-015)"; phu-luc-P9 §2 "giữ tương thích profile cũ"; services/agent-orchestrator/app/agents/profiles.py:40-51,66-78; docs/modules/M-028-agent-profiles/ba/00-lean-spec.md BR-1, BR-2; F-093 AC-2] [derived: tên field `tier`; miền 1..4 vì tầng 0 = tất định/không gọi LLM; override tường minh ghim tầng, bỏ qua điều chỉnh complexity; `tier: null` là khoá additive mặc định]

- AC-22 (Must): Given toàn bộ module M-028 đã phát hành (F-093/F-094/F-095), when thêm tầng catalog, tín hiệu complexity và field `tier` rồi chạy các kiểm tra hiện có (`test_agent_profiles.py`, `test_role_catalog.py`, `test_role_readiness.py`, `test_prompt_templates.py`, `test_model_bindings.py`, `test_llm_factory.py`, `python scripts/check_layers.py`), then tất cả xanh mà không nới kỳ vọng cũ; `uses_llm=true` vẫn chỉ `test_architect` và `optimizer`; `GET /agents/roles` vẫn 200, 5 role đúng thứ tự, `missing_roles`/readiness giữ nguyên; `GET /models/bindings` giữ 5 khoá và shape; prompt mặc định vẫn byte-identical SHA-256 golden (F-095 AC-13, gồm `app/agents/prompts.py` không drift hành vi); không migration/DDL/`SCHEMA_VERSION`; không thêm dependency runtime; không thêm đường thực thi mã (command/script/exec); không gọi mạng/model thật [nguồn: module-brief.md §Purpose "Không lưu secret trong profile, không cho chạy mã, không đổi key models.bindings"; phu-luc-P9 §3 "Bất biến tầng: `python scripts/check_layers.py`"; F-095 AC-13; F-094 AC-8]

## In Scope

- Thêm tầng `tier` (0..4) vào `RoleCatalogEntry`/`CATALOG` trong `app/agents/catalog.py` cho 5 role + hàm tra tầng chuẩn hoá alias qua `normalize_role`; giữ nguyên role set/thứ tự, `uses_llm`, `mcp_policy_role`, prompt refs, `ROLE_ALIASES`.
- Hàm thuần tính tầng hiệu lực cho router (base tier + level/signals M-017 → offset → clamp 1..4 cho role gọi LLM; không signal ⇒ tầng catalog; role tất định không điều chỉnh), tái dùng `app/agents/complexity.py`.
- Field tuỳ chọn `tier` (1..4|null) trong profile per-role (`agents.profiles`, `app/agents/profiles.py`): validate typed/miền, lưu qua thang M-015 + audit, tương thích profile 9 field cũ, precedence override tầng ghim.
- Xác nhận `app/agents/prompts.py` không đổi hành vi (prompt mặc định byte-identical; prompt id/version trong catalog không drift).

## Out of Scope

- Chọn provider/model theo tầng và nối vào `LLMFactory`/runtime (M-034/F-112, M-016/F-120); thang điểm cost/error/quality và đề xuất model (M-034/F-113); `FallbackClient`.
- Thêm/bớt/đổi tên role, đổi `uses_llm`, đổi 5 khoá `models.bindings`; thêm role Evaluator độc lập (M-030/F-127).
- Phơi `tier` trên `GET /agents/roles`/UI (chưa yêu cầu trong nguồn — xem OD-1).
- Sửa công thức chấm complexity của M-017 (`app/agents/complexity.py` chỉ đọc), đổi nội dung/version prompt (F-095).
- Migration/DDL/`SCHEMA_VERSION`, dependency runtime mới, gọi mạng/model thật.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator cục bộ (Bearer token) | write | Đọc/ghi `agents.profiles` kèm `tier` qua route settings/agents hiện có (401 trước khi đọc/ghi); role tất định/role lạ bị từ chối |
| Model router (M-034/F-112) | read | Gọi catalog + hàm tầng hiệu lực; không ghi profile |
| Agent runtime (M-004/M-016) | none | F-125 không đổi đường gọi LLM hay payload mặc định |

## Entities

| Entity | Fields | Notes |
|---|---|---|
| RoleTier (metadata trên `RoleCatalogEntry`) | `role`, `tier` int 0..4 | `analyzer=0`, `orchestrator=1`, `test_architect=2`, `optimizer=3`, `runner_healer=4`; tra qua `normalize_role` (alias `browser_coder` → tầng 3) |
| ComplexityTierSignal | `base_tier` 1..4, `complexity_level` ∈ `minimal\|low\|medium\|high`, `offset` ∈ {−1,0,+1}, `effective_tier` 1..4 | hàm thuần, tất định, 0 I/O; tái dùng `complexity.score`/`level_for_score` |
| AgentProfile.tier | `tier`: int 1..4 \| null | Field additive thứ 10 của profile (`agents.profiles`); `null` = không ghim (theo catalog + complexity) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-11 | Mỗi role có đúng một tầng trong catalog; không bảng tầng thứ hai; alias `browser_coder` luôn cùng tầng `optimizer` (3) | RoleCatalogEntry / lookup | ra-soat 2026-12-22 §5; catalog.py:31-46 |
| BR-12 | Tầng hiệu lực của role `uses_llm=true` luôn trong 1..4 (không bao giờ 0); tầng 0 = tất định/không gọi LLM; tầng không đổi `uses_llm`/readiness | Tier signal | ra-soat §5; F-094 AC-8 |
| BR-13 | Không tín hiệu complexity ⇒ tầng catalog; profile `tier` tường minh ghim tầng (thắng catalog, bỏ qua điều chỉnh complexity); role tất định không điều chỉnh complexity | Tier resolver | ra-soat §5; derived |
| BR-14 | Mở rộng additive BR-2 của M-028: profile nhận thêm `tier` int 1..4/null; profile thiếu `tier` tương thích 100% profile 9 field cũ; field lạ khác vẫn `unknown_field` | `agents.profiles` | phu-luc-P9 §2; F-093 AC-2; profiles.py:40-51 |
| BR-15 | Tầng/tín hiệu là dữ liệu trơ, thuần, tất định: 0 network/DB/clock/env/subprocess/eval; không lưu secret | Tier functions | module-brief §Purpose; D-05; AGENTS.md |
| BR-16 | Không đổi 5 khoá `models.bindings`, shape binding, prompt registry (golden SHA-256), schema DB (0 migration) | Toàn feature | module-brief §Purpose; F-095 AC-13; F-094 AC-8 |

## Testing Strategy

(populated by qa stage)
