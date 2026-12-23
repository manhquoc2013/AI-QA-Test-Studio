---
id: F-112
name: Role-Tier Model Router
slug: role-tier-router
module-id: M-034
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:01:44Z
last-updated: 2026-12-23T04:47:21Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/llm/router.py
  - services/agent-orchestrator/app/llm/binding_resolver.py
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/tests/test/test_model_router.py
---
# Feature: Role-Tier Model Router

## Description

Router quyết định tầng model và binding cho từng lượt gọi LLM theo role, thuần và tất định: chuẩn hoá role qua role catalog M-028 (`normalize_role` + alias `browser_coder` → `optimizer`), lấy tầng hiệu lực từ `catalog.effective_tier` (profile `tier` pin thắng, nếu không thì tầng catalog của role điều chỉnh bởi `complexity.py` M-017 qua `TaskSignals`/level, clamp 1..4), rồi chọn binding: ưu tiên entry của tầng trong settings key bảng tier→binding mới, không có thì dùng binding role hiện có trong `models.bindings[role]`. Kết quả `RoutingDecision` (role, tier, tier_label, source, binding) được LLMFactory (M-016/F-120) dùng với `FallbackClient`, `SecretMasker`, budget guard hiện có; `tier_label` đi vào `CallContext.tier` để usage ledger M-029 ghi nhận tier (F-126). Role tất định (`uses_llm=false`) không gọi LLM nên không nhận binding.

## Business Intent

Cho phép hệ thống dùng model rẻ cho việc đơn giản, model mạnh hơn cho suy luận nghiệp vụ và model có vision cho tầng 4 — tự động theo tầng của từng role và độ phức tạp task, không bắt người dùng chọn tay, nhưng vẫn cho operator override từng role/tầng trong settings. Mặc định khi chưa cấu hình phải giữ nguyên hành vi binding hiện tại để không phá vỡ các module M-016/M-028/M-029 đã release.

## Flow Summary

Luồng chính: (1) consumer (M-016/F-120) gọi router với `role` và tín hiệu tùy chọn (`TaskSignals`, `level`, `pinned_tier`); (2) router chuẩn hoá role và tính tầng hiệu lực qua M-028/F-125; (3) router đọc settings tier→binding per call: có entry cho tầng ⇒ binding tầng (`source="tier_map"`), không có entry hoặc key vắng ⇒ binding role (`source="role_binding"`); (4) router trả `RoutingDecision` kèm `tier_label=str(T)`; (5) F-120 dựng client/binding và đặt `CallContext.tier = tier_label` để F-126 ghi `llm_usage.tier`. Luồng phụ: role `uses_llm=false` ⇒ `binding=null, source="none"`, không gọi LLM. Luồng lỗi: role không thuộc catalog hoặc không phải chuỗi ⇒ từ chối có kiểu `unknown_role`; entry tier trỏ provider bị disable/xoá tại thời điểm gọi ⇒ từ chối có kiểu `tier_binding_unusable` (0 model call, không âm thầm hạ xuống binding role); write settings sai ⇒ 422 typed, 0 row settings + 0 audit row, map cũ còn nguyên.

## Acceptance Criteria

