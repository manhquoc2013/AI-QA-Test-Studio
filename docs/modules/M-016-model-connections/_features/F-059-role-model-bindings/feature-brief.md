---
id: F-059
name: Role → Model Bindings
slug: role-model-bindings
module-id: M-016
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:50Z
last-updated: 2026-12-10T10:16:48Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/models/bindings.py
  - services/agent-orchestrator/app/api/model_bindings_router.py
  - services/agent-orchestrator/app/llm/binding_resolver.py
  - services/agent-orchestrator/tests/test/test_model_bindings.py
---
# Feature: Role \u2192 Model Bindings

## Description

F-059 lưu ánh xạ **5 role → model binding** trong một key có schema, `models.bindings`: mỗi role tro toi `{provider_id, model, max_tokens, fallback}`. Nam role là danh sách đóng lấy từ mã hiện có: `test_architect`, `analyzer`, `optimizer`, `runner_healer`, `orchestrator` (`app/agents/*.py`). Binding chỉ là dữ liệu: nó không tạo client, không gọi mạng; F-060 đọc nó qua factory. Vì nằm trong settings store, mọi thay đổi có revision + audit và phát `settings.changed` sau commit, không cần bảng mới.

## Business Intent

Mỗi agent có nhu cầu model khác nhau (TestArchitect cần model mạnh, RunnerHealer cần model nhanh/rẻ). Người dùng phải chỉ định được role nào dùng provider/model nào, thấy rõ role nào chưa bind, và có một fallback duy nhất để lỗi 5xx/timeout của provider chính không làm chết cả bước chạy — mà không phải sửa code hay biến môi trường.

## Flow Summary

Main: `GET /models/bindings` trả map 5 role (role chưa bind hiện `null`) → `PUT /models/bindings` với `{bindings, if_revision}` → validate từng role (role thuộc danh sách đóng; `provider_id` tồn tại và `enabled=true`; `max_tokens` 1..32768; `fallback` tối đa một, không trỏ về chính nó, không chain) → `SettingsStore.write` → 200 kèm revision. Alternate: xoá binding của một role → role đó trở lại "unbound" và lần resolve kế tiếp báo lỗi nêu tên role. Error: 422 `unknown_role`/`provider_unknown`/`provider_disabled`/`invalid_fallback`, 409 revision cũ; F-060 resolve khi role chưa bind → `ModelNotConfigured` nêu tên role.

## Acceptance Criteria

- F-059-AC-1 (Must): Given payload `models.bindings`, when luu, then chi 5 role `test_architect/analyzer/optimizer/runner_healer/orchestrator` duoc nhan; role khac bi tu choi 422 `unknown_role`; moi entry co `provider_id`, `model`, `max_tokens` trong 1..32768 va `fallback` nullable. [nguồn: "5 roles -> model/binding with fallback"; §C F-059]
- F-059-AC-2 (Must): Given mot role chua co binding, when F-060 resolve role do, then loi `ModelNotConfigured` co `role` trong message va trong `/healthz.models.missing_roles`, khong fallback ngam sang role khac. [nguồn: "role chưa bind → lỗi nêu tên role"]
- F-059-AC-3 (Must): Given binding `{provider_id: P, model: M}`, when resolve, then factory nhan dung `base_url`, `model` cua binding (binding thang model mac dinh cua provider), `timeout` va `secret_ref` cua P; P khong ton tai → 422 `provider_unknown`, P `enabled=false` → 422 `provider_disabled`. [nguồn: "binding giải ra provider đúng"]
- F-059-AC-4 (Must): Given provider chinh tra 5xx hoac timeout, when mot step chay, then chi **mot** lan fallback sang `fallback.provider_id`; 401/403/404/429 khong fallback; fallback cung loi thi step FAILED — khong co lan thu ba. [nguồn: "fallback (<=1, 5xx/timeout only)"; seed "fallback chỉ khi 5xx/timeout, tối đa 1 lần"]
- F-059-AC-5 (Must): Given `fallback` tro toi provider khong ton tai, dang tat, hoac chinh binding do, when luu, then 422 `invalid_fallback`, 0 row, 0 audit. [nguồn: "fallback (<=1, 5xx/timeout only)"]
- F-059-AC-6 (Must): Given binding da co revision n, when `PUT` voi `if_revision` cu, then 409 kem `current_revision`, 0 row moi va 0 audit; moi write thanh cong tao dung mot audit row va phat `settings.changed` sau commit. [nguồn: "5 roles -> model/binding with fallback"; M-015/F-056]

## In Scope

- Key `models.bindings` (một giá trị object, scope `global/workspace/project`) + validator cho 5 role.
- Route `GET/PUT /models/bindings` sau cổng token TM-1; `GET` trả cả role chưa bind dưới dạng `null`.
- Ngữ nghĩa fallback: tối đa một, chỉ khi 5xx/timeout, không chain — phần thực thi nằm ở F-060.

## Out of Scope

- CRUD provider (F-057), secret/test (F-058), dựng client và healthz (F-060).
- Chọn model theo từng request, A/B test, cost routing, override theo project ngoài ladder của M-015.
- Thêm role mới vào runtime (thay đổi danh sách đóng là quyết định của kiến trúc, không phải của feature này).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator (người dùng cục bộ, Q-04) | write | một map 5 role qua `PUT /models/bindings` |
| M-016/F-060 (factory) | read | resolve binding theo role, không tự suy luận |
| M-017/F-062 | read | đọc `max_tokens` hiệu lực của binding cho effort policy |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| RoleBinding | role, provider_id, model, max_tokens, fallback | `role` ∈ 5 role đóng; `provider_id` phải tồn tại + `enabled=true`; `max_tokens` 1–32768 |
| FallbackRef | provider_id, model | tối đa một; không trỏ chính binding; không chain |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F059-1 | Danh sách role là đóng: thêm role là thay đổi kiến trúc, không phải dữ liệu | validate | `app/agents/*.py` |
| BR-F059-2 | Fallback chỉ khi 5xx/timeout, tối đa 1 lần, không chain | resolve/execute | seed §D F-059 |
| BR-F059-3 | Binding không tạo client và không gọi mạng; chỉ F-060 dựng client | boundary | ADR-017 §5 |
| BR-F059-4 | Binding là giá trị của key `models.bindings`, không bảng riêng | storage | ADR-015; §E |

## Testing Strategy

- File mới: `services/agent-orchestrator/tests/test/test_model_bindings.py`.
- Bắt buộc: role lạ; role chưa bind → lỗi nêu tên; binding → đúng base_url/model; provider tắt/không tồn tại; 401/429/5xx/timeout × fallback đếm số lần; fallback chain bị từ chối; 409 stale + audit.
- Cổng (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_model_bindings.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`.
