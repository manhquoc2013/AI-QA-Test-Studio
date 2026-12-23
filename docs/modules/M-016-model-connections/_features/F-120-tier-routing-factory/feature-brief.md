---
id: F-120
name: "Tier Routing in LLM Factory"
slug: tier-routing-factory
module-id: M-016
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:02Z"
last-updated: "2026-12-23T00:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/app/llm/binding_resolver.py
  - services/agent-orchestrator/app/llm/adapter.py
---

# Feature: Tier Routing in LLM Factory

## Description

F-120 nối router theo tầng (M-034/F-112) vào `LLMFactory`: mỗi lần `client_for(role)`/`runtime_for(role)` resolve model, factory lấy tầng hiệu lực của role (catalog M-028/F-125 + complexity + pin trong profile) từ router và, khi cấu hình định tuyến theo tầng bật, dựng `OpenAICompatibleClient` từ provider record + model của target tầng thay cho model của binding role; `max_tokens` vẫn lấy từ binding role. Factory chỉ tiêu thụ quyết định của router, không giữ bảng tầng thứ hai; call mang `CallContext.tier = str(tier)` để ledger M-029/F-126 ghi nhận tầng. Khi không có cấu hình P9, hành vi giữ nguyên F-060; khi target tầng không dùng được thì degrade về binding role. `FallbackClient` (1 hop), SecretMasker trước mọi lời gọi và budget guard giữ nguyên.

## Business Intent

Để model rẻ hơn phục vụ tác vụ đơn giản và model mạnh hơn phục vụ tác vụ phức tạp, runtime thật cần gọi đúng model theo tầng đã quyết định thay vì một model cố định cho mỗi role — đồng thời không được phá các bảo đảm đã phát hành của M-016 (fallback một hop, zero-leak secret, trần ngân sách) và không buộc người dùng cấu hình lại gì.

## Flow Summary

Main: `AgentRuntime` gọi `LLMFactory.runtime_for(role)` → router M-034/F-112 trả tầng hiệu lực + target `(provider_id, model)` cho role → factory đọc provider record, dùng model của route (giữ `max_tokens` và `fallback` từ binding role) → resolve secret ref trong tiến trình → dựng `OpenAICompatibleClient` + `FallbackClient` → mang `CallContext.tier = str(tier)` → `LedgeredClient` ghi 1 row `llm_usage` kèm tier; adapter chạy SecretMasker trước request; runtime áp budget guard như cũ.
Alternate: không có cấu hình định tuyến theo tầng (mặc định tắt) → đường F-060 y cũ; role tất định (tầng 0) → không route; đổi cấu hình route/binding → lần resolve kế tiếp dùng giá trị mới, không restart.
Error: route thiếu/không dùng được (không có target cho tầng, provider unknown/disabled, router trả lỗi) → degrade về binding role; cả hai không dùng được → `ModelNotConfigured(role, code)` như F-060; lỗi retryable 5xx/timeout của routed primary → 1 hop fallback, không chain; 401/403/404/429 → không fallback; vượt hạn token/cost → `BudgetExceeded`; ref không resolve được → message nêu role + provider + scheme, không nêu key/value.

## Acceptance Criteria

