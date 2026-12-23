---
module: M-016
feature: F-120
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
sources: [docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md §2/§3/§4/§5, feature-brief.md (F-120), M-016 F-059/F-060 briefs + ba/00-lean-spec.md, M-028/F-125 + M-029/F-126 lean spec, docs/intel/_intake/TRI-1797929801218-4563.json, app/llm/factory.py, binding_resolver.py, adapter.py, usage.py:109-119, app/models/bindings.py]
features: [F-120]
depends-on: M-034 (F-112 router API — chưa có BA/design)
---

## Phạm vi & Non-goals
- **F-120 Tier Routing in LLM Factory (medium, mục tiêu 5, phụ thuộc M-034):** `LLMFactory` + `binding_resolver` tiêu thụ quyết định router M-034/F-112 để dựng client theo tầng hiệu lực của role (provider record + model của target tầng; `max_tokens`/fallback từ binding role); ghi `CallContext.tier = str(tier)` cho ledger F-126; giữ `FallbackClient` (1 hop), SecretMasker trước mọi lời gọi, budget guard; opt-in mặc định tắt, tương thích ngược F-060; degrade route → binding role khi route không dùng được. `[CẦN BỔ SUNG: tên API router và khoá settings tier route của M-034/F-112]`
- **Non-goals:** không định nghĩa/tính tầng hiệu lực, không settings/API/route HTTP tier route, không đề xuất/xếp hạng model (M-034/F-112 + F-113); không thêm tầng vào catalog/`effective_tier` (M-028/F-125 đã land); không đổi cột/schema ledger, `role_model_stats`, DDL/migration (M-029/F-126, M-002/F-106); không đổi 5 khoá/shape `models.bindings`, route `/models*`, UI; không sửa `runtime.py`/công thức budget, secret store; không copy mã `knowledges/` (D-10).

## Actors & Flows
- **Actors:** `LLMFactory` (`app/llm/factory.py`) + `binding_resolver.py` + `adapter.py` (consumer, chủ sở hữu F-120); router M-034/F-112 (nguồn tầng hiệu lực + target); catalog/complexity F-125/M-017 (read-only); `AgentRuntime` + `LedgeredClient` + `CallContext` (F-096/F-126, budget guard M-017); `FallbackClient`/`OpenAICompatibleClient` (F-060); SecretMasker (ADR-006); operator cục bộ (Q-04).
- **Main:** runtime gọi `runtime_for(role)`/`client_for(role)` → router trả `(effective_tier, target provider_id+model)` → factory đọc provider record của target, dựng `OpenAICompatibleClient` với model của route + `max_tokens`/`fallback` từ `models.bindings[role]`, resolve secret ref chỉ trong factory → `FallbackClient` bọc ngoài → call mang `CallContext.tier = str(tier)` → 1 row `llm_usage` kèm tier; SecretMasker mask payload trước request; budget guard chạy như cũ.
- **Alternate:** không có cấu hình P9/tier route tắt mặc định ⇒ đường F-060 y cũ; role tất định (tầng 0, `uses_llm=false`) ⇒ không route; alias `browser_coder` ⇒ `optimizer` (tầng 3); đổi route/binding/provider ⇒ lần resolve kế tiếp dùng giá trị mới, không restart.
- **Error:** không có target cho tầng, target trỏ provider unknown/disabled, hoặc router lỗi ⇒ degrade về binding role; binding role cũng không dùng được ⇒ `ModelNotConfigured(role, code)` như F-060; routed primary lỗi 5xx/timeout ⇒ đúng 1 hop fallback, không chain; 401/403/404/429 ⇒ không fallback; vượt trần token/cost ⇒ `BudgetExceeded`; ref không resolve được ⇒ message nêu role + provider + scheme, không nêu key/value.

## Acceptance Index
| Feature | AC (ưu tiên) — taxonomy edge | Đích kiểm | Đối chứng âm |
|---|---|---|---|
| F-120 Tier Routing in LLM Factory | F-120-AC-1 (Must) routed target + tier vào context + freshness; F-120-AC-2 (Must) back-compat opt-in off; F-120-AC-3 (Must) role tất định/unknown/alias; F-120-AC-4 (Must) fallback retryable vs non-retryable; F-120-AC-5 (Must) zero-leak secret; F-120-AC-6 (Must) budget vượt hạn; F-120-AC-7 (Must) route thiếu/lỗi → degrade | `tests/test/test_llm_tier_routing.py` (mới), `tests/test/test_llm_factory.py`, `tests/test/test_model_bindings.py` | route lọt khi tắt; role tất định bị route; fallback 2 hop; sentinel rời tiến trình; budget bị bỏ qua; crash khi route lỗi |

