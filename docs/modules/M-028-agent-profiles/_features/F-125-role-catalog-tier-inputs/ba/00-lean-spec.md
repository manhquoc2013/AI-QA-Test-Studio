---
feature-id: F-125
feature-name: "Role Catalog Tier & Complexity Inputs"
module-id: M-028
slug: role-catalog-tier-inputs
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-22T10:35:00Z
rework: 2
rework-note: "Rounds 1-2: QA wave-1 report verdict Pass / Gap: none; Changes-requested is a repeated mechanical seat-mutation stamp (_run-claim.json heartbeat 2026-12-22T10:15:52.342Z == round-1 QA completed-at 10:15:52Z; heartbeat 10:19:30.378Z == round-2 QA completed-at 10:19:30Z; same class as M-002/F-106). Round 1 aligned seam names with accepted design/00-design-plan.md and QA oracles; round 2 changed only this frontmatter note. Behavior, BR/NFR, OD and AC-19..AC-22 unchanged."
depends-on: [M-017, M-028]
consumed-by: [M-034/F-112]
features: [F-125]
sources: [feature-brief.md, docs/intel/_intake/TRI-1797929801218-4563.json, phu-luc-P9 §1 §2 §3, ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22 §5, design/00-design-plan.md, qa/07-qa-report-w1.md, services/agent-orchestrator/app/agents/catalog.py:18-84, app/agents/profiles.py:40-78, app/agents/complexity.py:20,64,202-219, app/agents/prompts.py, app/models/bindings.py:1-20, tests/test/test_role_catalog.py:6, tests/test/test_agent_profiles.py:67-80,152]
---