- F-120-AC-1 (Must): Given cấu hình định tuyến theo tầng bật và router M-034/F-112 trả target `(provider_id, model)` cho tầng hiệu lực của role gọi LLM, when `LLMFactory.runtime_for(role)`/`client_for(role)`, then client được dựng từ provider record của `provider_id` đó với `_model` = model của target (không phải model của binding role), `_timeout`/`secret_ref` theo provider record, `max_tokens` vẫn từ binding role, call mang `CallContext.tier = str(tier)` để row `llm_usage` ghi tầng đó, và mỗi lần resolve đọc cấu hình hiện hành nên đổi route có hiệu lực ở lần kế tiếp không cần restart. [nguồn: "`app/llm/factory.py`, `binding_resolver.py`, `adapter.py`: resolve model theo tầng qua router; giữ `FallbackClient`, SecretMasker, budget guard"; "khi đổi `models.bindings` qua `PUT`, then lần `runtime_for` kế tiếp dựng binding mới mà không cần restart tiến trình" (F-060-AC-4)] [derived: `CallContext.tier` và `max_tokens` từ binding role]
- F-120-AC-2 (Must): Given không có cấu hình định tuyến theo tầng (chưa có settings P9/route tắt mặc định), when bất kỳ role nào resolve qua `LLMFactory`, then hành vi giống hệt F-060 — client dùng provider + model của `models.bindings[role]`, cùng fallback/`/healthz`/`ModelNotConfigured` code, ledger không đổi (tier `unassigned`), 5 khoá + shape `models.bindings` không đổi — và toàn bộ test M-016 hiện có xanh không nới kỳ vọng. [nguồn: "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9"; "Không đổi 5 khoá `models.bindings`, shape binding" (F-125 BR-16)]
- F-120-AC-3 (Must): Given role và tầng, when factory quyết định có route hay không, then chỉ role `uses_llm=true` (`test_architect`, `optimizer`) nhận route; role tất định (`analyzer` tầng 0) và role không gọi LLM không bao giờ bị route sang model; alias `browser_coder` được xử lý như `optimizer` (tầng 3); role lạ vẫn ném `ValueError` như hiện tại; factory dùng tầng hiệu lực của router/F-125 (luôn trong 1..4 cho role LLM), không tự tính lại tầng hay giữ bảng tầng thứ hai. [nguồn: "Tầng hiệu lực role `uses_llm=true` luôn trong 1..4 (không bao giờ 0); tầng 0 = tất định/không gọi LLM" (F-125 BR-12); "alias `browser_coder` cùng tầng `optimizer` (3)" (F-125 BR-11)]
- F-120-AC-4 (Must): Given một call đã được route theo tầng, when provider chính lỗi retryable (5xx/timeout theo F-059), then `FallbackClient` thực hiện đúng một hop tới fallback của binding role (không chain); when provider chính trả 401/403/404/429, then không fallback; provider `enabled=false` không bao giờ được chọn làm target route. [nguồn: "giữ `FallbackClient`"; "Fallback tối đa một, chỉ khi 5xx/timeout, không chain; provider `enabled=false` không bind được" (M-016 BR-4)] [derived: nguồn fallback là `fallback` của binding role — xem OD-1]
- F-120-AC-5 (Must): Given một call được route theo tầng có payload chứa sentinel secret, when adapter gửi request ra ngoài, then payload đã qua SecretMasker (không sentinel nào rời tiến trình), secret vẫn chỉ được resolve trong factory từ `secret_ref` của provider, và thông điệp lỗi/`ModelNotConfigured` chỉ nêu role + provider + scheme của ref, không nêu tên key hay giá trị; leak-scan log/DB sau 20 call routed + 5 lỗi resolve = 0 finding. [nguồn: "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù)" (P9 §5); "`SecretMasker` chạy trước mọi lời gọi LLM" (AGENTS.md)]
- F-120-AC-6 (Must): Given ngân sách token/cost của run đã đặt, when một call tier-routed chạy, then nó vẫn được ghi đúng 1 row `llm_usage` như F-096/F-126 (kèm tier) và bị charge theo model đã route (`estimate_cost` dùng model của client), vượt hạn thì ném `BudgetExceeded` đúng như hiện tại; bật/tắt route không bao giờ bỏ qua budget guard. [nguồn: "giữ `FallbackClient`, SecretMasker, budget guard" (P9 §2); "`BudgetExceeded`" (`app/agents/runtime.py:111,575-605`)] [derived: `estimate_cost` theo model đã route]
- F-120-AC-7 (Must): Given router không trả target cho tầng hiệu lực, or target trỏ provider unknown/disabled, or router trả lỗi, when factory resolve role, then degrade về binding role (provider + model của `models.bindings[role]`) thay vì crash hay đoán model khác; nếu binding role cũng không dùng được then ném `ModelNotConfigured` với `role` và `code` hiện có (`binding_unbound`/`provider_unknown`/`provider_disabled`/`model_not_configured`); `/healthz` vẫn HTTP 200 và không treo. [nguồn: "Thiếu cấu hình không chặn boot: `/healthz` 200 + `degraded` + `missing_roles`" (M-016 BR-5); F-060-AC-3] [derived: thứ tự degrade route → binding role]

## In Scope

