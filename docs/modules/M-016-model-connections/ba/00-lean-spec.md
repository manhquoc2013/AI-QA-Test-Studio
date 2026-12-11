---
module: M-016
stage: engineering-business-analyst
verdict: Pass
source: docs/MODULE_PLAN.md §1.2 (M-016/P6.2/F-057..F-060); reports/s-8fe2ad1ed3fc-272443114a54/phu-luc-p6-dang-ky-module-feature.md §C/§D/§E/§F/§G; ADR-015/ADR-017 (Accepted); docs/intel/_intake/TRI-1796895711307-6617.json; module-brief.md (read-only)
features: F-057, F-058, F-059, F-060
depends-on: M-015 (settings store + registry, đã land), M-004 (evidence/masking), M-012/F-044 (secret ref + leak scan)
---
# Lean Spec — M-016 Model Connections
Mục tiêu (module-brief, nguyên văn): "Cấu hình kết nối mô hình sử dụng" — backend của bốn feature: bản ghi provider (kind/base_url/timeout/headers allowlist/enabled), secret chỉ là ref + connection test bounded 5 s không echo key, 5 role → model binding có fallback ≤ 1, và `LLMFactory` nối runtime thật với `/healthz` degraded khi thiếu cấu hình.
## Phạm vi & Non-goals
- **Trong phạm vi:** hai key có schema `models.providers`/`models.bindings` trên store M-015 (`app_settings`, không bảng mới); route `GET/PUT/DELETE /models/providers[/{id}]`, `POST /models/providers/{id}/test`, `GET/PUT /models/bindings` sau cổng token TM-1; validate URL/kind/header allowlist; secret ref `keyring://`|`env://` + từ chối literal trước write (BR-F056-1); taxonomy test `AUTH/HTTP_4xx/TIMEOUT/TLS/DNS`, trần 5 s, cache 60 s; `LLMFactory` → `OpenAICompatibleClient`; `/healthz` degraded khi chưa cấu hình.
- **Non-goals:** UI (đã có `apps/desktop-ui/src/components/settings/providers.ts`, M-020/F-072 mới sửa); bảng DB riêng cho provider/binding, migration mới (§E: một bước v6 duy nhất, M-015 sở hữu); danh sách model là nguồn chân lý; OAuth/streaming/proxy; multi-provider routing theo request; RBAC (Q-04); mở rộng role ngoài 5 role hiện có.
## Actors & Flows
- **Actors:** operator cục bộ (HTTP + Bearer TM-1); `SettingsStore`/`RegistryCatalog` M-015 (đường ghi duy nhất, revision/ETag/audit); `resolve_secret` + `KeyringSecretStore`/`EnvSecretStore` (M-012/F-044); `OpenAICompatibleClient` (`app/llm/adapter.py:66`); `AgentRuntime` + 5 role `test_architect/analyzer/optimizer/runner_healer/orchestrator`; `LLMFactory` (F-060); `/healthz` (`app/api/server.py`, dòng 255); M-017/F-062 (đọc `max_tokens` hiệu lực).
- **Main:** `PUT /models/providers/{id}` → validate (https trừ localhost/`*.local`, không userinfo/query/fragment, có path; kind∈7; timeout 1–120; retry 0–3; header∈allowlist) → `SettingsStore.write` → 200 revision → `settings.changed` sau commit; `PUT /models/bindings` (5 role, provider tồn tại + `enabled=true`, fallback ≤ 1) → cùng đường ghi; boot: factory đọc binding → provider → `resolve_secret` → client; `POST /models/providers/{id}/test` → một completion bounded, trả `{ok, latency_ms, code, cached}`.
- **Alternate:** chưa cấu hình → service vẫn boot, `/healthz` 200 + `status="degraded"`, `models.missing_roles` đủ 5 role; test trùng trong 60 s → cache (`cached=true`); xoá binding → role về unbound, resolve báo lỗi nêu tên role.
- **Error:** 422 `invalid_base_url`/`unknown_field`/`header_not_allowed`/`secret_literal`/`invalid_secret_ref`/`unknown_role`/`provider_unknown`/`provider_disabled`/`invalid_fallback` (0 row, 0 audit) · 409 revision cũ kèm `current_revision` · 404 id lạ · `ModelNotConfigured(role)` ở resolve · 401/403/404/429 **không** fallback · ref không resolve được → message nêu provider + scheme, không nêu key.
## Acceptance Index

| Feature | AC (ưu tiên) — taxonomy edge của nhánh lỗi | Đích kiểm | Đối chứng âm |
|---|---|---|---|
| F-057 Provider Records | F-057-AC-1..AC-7 (Must) — key-schema, URL-boundary, credential-in-URL, allowlist, type-boundary, disabled-provider, stale-write | `tests/test/test_model_providers.py` | http off-box lọt; header lạ lọt; 409 vẫn ghi |
| F-058 Secrets & Connection Test | F-058-AC-1..AC-6 (Must) — literal-refused, ref-scheme, leak-scan, error-taxonomy, timeout-bound, cache-window | `tests/test/test_model_connection_test.py` | literal vào row; key trong response/log; test treo > 5 s |
| F-059 Role → Model Bindings | F-059-AC-1..AC-6 (Must) — closed-roles, unbound-role, resolve-correctness, fallback-policy, fallback-target, stale-write | `tests/test/test_model_bindings.py` | fallback khi 401; fallback chain; role lạ được lưu |
| F-060 Runtime Wiring & Degrade | F-060-AC-1..AC-6 (Must) — real-client, no-env-read, boot-without-config, healthz-degraded, secret-in-error, binding-refresh | `tests/test/test_llm_factory.py` (+ healthz test hiện có) | `ScriptedLLM` ở đường boot; boot crash; key trong log |