## Phạm vi & Non-goals
- **F-125 Role Catalog Tier & Complexity Inputs (medium):** thêm tầng 0..4 vào catalog role một nguồn (`app/agents/catalog.py`: `analyzer=0`, `orchestrator=1`, `test_architect=2`, `optimizer=3`, `runner_healer=4`; lookup `tier_for_role` qua `normalize_role` — alias `browser_coder` → 3); hàm thuần `adjusted_tier`/`effective_tier` + `TIER_OFFSETS` (`minimal=-1`, `low=0`, `medium=0`, `high=+1`, clamp 1..4 cho role `uses_llm=true`, không signal ⇒ tầng catalog); field tuỳ chọn `tier` (1..4|null) là field thứ 10 của `agents.profiles` để operator ghim tầng từng role gọi LLM (additive, tương thích profile 9 field cũ).
- **Non-goals:** không nối vào `LLMFactory`/runtime chọn model theo tầng (M-034/F-112, M-016/F-120); không đổi công thức complexity M-017; không thêm/đổi role, `uses_llm`, 5 khoá `models.bindings`, prompt registry (byte-identical), schema DB/migration (`SCHEMA_VERSION` = 9), dependency mới; không lưu secret/không thực thi mã; không phơi `tier` trên `GET /agents/roles`/UI (OD-1); không copy mã `knowledges/` (D-10).
## Actors & Flows
- **Actors:** operator cục bộ (Bearer token, audit `local:operator`, settings ladder M-015); catalog `app/agents/catalog.py` (M-028/F-094); `app/agents/complexity.py` (M-017, đọc-only); `Profile` validator/settings `agents.profiles` (F-093); model router M-034/F-112 (consumer tín hiệu, chưa nối trong F-125).
- **Main:** (1) catalog dựng 5 role kèm `tier` mặc định; (2) router gọi `effective_tier(role, signals=TaskSignals, level=..., pinned_tier=profile["tier"])`: `normalize_role` → tầng catalog; nếu profile có `tier` tường minh (int 1..4) thì ghim ngay (bỏ qua complexity); nếu không và có `TaskSignals`/`level` thì `complexity.score`/`level_for_score` → `TIER_OFFSETS` → clamp 1..4 → tầng hiệu lực; (3) `PUT /agents/profiles` (whole-map + `if_revision`, scope) với `tier` → validate typed/miền → 1 row `app_settings` + 1 audit → `GET /agents/profiles` thấy `tier` hoặc `null` trong map hiệu lực.
- **Alternate:** không có `TaskSignals`/`level` ⇒ tầng catalog; alias `browser_coder` ⇒ tầng 3 (`optimizer`); profile cũ không có `tier`/`tier=null` ⇒ validated/cleaned giữ nguyên 9 field, map hiệu lực thêm `tier: null`; role tất định (`uses_llm=false`) ⇒ trả tầng catalog, bỏ qua signals/level/`pinned_tier`.
- **Error:** tra tầng role lạ/không phải str ⇒ `None` không ném lỗi; `tier` sai kiểu (bool/chuỗi/float) ⇒ 422 typed `invalid_type`, ngoài miền 1..4 (0, 5, −1) ⇒ 422 typed `out_of_range`, 0 row `app_settings` + 0 audit; role tất định/role lạ hoặc alias `browser_coder` làm khoá profile ⇒ `unknown_role`; field lạ khác ⇒ `unknown_field`; secret literal ⇒ `secret_literal`; `pinned_tier` ngoài miền ở resolver bị bỏ qua (validate thuộc `profiles.py`); `if_revision` lệch ⇒ 409 `stale_revision`; thiếu/sai token ⇒ 401 trước khi đọc/ghi.
## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-125 Role Catalog Tier & Complexity Inputs | medium | AC-19 (role lạ → None; alias; identity catalog 5 role); AC-20 (missing signals; clamp boundary 1/4; role tất định; level lạ); AC-21 (sai kiểu; ngoài miền 0/5; back-compat profile cũ; override precedence; alias-as-key); AC-22 (bất biến: prompt golden, readiness, bindings, schema 9) |
## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-11 | Catalog là nguồn tầng duy nhất: mỗi role một tầng cố định, không bảng tầng thứ hai; alias `browser_coder` cùng tầng `optimizer` (3) | 5 role == 5 khoá `models.bindings`; alias trả 3 | ra-soat 2026-12-22 §5 bảng; catalog.py:31-46 |
| BR-12 | Tầng hiệu lực role `uses_llm=true` luôn trong 1..4 (không bao giờ 0); tầng 0 = tất định/không gọi LLM; tầng không đổi `uses_llm`/readiness | 2 role LLM; effective tier ∈ [1,4] | ra-soat §5; F-094 AC-8 |
| BR-13 | Không signal ⇒ tầng catalog; profile `tier` tường minh ghim tầng (thắng catalog, bỏ qua điều chỉnh complexity); role tất định không điều chỉnh | override thắng; no-signal == base | ra-soat §5; design OD-4 |
| BR-14 | Mở rộng additive BR-2 (M-028): profile nhận `tier` int 1..4/null; profile thiếu `tier` tương thích 100% profile 9 field cũ; field lạ khác vẫn `unknown_field` | 1 audit row/write; 422 ⇒ 0 row | phu-luc-P9 §2; F-093 AC-2; profiles.py:40-51 |
| BR-15 | Tầng/tín hiệu là dữ liệu trơ, thuần, tất định: 0 network/DB/clock/env/subprocess/eval; không secret | 0 I/O, 0 exec, 0 secret | module-brief §Purpose; D-05; AGENTS.md |
| BR-16 | Không đổi 5 khoá `models.bindings`, shape binding, prompt registry (golden SHA-256), schema DB (0 migration) | `SCHEMA_VERSION == 9` không đổi; golden diff 0 | module-brief §Purpose; F-095 AC-13; F-094 AC-8 |
| NFR-5 | Security — 0 secret thô ở response/log/audit/profile; 0 đường thực thi mã từ dữ liệu | 0 leak / 0 exec | module-brief §Purpose; AGENTS.md |
| NFR-6 | Purity/Determinism — tín hiệu tầng thuần theo input, không phụ thuộc thời gian/môi trường | cùng input ⇒ cùng tầng; 0 I/O | ra-soat §5; §D F-095 |
| NFR-7 | Compatibility — test cũ M-028 (F-093/094/095) xanh không nới kỳ vọng; 0 dependency runtime mới | 0 diff hành vi mặc định | phu-luc-P9 §3; F-095 AC-13 |
## Ràng buộc & Ranh giới dữ liệu/Quyền
- Biên sửa: `app/agents/catalog.py` (tier metadata/lookup + `TIER_OFFSETS`/`adjusted_tier`/`effective_tier`, import thuần `app.agents.complexity`), `app/agents/profiles.py` (field `tier` + validator); `app/agents/prompts.py` không sửa (xác nhận byte-identical); đọc `app/agents/complexity.py` (M-017) + `app/models/bindings.py`; không chạm `app/llm/factory.py`, `app/llm/adapter.py`, `app/agents/runtime.py`, `app/api/agents_router.py` (M-016/F-120, M-034/F-112).
- Dữ liệu: chỉ field `tier` additive trong object `agents.profiles` trên `app_settings` + audit `app_settings_audit` hiện có; 0 settings key mới, 0 DDL/`SCHEMA_VERSION` (vẫn 9).
- Quyền: route `/agents/profiles` sau token gate (401 trước khi đọc/ghi); role tất định/role lạ bị từ chối; profile là dữ liệu trơ, không exec.
- Hợp đồng khoá: 5 role + thứ tự == 5 khoá `models.bindings`; `RoleCatalogEntry(role, uses_llm, mcp_policy_role, prompt_id, prompt_version)` vẫn hợp lệ (tier thêm cuối, default 0); alias `browser_coder` → `optimizer`; prompt golden SHA-256; `WS_EVENT_NAMES` không chạm; không sửa module đã phát hành ngoài seam nêu.
## Open Decisions
- **OD-1** — Có phơi `tier` trên `GET /agents/roles`/UI không: design chọn không trong F-125 (`GET /agents/profiles` tự có `tier`); thêm sau dạng key additive. Owner: solution designer + product owner.
- **OD-2** — `[CẦN BỔ SUNG: bảng ánh xạ level complexity → độ lệch tầng chính thức]`; mặc định `minimal=-1`, `low=0`, `medium=0`, `high=+1`, clamp 1..4; đổi `TIER_OFFSETS` không cần ghi lại dữ liệu. Owner: product owner.
- **OD-3** — Tên field override tầng trong profile: chốt `tier` (int 1..4|null; 0 bị từ chối vì tầng 0 = tất định). Owner: solution designer + product owner.
- **OD-4** — Override `tier` có bị complexity điều chỉnh tiếp không: chốt ghim (bỏ qua complexity). Owner: product owner.
- **OD-5** — Role tất định có tầng (`orchestrator=1`, `runner_healer=4`) nhưng `uses_llm=false`: F-125 chỉ phơi metadata, resolver trả tầng catalog bất kể signal/pin; gọi LLM cho chúng thuộc F-112/F-117. Owner: solution designer.
