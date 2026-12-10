---
id: F-057
name: Provider Records
slug: provider-records
module-id: M-016
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:44Z
last-updated: 2026-12-10T10:16:41Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/models/providers.py
  - services/agent-orchestrator/app/models/model_keys.py
  - services/agent-orchestrator/app/api/model_providers_router.py
  - services/agent-orchestrator/tests/test/test_model_providers.py
---

# Feature: Provider Records

## Description

F-057 là lớp đọc/ghi **bản ghi provider** của M-016: mỗi bản ghi gồm `id`, `kind`, `name`, `base_url`, `model`, `secret_ref`, `timeout`, `retry`, `headers` (allowlist) và `enabled`. Không có bảng DB riêng: cả danh sách là giá trị của key `models.providers` trong registry M-015 (`app/settings/registry.py:340` hiện ship registry rỗng), nên mọi write đi qua `SettingsStore` (validate → row + audit một transaction → commit) và không cần migration mới. Ba route `/models/providers[/{id}]` là adapter mỏng trên key đó, mount sau cùng cổng token TM-1 như `/settings*` (`app/api/server.py:253`).

## Business Intent

Người dùng phải thêm được một nhà cung cấp model — hosted hoặc gateway nội bộ — mà không phải nhớ base URL/đường dẫn API, và không bao giờ dán API key thô vào cấu hình. Một bản ghi provider hợp lệ và đang bật là điều kiện đầu vào cho F-059 (bind role) và F-060 (dựng client thật), nên lỗi ở đây chặn toàn bộ chuỗi "cấu hình → chạy thật".

## Flow Summary

Main: `GET /models/providers` đọc key `models.providers` ở scope hiệu lực → `PUT /models/providers/{id}` với `{..., if_revision}` → validate (URL https trừ máy cục bộ, không userinfo/query/fragment, phải có path API; `kind` thuộc enum 7 giá trị; `timeout`/`retry` trong biên; header thuộc allowlist) → `SettingsStore.write` → 200 kèm `revision`/`ETag`. Alternate: preset chỉ điền trước form ở UI (`apps/desktop-ui/src/components/settings/providers.ts:29-79`); một bản ghi `enabled=false` vẫn lưu được nhưng không bind được. Error: 422 `invalid_base_url`/`unknown_field`/`header_not_allowed`/`secret_literal`, 409 revision cũ, 404 id lạ — mọi nhánh từ chối ghi 0 row, 0 audit.

## Acceptance Criteria

- F-057-AC-1 (Must): Given registry cua M-016 khai key `models.providers` (type `list`, `secret=false`, scopes `global/workspace/project`), when service boot voi `settings_keys` gom key nay, then `GET /settings/schema` tra ve dung mot entry `models.providers` voi type/allowed_scopes do va boot khong loi. [nguồn: "provider records (kind/base_url/timeout/headers allowlist/enabled)"; `app/settings/registry.py:340,314-330`]
- F-057-AC-2 (Must): Given mot `base_url`, when luu provider, then `https` bat buoc tru host `localhost`/`127.0.0.1`/`::1`/`*.local`, URL co userinfo hoac query hoac fragment bi tu choi, va URL khong co path API bi tu choi — ca ba truong hop loi la 422 `invalid_base_url`, 0 row. [nguồn: "URL sai bị từ chối"; ADR-017 §3; `apps/desktop-ui/src/components/settings/providers.ts:152-175`]
- F-057-AC-3 (Must): Given `base_url` chua `user:password@`, when luu, then 422 `invalid_base_url` va thong diep khong lap lai chuoi credential. [nguồn: "credential trong URL bị từ chối"]
- F-057-AC-4 (Must): Given `headers` cua provider, when luu, then chi key trong allowlist duoc nhan (`x-*` da khai), key ngoai allowlist hoac `authorization`/`host`/`content-length` bi tu choi 422 `header_not_allowed`, va gia tri header di qua `parse_secret_ref`-style masking truoc khi vao row. [nguồn: "headers allowlist"; ADR-006]
- F-057-AC-5 (Must): Given mot provider payload, when luu, then `kind` thuoc {openai, anthropic, google, azure, openrouter, ollama, custom}, `timeout` trong 1..120 (mac dinh 60), `retry` trong 0..3, `enabled` la bool, `id` la slug duy nhat; field la bi tu choi 422 `unknown_field`. [nguồn: "kind/base_url/timeout/headers allowlist/enabled"; ADR-017 §1]
- F-057-AC-6 (Must): Given provider `enabled=false`, when F-059 bind role tro toi no hoac factory resolve no, then tu choi 422 `provider_disabled` va khong tao client. [nguồn: "provider `enabled=false` không chọn được ở binding"]
- F-057-AC-7 (Must): Given ban ghi da co `revision` n, when `PUT`/`DELETE` voi `if_revision` cu, then 409 kem `current_revision`, 0 row moi, 0 audit; write thanh cong phat `settings.changed` sau commit. [nguồn: "provider records"; M-015/F-056 BR-6]

## In Scope

- Bản ghi provider dạng JSON có schema trong key `models.providers` ở ba scope, CRUD qua `SettingsStore`.
- Validate `base_url` (mirror `validateProvider`), `kind` enum 7 giá trị, `timeout`, `retry`, `headers` allowlist, `enabled`, `id` slug duy nhất.
- Route `GET/PUT/DELETE /models/providers[/{id}]` mount sau cùng dependency token TM-1.

## Out of Scope

- Lưu/kiểm tra secret (F-058), bind role (F-059), factory/healthz (F-060).
- Xây UI provider: `apps/desktop-ui/src/components/settings/providers.ts` đã có; M-020/F-072 mới sửa UI.
- Bảng DB riêng cho provider (ADR-015/§E: một migration v6 duy nhất), danh sách model như nguồn chân lý, OAuth/streaming.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator (người dùng cục bộ, Q-04) | write | qua HTTP, Bearer token TM-1 như `/settings*` |
| F-059 / F-060 (reader) | read | chỉ đọc bản ghi `enabled=true` để bind và dựng client |
| M-020/F-072 (UI) | read/write | gọi cùng ba route, không có đường ghi riêng |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| ModelProviderRecord | id, kind, name, base_url, model, secret_ref, timeout, retry, headers, enabled | `id` slug duy nhất trong danh sách; `kind` ∈ 7 giá trị; `timeout` 1–120; `retry` 0–3 |
| HeaderAllowlist | tên header `x-*` | từ chối `authorization`/`host`/`content-length` và mọi key ngoài allowlist |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F057-1 | `base_url` phải `https` trừ localhost/127.0.0.1/::1/`*.local`; không userinfo/query/fragment; phải có path API | write + connection test | ADR-017 §3; `providers.ts:152-175` |
| BR-F057-2 | Bản ghi nằm trong key `models.providers`, không bảng mới, không `migrations.py` | storage | ADR-015; §E |
| BR-F057-3 | `enabled=false` chặn bind và chặn dựng client | F-057/F-059/F-060 | seed §D F-057 |
| BR-F057-4 | Header chỉ nhận từ allowlist; giá trị header không bao giờ chứa credential thô | write | ADR-006 |

## Testing Strategy

- File mới: `services/agent-orchestrator/tests/test/test_model_providers.py`.
- Bắt buộc: bảng URL (https/http local/http off-box/userinfo/query/fragment/empty path), field lạ, `timeout` biên 0/1/120/121, `retry` 4, header ngoài allowlist, `enabled=false` + bind, 409 stale.
- Cổng (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_model_providers.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`. Dùng lại `tests/test/test_settings_api.py` cho ETag/audit.