- AC-1 (Must): Given một role bất kỳ (kể cả alias `browser_coder`) và tín hiệu tùy chọn (`TaskSignals` M-017 hoặc level, `pinned_tier` từ profile M-028/F-125), when router quyết định tầng, then trả role canonical qua `normalize_role` và tầng hiệu lực qua `catalog.effective_tier` (role LLM nhận pin 1..4 nếu có, nếu không thì tầng catalog `test_architect`=2 / `optimizer`=3 điều chỉnh bởi complexity và clamp 1..4; role tất định `analyzer`=0, `orchestrator`=1, `runner_healer`=4 giữ tầng catalog); role không thuộc catalog hoặc không phải chuỗi ⇒ từ chối có kiểu `unknown_role`; hàm thuần, cùng input ⇒ cùng output, 0 network/DB/clock. [nguồn: "với mỗi lượt gọi — (1) `normalize_role(role)` → tra tầng (bảng §5); (2) đọc task complexity (M-017) để tăng/giảm tầng"]
- AC-2 (Must): Given role `uses_llm=true` với tầng hiệu lực T (1..4) và settings key bảng tier→binding (non-secret, ladder M-015; tên/shape do nhà thiết kế chốt, đề xuất `models.tier_bindings`), when router chọn binding, then có entry T hợp lệ ⇒ chọn binding của T (`source="tier_map"`); không có entry T hoặc key vắng ⇒ chọn binding role trong `models.bindings[role]` (`source="role_binding"`); quyết định trả `{role, tier: T, tier_label: str(T), source: "tier_map" | "role_binding" | "none", binding: {provider_id, model, max_tokens, fallback} | null}`, role `uses_llm=false` ⇒ `binding=null, source="none"`. [derived: nguồn không nêu tên/shape key tier→binding; tên hàm và key do nhà thiết kế chốt] [nguồn: "(4) chọn binding theo tầng, `FallbackClient` hiện có lo fallback khi provider lỗi."]
- AC-3 (Must): Given một write vào settings key bảng tier→binding, when payload sai (khoá không thuộc `"1"`..`"4"`, field lạ, `provider_id` không tồn tại hoặc provider `enabled=false`, `model` rỗng, `max_tokens` ngoài 1..32768, `fallback` trùng provider chính, hoặc giá trị secret literal), then từ chối 422 typed, 0 row settings + 0 audit row, map cũ còn nguyên; write hợp lệ ⇒ đúng 1 row settings + 1 audit row (ladder M-015) và hiệu lực từ lượt gọi kế tiếp không cần restart (router đọc per call); không DDL/migration, `models.bindings` giữ 5 khoá × 4 field. [derived: quy tắc validate của F-059 áp cho key mới] [nguồn: "người dùng có thể override từng role trong settings (M-015)"]
- AC-4 (Must): Given một lượt gọi LLM đã được route, when runtime dựng `CallContext`, then `role` là role canonical và `tier` là `tier_label` (`"1"`..`"4"`) để row usage ghi đúng label tier qua M-029/F-126 (`normalize_tier`); lượt gọi roleless ghi `unassigned`, role `uses_llm=false` không gọi LLM nên 0 row; router không tự ghi ledger, không giữ prompt/response/secret, `SecretMasker` vẫn chạy trước mọi lời gọi. [nguồn: "Engine model router theo tầng cho từng role (normalize_role + complexity + role catalog + usage/cost ledger)"]
- AC-5 (Must): Given entry tier T tồn tại nhưng provider của nó bị disable/xoá tại thời điểm gọi, when router resolve, then từ chối có kiểu `tier_binding_unusable` nêu role/tier/provider, 0 model call, không âm thầm hạ xuống binding role khác giá; role LLM không có entry T và `models.bindings[role]` chưa bind ⇒ lỗi binding-unbound hiện có của F-060; không crash/500; mọi từ chối để lại 0 row settings/audit. [derived: chọn từ chối thay vì âm thầm đổi model khi entry tier hỏng] [nguồn: "(4) chọn binding theo tầng, `FallbackClient` hiện có lo fallback khi provider lỗi."]
- AC-6 (Must): Given settings key bảng tier→binding vắng mặt, when bất kỳ lượt gọi nào chạy qua LLMFactory (F-120), then provider/model/payload/số call giống hệt baseline F-059/F-060, `FallbackClient`/cooldown/budget guard/`SecretMasker` giữ nguyên hành vi; 0 dependency runtime mới, 0 mã copy từ `knowledges/` (D-10), không đổi schema/DDL/`SCHEMA_VERSION`, không đổi shape `models.bindings` hay danh sách role catalog; test hiện có của M-016/M-028/M-029 vẫn xanh. [derived: ràng buộc tương thích ngược với module đã release] [nguồn: "chọn binding theo tầng, `FallbackClient` hiện có lo fallback khi provider lỗi."]

## In Scope

- Hàm quyết định định tuyến thuần (đề xuất `app/llm/router.py`, tên do nhà thiết kế chốt): tầng hiệu lực + chọn binding + `RoutingDecision` cho M-016/F-120.
- Settings key bảng tier→binding (`"1"`..`"4"` → binding) trên ladder M-015 với validate + audit như `models.bindings`.
- Truyền `tier_label` vào `CallContext.tier` (hợp đồng với F-120 và F-126).
- Tra usage/cost ledger (bước 3 của report §4.5): giả định F-112 không đổi tầng/binding theo ledger vì nguồn không nêu quy tắc; tín hiệu ledger do F-113 dùng để chấm điểm/gợi ý (owner có thể đổi: BA).

## Out of Scope

- Thay đổi shape `models.bindings`, provider records, `binding_resolver`, `FallbackClient` (M-016/F-059, F-060 sở hữu; chỉ tiêu thụ).
- `effective_tier`/role catalog/profile `tier` (M-028/F-125 sở hữu) và `complexity.py` (M-017).
- Cột/DDL `llm_usage.tier` (M-002/F-106, M-029/F-126 sở hữu).
- Chấm điểm chi phí/chất lượng và sinh gợi ý (F-113); UI Configuration Center (M-020/F-121).
- Tự động áp dụng hoặc tự đổi model theo tín hiệu ledger.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|

| Operator (người dùng cục bộ, loopback token) | write | Ghi settings key tier→binding qua settings ladder M-015; write sai ⇒ 422 typed, 0 row + 0 audit |
| LLMFactory (M-016/F-120) | consumer in-process | Gọi router per call, nhận `RoutingDecision`, đặt `CallContext.tier` |
| M-029/F-126 ledger | read-only (bị gọi) | Ghi label tier do `CallContext.tier` truyền vào; router không ghi ledger |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|

| `RoutingDecision` | `{role: str canonical, tier: int 0..4, tier_label: str \| null, source: "tier_map" \| "role_binding" \| "none", binding: {provider_id, model, max_tokens, fallback} \| null}` |
| Settings `models.tier_bindings` (tên tạm) | `{"1".."4": {provider_id, model, max_tokens?, fallback?}}` — non-secret, ladder M-015, per call |
| `RoleTierInputs` | `{role, signals?: TaskSignals, level?: str, pinned_tier?: int 1..4}` đầu vào thuần |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|

| BR-1 | Tầng hiệu lực: pin profile > catalog + complexity, clamp 1..4; role tất định giữ tầng catalog | Toàn feature | F-125; report §5 |
| BR-2 | Không có entry tier ⇒ `models.bindings[role]`; tier map vắng = baseline F-059/F-060 | AC-2, AC-6 | report §4.5 |
| BR-3 | Entry tier lỗi tại runtime ⇒ từ chối `tier_binding_unusable`, không silent downgrade | AC-5 | derived |
| BR-4 | Settings tier→binding validate như F-059; 1 audit row/write; 422 ⇒ 0 row + 0 audit | AC-3 | M-015; F-059 |

## Testing Strategy

(populated by qa stage)