Toàn văn tiêu chí nằm trong `_features/F-120-tier-routing-factory/feature-brief.md §Acceptance Criteria` (nguồn duy nhất). **Cổng kiểm** (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py` (cwd `.`). Không gọi model/mạng thật.

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-1 | Factory chỉ dùng tầng hiệu lực từ router M-034/F-112 (nguồn F-125 catalog + complexity + pin profile); không bảng tầng thứ hai trong `app/llm` | 0 hằng bảng tầng trong `app/llm/*`; 1 nguồn `effective_tier` | P9 §2 F-120; F-125 BR-11/BR-13 |
| BR-2 | Opt-in mặc định tắt; không có settings P9 ⇒ hành vi y F-060; không đổi 5 khoá/shape `models.bindings` | không settings route ⇒ 0 khác biệt output/ledger; bindings vẫn 5 khoá | P9 §5; F-125 BR-16 |
| BR-3 | Chỉ role `uses_llm=true` (`test_architect`, `optimizer`) được route; tầng 0 tất định không gọi LLM; alias `browser_coder` = `optimizer` (3) | role tất định ⇒ 0 lời gọi LLM, 0 route | F-125 BR-11/BR-12 |
| BR-4 | Route không dùng được (thiếu target, provider unknown/disabled, router lỗi) ⇒ degrade về binding role; cả hai không dùng được ⇒ `ModelNotConfigured(role, code)` | 4 mã `code` hiện có giữ nguyên; 0 crash; `/healthz` 200 | F-060 AC-3; M-016 BR-5; OD-1 |
| BR-5 | Fallback tối đa một hop giữ policy F-059 (chỉ 5xx/timeout, không chain, không fallback với 401/403/404/429) | 1 hop tối đa; 429/401/403/404 ⇒ 0 hop | P9 §2 "giữ `FallbackClient`"; M-016 BR-4 |
| BR-6 | SecretMasker chạy trước mọi lời gọi LLM kể cả tier routed; secret resolve chỉ trong factory; message/log nêu role + provider + scheme ref, không nêu key/value | leak-scan sau 20 call routed + 5 lỗi resolve = 0 finding | P9 §2/§5; ADR-006 |
| BR-7 | Budget guard giữ nguyên: 1 row `llm_usage`/call (kèm tier), charge token/cost theo model đã route (`estimate_cost`), vượt hạn ⇒ `BudgetExceeded` | 1 row/call; vượt hạn ⇒ đúng `BudgetExceeded` | P9 §2 "giữ … budget guard"; F-126 BR-9; `runtime.py:111,575-605` |
| BR-8 | Đọc route/binding/provider mỗi lần resolve (không cache vĩnh viễn); đổi cấu hình có hiệu lực ở lần kế tiếp, không restart | 2 lần resolve liên tiếp sau đổi cấu hình ⇒ target mới | F-060 AC-4; NFR-4 M-016 |
| NFR-1 (security) | Zero-leak outbound cho call tier routed | 0 sentinel/key trong request, log, DB, error message | ADR-006; P9 §5 |
| NFR-2 (compatibility) | Không hồi quy hành vi đã phát hành của M-016 | toàn bộ test F-057..F-060 xanh, không nới kỳ vọng | P9 §5 |
| NFR-3 (maintainability) | Không thêm dependency runtime, bảng hay migration mới | 0 dòng `pyproject` dependency; `SCHEMA_VERSION` không đổi | AGENTS.md; P9 §5 |
| NFR-4 (freshness) | Cấu hình tier route đổi ⇒ có hiệu lực lần kế tiếp | 0 restart; 0 stale cache | F-060 AC-4 |

## Constraints & Data / Permission Boundaries
- **Quyền:** Q-04 một người dùng cục bộ, không RBAC; F-120 không thêm route/settings key (cấu hình tier route thuộc M-034/F-112 sau cùng token gate); `/healthz` chỉ readiness và không mở secret (TM-4).
- **Dữ liệu:** route là giá trị settings, không bảng/migration mới; secret chỉ là `secret_ref`, resolve chỉ trong factory; `CallContext.tier` là nhãn `str(tier)` khớp `normalize_tier` F-126 (`^[a-z0-9][a-z0-9_-]{0,31}$`); ledger content-free.
- **Seam tái dùng (không viết lại):** `catalog.effective_tier` (F-125), `LLMFactory`/`FallbackClient`/`OpenAICompatibleClient` (F-060), `resolve_binding` + `ModelNotConfigured` (F-059), `mask`/`mask_value` (ADR-006), `LedgeredClient`/`CallContext`/`estimate_cost` (F-096/F-126), `BudgetExceeded` (runtime M-017).
- **Ranh giới ghi:** `app/llm/factory.py`, `app/llm/binding_resolver.py`, `app/llm/adapter.py` (chỉ additive) + test F-120; không sửa `app/agents/*`, `app/llm/usage.py`, `runtime.py`, `migrations.py`, `app/models/bindings.py`, `docs/intel/**`.
- **Phụ thuộc chéo:** P9 §3 đợt 2 ghi "Cần `M-034` (router API)"; hôm nay M-034 chưa có BA/design nên F-120 viết theo seam giả định ở OD-1/OD-2 và mock tại seam khi build.

## Open Decisions
| ID | Câu hỏi / thiếu dữ liệu | Mặc định đã lấy | Owner |
|---|---|---|---|
| OD-1 | `[CẦN BỔ SUNG: tên hàm/khoá settings tier route và shape target `(provider_id, model)` của M-034/F-112; fallback của target lấy từ đâu]` | F-120 tiêu thụ một lookup in-process cho `(role, effective_tier)` trả target hoặc rỗng; cờ opt-in tắt mặc định; fallback lấy từ `models.bindings[role].fallback` | M-034 designer + solution designer |
| OD-2 | `[CẦN BỔ SUNG: có ghi tầng hiệu lực vào ledger ngay cả khi tier routing tắt không]` | Không ghi khi routing tắt (giữ `unassigned`) để diff 0 với caller cũ F-126 | M-034 + M-029 designer |
| OD-3 | Có phơi trạng thái "tier routing bật/target đã chọn" trên `/healthz` hay resolved payload không | Không thêm field ở F-120; dấu vết duy nhất là cột `tier` trong ledger | solution designer + product owner |