- `app/llm/factory.py`, `app/llm/binding_resolver.py`, `app/llm/adapter.py` (chỉ additive): tiêu thụ quyết định router M-034/F-112 để resolve provider record + model theo tầng hiệu lực của role; giữ `FallbackClient`, SecretMasker, budget guard; ghi `CallContext.tier = str(tier)` khi routing bật.
- Degrade route → binding role → `ModelNotConfigured`; đọc cấu hình mỗi lần resolve (không restart).
- Test: `services/agent-orchestrator/tests/test/test_llm_tier_routing.py` (mới) + mở rộng `tests/test/test_llm_factory.py`.

## Out of Scope

- Tính tầng hiệu lực, API/khoá settings tier route, endpoint HTTP, đề xuất/xếp hạng model (M-034/F-112, M-034/F-113).
- Metadata/`effective_tier` trong catalog và `tier` của profile (M-028/F-125 đã land).
- Cột `tier`, `role_model_stats`, DDL/migration (M-029/F-126, M-002/F-106).
- Đổi 5 khoá/shape `models.bindings`, route `/models*`, UI desktop, `runtime.py`/công thức budget, secret store.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| LLMFactory (in-process) | read | đọc route/binding/provider mỗi lần resolve; không ghi settings |
| M-034 router | read | cung cấp tầng hiệu lực + target `(provider_id, model)` |
| SecretMasker | enforced | mask outbound trước mọi lời gọi LLM; không bao giờ bị route bỏ qua |
| operator | read | cấu hình route qua M-034/F-112 (sau token gate); `/healthz` không mở secret (TM-4) |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| TierRoute (M-034/F-112 sở hữu) | tầng 1..4 → `provider_id`, `model`; cờ opt-in | `[CẦN BỔ SUNG: tên khoá settings và shape target tier route của M-034/F-112]`; mặc định tắt |
| RoutedBinding (`ResolvedBinding` mở rộng) | role, effective_tier, provider_id, base_url, model, max_tokens, timeout, secret_ref, fallback, nguồn route (`tier`/`role_binding`) | sinh tại thời điểm resolve; `api_key` chỉ trong bộ nhớ, không log |
| CallContext.tier | nhãn `str(tier)` theo F-126 | `None`/không có ⇒ ledger `"unassigned"` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F120-1 | Factory chỉ dùng tầng hiệu lực từ router M-034/F-112 (nguồn F-125 catalog + complexity + profile pin); không có bảng tầng thứ hai trong `app/llm` | resolve | P9 §2 F-120; F-125 BR-11/BR-13 |
| BR-F120-2 | Opt-in, mặc định tắt; không có settings route P9 ⇒ hành vi y F-060; không đổi 5 khoá/shape `models.bindings` | resolve | P9 §5; F-125 BR-16 |
| BR-F120-3 | Chỉ role `uses_llm=true` (`test_architect`, `optimizer`) được route; tầng 0 tất định không gọi LLM; alias `browser_coder` = `optimizer` (3) | resolve | F-125 BR-11/BR-12 |
| BR-F120-4 | Route không dùng được (thiếu target, provider unknown/disabled, router lỗi) ⇒ degrade về binding role; cả hai không dùng được ⇒ `ModelNotConfigured(role, code)` | resolve | F-060 AC-3; M-016 BR-5; OD-1 |
| BR-F120-5 | Fallback tối đa một hop giữ policy F-059 (chỉ 5xx/timeout, không chain, không fallback với 401/403/404/429) | client | P9 §2 "giữ `FallbackClient`"; M-016 BR-4 |
| BR-F120-6 | SecretMasker chạy trước mọi lời gọi LLM kể cả tier-routed; secret resolve chỉ trong factory; message/log nêu role + provider + scheme ref, không nêu key/value | client | P9 §2/§5; ADR-006 |
| BR-F120-7 | Budget guard giữ nguyên: 1 row `llm_usage`/call (kèm tier), charge token/cost theo model đã route (`estimate_cost`), vượt hạn ⇒ `BudgetExceeded` | runtime/ledger | P9 §2 "giữ … budget guard"; F-126 BR-9; `runtime.py:111,575-605` |
| BR-F120-8 | Đọc route/binding/provider mỗi lần resolve (không cache vĩnh viễn); đổi cấu hình có hiệu lực ở lần kế tiếp, không restart | resolve | F-060 AC-4; NFR-4 M-016 |

## Testing Strategy

(populated by qa stage)