Toàn văn tiêu chí nằm trong `_features/*/feature-brief.md` (nguồn duy nhất); bảng trên chỉ giữ id. **Cổng kiểm** (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_model_providers.py tests/test/test_model_connection_test.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`.
## Cross-feature Business Rules

| ID | Rule (áp cho cả 4 feature) | Nguồn |
|---|---|---|
| BR-1 | Provider và binding là **giá trị** của key `models.providers`/`models.bindings`; không bảng mới, không `migrations.py`, không handler ghi ngoài `SettingsStore` (BR-2/BR-6 của M-015). | ADR-015; §E; `app/settings/registry.py` dòng 340 |
| BR-2 | Secret chỉ là ref `keyring://service/key` hoặc `env://NAME` (namespace `QA_`/`TEST_`/`E2E_`); literal bị từ chối trước write và không xuất hiện ở row/audit/log/response. | BR-F056-1; ADR-006; `app/security/secrets.py:22-27,73-99` |
| BR-3 | Runtime chỉ dựng client qua `LLMFactory`; không đọc `os.environ` cho `base_url`/`model`; secret resolve in-process. | ADR-017 §5 |
| BR-4 | Fallback tối đa một, chỉ khi 5xx/timeout, không chain; provider `enabled=false` không bind được. | §D F-057/F-059 |
| BR-5 | Thiếu cấu hình không chặn boot: `/healthz` 200 + `degraded` + `missing_roles`; không thêm WS event mới (dùng `settings.changed`, giữ `WS_EVENT_NAMES` 8 tên). | §D F-060; §F |
## Non-Functional Requirements

| ID | Quality characteristic | Target đo được | Nguồn |
|---|---|---|---|
| NFR-1 | Bảo mật zero-leak | 0 finding của `scan_db`/`scan_paths`/log capture sau 20 lần lưu + 5 lần test lỗi | ADR-006 |
| NFR-2 | Độ trễ connection test | wall clock ≤ 5.0 s kể cả endpoint treo 30 s; không phát sinh 500 | ADR-017 §4 |
| NFR-3 | Hiệu quả mạng | hai test trùng trong 60 s ⇒ đúng 1 request ra ngoài | §D F-058 |
| NFR-4 | Freshness cấu hình | đổi binding có hiệu lực ở lần `runtime_for` kế tiếp, không cần restart | §F `settings.changed` |
| NFR-5 | Khả dụng khi thiếu cấu hình | boot thành công trong 100% trường hợp registry rỗng; `/healthz` trả trong ≤ 50 ms | §D F-060 (derived) |
## Constraints & Data/Permission Boundaries
- **Người dùng:** Q-04 một người dùng cục bộ, không RBAC; mọi route `/models*` mount sau cùng `_require_settings_token` (`app/api/server.py:160-180,253`) — 401 trước mọi câu lệnh.
- **Dữ liệu:** không FK/SQL constraint (§E đánh đổi); bù bằng validator + round-trip test; `id` provider là slug duy nhất trong danh sách; `secret_ref` nằm lồng trong object nên F-058 phải tự gọi `parse_secret_ref` (cổng key-level chỉ chặn literal).
- **Hợp đồng chéo:** `GET /settings/schema` (M-015) phải thấy hai key M-016 ⇒ registry của M-016 được truyền vào `create_app(settings_keys=...)` (`app/api/server.py:190-200`); `/healthz` mở rộng additive, HTTP vẫn 200; không đổi `WS_EVENT_NAMES`.
- **Seam tái dùng (không viết lại):** `parse_secret_ref`/`resolve_secret`/`assert_clean_text`/`scan_db` (`app/security/secrets.py`), `KeyringSecretStore`/`EnvSecretStore` (`app/data/secrets.py`), `OpenAICompatibleClient` (`app/llm/adapter.py:66-140`), `SettingsStore.write` + audit, `mask_value` (`app/security/secret_masker.py`). Không copy mã từ `knowledges/` (D-10).
- **Ranh giới ghi của module:** `app/models/**` (mới) + `app/llm/factory.py` + router `/models` trong `app/api/` + wiring trong `app/api/server.py`/`app/main.py`; không sửa `apps/**`, `docs/intel/**`, M-002/M-009/M-012/M-015. `OpenAICompatibleClient` chỉ được **thêm** tham số header tuỳ chọn (additive), không đổi hành vi mặc định.
## Open Decisions

| ID | Quyết định | Đã chọn mặc định (ai có thể lật) |
|---|---|---|
| OD-1 | `env://` chỉ mở namespace `QA_/TEST_/E2E_` nên `env://OPENAI_API_KEY` bị từ chối hôm nay | Người dùng khai `env://QA_MODEL_<PROVIDER>_API_KEY`; không nới allowlist trong M-016 — `utility-security-auditor-design` + owner M-012/F-044 |
| OD-2 | Hình dạng key: một key `models.providers` (list) hay N key theo provider | Một key list (đúng §C/§E); design có thể tách key nhưng phải giữ route/ETag — `engineering-solution-designer` |
| OD-3 | `status` của `/healthz` khi thiếu cấu hình | `"degraded"` + HTTP 200 (liveness chỉ đọc mã HTTP); nếu Tauri shell đọc `status` thì cần mirror — `engineering-solution-designer` |
| OD-4 | Ai giữ `max_tokens` hiệu lực khi M-017 áp effort policy | Binding là nguồn; M-017 chỉ nhân hệ số, không ghi đè binding — `business-analyst` M-017 + product owner |
