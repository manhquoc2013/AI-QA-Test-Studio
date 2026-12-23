---
module-id: M-034
module-name: "Model Router"
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
depends-on: [M-004, M-016, M-028, M-029]
features: [F-112, F-113]
sources: [module-brief.md §Purpose, docs/intel/_intake/TRI-1797929801218-4563.json, reports/AI-QA-Test-Studio-6748236e4895/ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.5/§5, docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md, F-125, F-126]
---

# BA Lean Spec — Model Router (M-034)

## Phạm vi & Non-goals
- Trong phạm vi: F-112 quyết định tầng + binding theo role cho LLMFactory (M-016/F-120); F-113 chấm điểm cặp (role, model) và sinh gợi ý qua `GET /models/recommendations` cho Configuration Center (M-020/F-121).
- Non-goals: tự động áp gợi ý/đổi model; scheduler nền; đổi shape `models.bindings` hay schema (`llm_usage.tier` thuộc M-002/F-106 + M-029/F-126); `binding_resolver`/`FallbackClient`/budget guard/`SecretMasker` (M-016); `effective_tier`/profile `tier` (M-028/F-125); `complexity.py` (M-017); judge M-030; UI M-020/F-121.
- Tra usage/cost ledger trong bước route: giả định F-112 không đổi tầng/binding theo ledger vì nguồn không nêu quy tắc; tín hiệu ledger thuộc F-113 (OD-6, owner BA).

## Actors & Flows
- Actors: Operator (loopback token), LLMFactory (M-016/F-120, consumer in-process), Configuration Center (M-020/F-121, read-only), M-029/F-126 ledger (nguồn đọc), M-030 (nguồn quality tùy chọn).
- Main (F-112): `normalize_role(role)` → `catalog.effective_tier` (profile pin > tầng catalog + complexity M-017, clamp 1..4) → tầng T → entry `models.tier_bindings[T]` nếu có, nếu không `models.bindings[role]` → `RoutingDecision` (tier_label=str(T)) → F-120 đặt `CallContext.tier` → F-126 ghi ledger.
- Alternate: role `uses_llm=false` ⇒ `binding=null, source="none"` (không gọi LLM); tier map vắng ⇒ hành vi baseline F-059/F-060; F-113 dưới `min_calls` hoặc không có ứng viên tốt hơn ⇒ `suggestions=[]`.
- Error: role lạ ⇒ `unknown_role`; entry tier trỏ provider disabled/xoá ⇒ `tier_binding_unusable`, 0 model call, không tự hạ tầng; settings/query sai ⇒ 422 typed, 0 row + 0 audit; thiếu token ⇒ 401 trước khi đọc; DB rỗng ⇒ 200 `suggestions=[]`.

## Acceptance Index
- F-112: AC-1 (Must), AC-2 (Must), AC-3 (Must), AC-4 (Must), AC-5 (Must — invalid/unknown external input), AC-6 (Must — regression, back-compat)
- F-113: AC-7 (Must), AC-8 (Must — insufficient data, null input), AC-9 (Must — empty candidate set), AC-10 (Must — no side effect), AC-11 (Must — auth 401, invalid query 422), AC-12 (Must — invalid config 422, empty default)

## Business Rules & NFR
| ID | Rule / NFR | Characteristic & target | Source |
|---|---|---|---|
| BR-1 | Tầng hiệu lực: pin profile > catalog + complexity, clamp 1..4; role tất định giữ tầng catalog | deterministic, same input → same tier | F-125; report §5 |
| BR-2 | Không entry tier ⇒ `models.bindings[role]`; tier map vắng = baseline | identical payload/call count | F-059; report §4.5 |
| BR-3 | Entry tier lỗi tại runtime ⇒ từ chối `tier_binding_unusable`, không silent downgrade | 0 model call | derived |
| BR-4 | Gợi ý chỉ cố vấn; không tự ghi settings/bindings; duyệt = PUT bindings hiện có | 0 auto-write | report §5 |
| BR-5 | `null` không coi là 0/tốt nhất; `calls < min_calls` ⇒ không gợi ý; ≤ 1 gợi ý/role | deterministic | derived |
| BR-6 | Ngưỡng là settings non-secret (M-015): 1 audit row/write; 422 ⇒ 0 row + 0 audit | audit exact | M-015 |
| NFR-1 | Performance: quyết định route thuần, không I/O | ≤ 1 ms/decision (derived) | report §4.5 |
| NFR-2 | Security: route/gợi ý không chứa prompt, response, secret; route sau loopback token | 0 leak; 401 trước khi đọc | ADR-006; F-126 |
| NFR-3 | Compatibility: 0 migration/DDL, 0 dependency runtime mới, test M-016/M-028/M-029 xanh | 0 diff schema | TRI-1797929801218-4563 |
| NFR-4 | Audit/Logging: cột/label tier trong `llm_usage` ghi qua `CallContext.tier` (F-126) | 1 row/provider call | F-126 |

## Constraints & data/permission boundaries
- Chỉ đọc: `role_model_stats`/`llm_usage`, `models.bindings`, provider records, pricing catalog (F-097), settings. Ghi duy nhất qua settings ladder M-015 (`models.tier_bindings`, `models.recommend.*`); không ghi ledger/bindings/schema.
- Quality theo cặp (role, model): giả định là input map tùy chọn do M-030 cung cấp khi có; thiếu ⇒ `quality=null` (OD-3).
- Ngưỡng mặc định F-113 (giả định derived, OD-2): `min_calls=20`, `error_rate_threshold=0.10`, `cost_usd_per_mtok_threshold=5.0`, `min_saving_pct=25`, `quality_tolerance=0.05`.
- Tier→binding: settings key mới do nhà thiết kế đặt tên/shape (đề xuất `models.tier_bindings`, khoá `"1"`..`"4"` → binding); không sửa `models.bindings` 5 khoá × 4 field.

## Open Decisions
- OD-1 (solution designer): tên/shape settings key tier→binding và tên hàm/API router (đề xuất `app/llm/router.py`).
- OD-2 (product owner): bộ ngưỡng mặc định + đơn vị ngưỡng chi phí.
- OD-3 (solution designer + BA): nguồn quality per (role, model) từ M-030; hiện default `null`.
- OD-4 (solution designer): entry tier lỗi tại runtime — spec chọn từ chối; xác nhận không hạ xuống binding role.
- OD-5 (product owner): gợi ý tính theo yêu cầu tại lần đọc hay thêm job nền; spec chọn theo yêu cầu.
- OD-6 (BA + product owner): quy tắc dùng tín hiệu usage/cost ledger trong quyết định route của F-112; spec chọn không đổi tầng/binding theo ledger.
