---
id: F-060
name: Runtime Wiring & Degrade
slug: runtime-wiring-factory
module-id: M-016
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:52Z
last-updated: 2026-12-10T10:16:55Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_llm_factory.py
---
# Feature: Runtime Wiring \u0026 Degrade

## Description

F-060 nối cấu hình đã lưu vào runtime thật: `LLMFactory` đọc `models.providers` + `models.bindings`, resolve `secret_ref` trong tiến trình qua `resolve_secret` (`app/security/secrets.py:111`), và dựng `OpenAICompatibleClient` (`app/llm/adapter.py:66-140`) với `base_url`/`model`/`timeout` của provider và `api_key` chỉ tồn tại trong bộ nhớ. `create_app()` cấu hình runtime bằng factory; khi chưa có cấu hình, service **vẫn boot** và `GET /healthz` báo trạng thái `degraded` kèm role còn thiếu. Không nhánh nào đọc `os.environ` cho `base_url`/`model` và không nhánh nào ghi key ra log.

## Business Intent

Trước F-060, cấu hình provider/binding chỉ là dữ liệu chết: runtime vẫn dựng `ScriptedLLM`/client từ tham số. Người dùng cần một đường duy nhất "lưu cấu hình → agent chạy thật model đó" mà không sửa env hay khởi động lại tiến trình bằng tay; và khi cấu hình thiếu, họ cần một thông điệp hành động được thay vì một lỗi 500 hoặc một service không boot.

## Flow Summary

Main: boot → `create_app` dựng `SettingsStore` → `LLMFactory(store, secret_store)` → `runtime_for(role)`: đọc binding của role → đọc provider (phải `enabled=true`) → `resolve_secret(secret_ref)` → dựng `OpenAICompatibleClient(base_url, api_key, model, timeout)` → `AgentRuntime(client)`. Alternate: chưa có provider/binding → factory không raise ở boot; `/healthz` thêm `models: {status: "degraded", configured_roles: [], missing_roles: [5 role], message}`. Error: role chưa bind → `ModelNotConfigured(role)` khi resolve; ref không resolve được → loi `UnresolvableSecretRefError` duoc boc thanh `ModelNotConfigured` voi ten provider (khong co key trong message); provider `enabled=false` → `ModelNotConfigured`; moi nhanh deu khong ghi secret ra log.

## Acceptance Criteria

- F-060-AC-1 (Must): Given mot provider da bat va mot binding hop le, when `LLMFactory.runtime_for(role)`, then tra `AgentRuntime` mang `OpenAICompatibleClient` voi `_url` = `{base_url}/chat/completions`, `_model` = model cua binding va `_timeout` = timeout cua provider; khong con `ScriptedLLM` trong duong boot that. [nguồn: "LLMFactory wiring real runtime"; seed "boot có cấu hình dùng `OpenAICompatibleClient`"]
- F-060-AC-2 (Must): Given cau hinh day du trong settings, when boot qua `create_app`, then `app.state` mang factory da cau hinh va moi role trong 5 role resolve duoc client; khong co bien moi truong nao ngoai `secret_ref` duoc doc cho `base_url`/`model` (kiem bang cach chay voi env rong). [nguồn: "LLMFactory wiring real runtime"; ADR-017 §5 "runtime dựng client qua factory (F-060), không đọc env trực tiếp"]
- F-060-AC-3 (Must): Given khong co provider hoac khong co binding, when boot, then `create_app` van tra app, khong raise, va `LLMFactory.runtime_for("analyzer")` raise `ModelNotConfigured` co `role="analyzer"` va message hanh dong duoc (nêu viec can lam: them provider / bind role). [nguồn: "/healthz degraded when unconfigured"]
- F-060-AC-4 (Must): Given service chua cau hinh, when `GET /healthz`, then HTTP 200, `status="degraded"`, `models.status="unconfigured"`, `models.missing_roles` liet ke du 5 role, `models.message` khong rong; khi du cau hinh thi `models.status="ready"` va `status="ok"`. [nguồn: "/healthz degraded when unconfigured"; seed "thiếu cấu hình → `/healthz` degraded + thông điệp hành động được"]
- F-060-AC-5 (Must): Given mot ref khong resolve duoc (keyring/env khong co key), when factory resolve, then loi `ModelNotConfigured` neu ten provider + ten ref scheme, khong neu key name va khong neu gia tri; log capture sau 3 lan loi co 0 finding cua leak-scan. [nguồn: "/healthz degraded when unconfigured"; ADR-006]
- F-060-AC-6 (Must): Given factory da dung client cho mot role, when doi `models.bindings` qua `PUT`, then lan `runtime_for` ke tiep dung binding moi ma khong can restart tien trinh (khong cache binding vinh vien; cache chi song trong mot lan resolve). [nguồn: "LLMFactory wiring real runtime"; §F `settings.changed`]

## In Scope

- `LLMFactory` (module `app/models/` hoặc `app/llm/factory.py`): resolve provider + binding + secret ref → client; lỗi typed `ModelNotConfigured`.
- Wiring trong `create_app`/runtime boot: đăng ký key M-016 (`models.providers`, `models.bindings`) vào registry, gắn factory vào `app.state`; thay `ScriptedLLM` ở đường boot thật (`app/main.py:55`).
- Mở rộng `/healthz` additive: block `models` + `status` degraded/ok; giữ HTTP 200.

## Out of Scope

- CRUD provider (F-057), secret/test (F-058), bind role (F-059) — feature này chỉ đọc.
- Streaming, retry mạng ngoài fallback của F-059, multi-provider routing theo request, cost accounting (M-017).
- Sửa UI; `apps/desktop-ui` chỉ tiêu thụ `/healthz`/`settings.changed` sẵn có.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| LLMFactory (in-process) | read | đọc settings + resolve secret, không ghi |
| `create_app` / runtime boot | write (wiring) | gắn factory; không ghi settings |
| operator | read | `/healthz` cho biết role nào thiếu, không lộ secret |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| ResolvedModelConfig | role, provider_id, base_url, model, timeout, max_tokens, fallback | sinh tại thời điểm resolve; `api_key` chỉ trong bộ nhớ, không log |
| HealthModelsStatus | status (`ready`/`unconfigured`/`degraded`), configured_roles, missing_roles, message | additive trong `/healthz`; HTTP 200 |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F060-1 | Runtime chỉ dựng client qua factory; không đọc `os.environ` cho `base_url`/`model` | wiring | ADR-017 §5 |
| BR-F060-2 | Thieu cau hinh khong chan boot: service len, `/healthz` degraded + message | boot/healthz | seed §D F-060 |
| BR-F060-3 | Secret chỉ resolve in-process qua `resolve_secret`; message/log nêu ref scheme + provider, khong nêu key/value | resolve | ADR-006 |
| BR-F060-4 | Khong them ten WS event moi: provider/binding la settings key nen `settings.changed` du (giu `WS_EVENT_NAMES` 8 ten) | contract | §F; `app/api/events.py` |

## Testing Strategy

- File mới: `services/agent-orchestrator/tests/test/test_llm_factory.py`; mo rong `services/agent-orchestrator/tests/test/test_api_health.py` (hoac file healthz hien co) cho block `models`.
- Bắt buộc: factory trả `OpenAICompatibleClient` đúng base_url/model/timeout; env rỗng vẫn resolve từ settings; thiếu cấu hình → boot OK + `/healthz` degraded + 5 missing roles; ref lỗi → message không lộ key; đổi binding → client mới; leak-scan log.
- Cổng (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_llm_factory.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`.
