---
id: F-058
name: Secrets & Connection Test
slug: secrets-connection-test
module-id: M-016
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:46Z
last-updated: 2026-12-10T10:16:46Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/models/provider_probe.py
  - services/agent-orchestrator/app/api/model_test_router.py
  - services/agent-orchestrator/app/llm/adapter.py
  - services/agent-orchestrator/tests/test/test_model_connection_test.py
---
# Feature: Secrets &amp; Connection Test

## Description

F-058 giữ credential của provider dưới dạng **tham chiếu** (`keyring://service/key` hoặc `env://NAME`) và cung cấp một **connection test một lần, có trần 5 giây**: `POST /models/providers/{id}/test` gọi `{base_url}/chat/completions` bằng client OpenAI-compatible hiện có (`app/llm/adapter.py:66-140`) rồi trả `{ok, latency_ms, code}` với `code` thuộc taxonomy `AUTH | HTTP_4xx | TIMEOUT | TLS | DNS`. Không đường nào — request, response, log, row hay audit — được chứa key thô: ref được resolve trong tiến trình qua `resolve_secret` (`app/security/secrets.py:111`) và write đi qua cổng validate của M-015, nơi literal bị từ chối trước khi chạm DB.

## Business Intent

Người dùng cần biết "kết nối này có chạy được không" trước khi bind role, và cần được tin rằng key chỉ nằm trong keyring/env chứ không nằm trong file cấu hình, audit hay log. Một test bị chặn ở 5 giây và phân biệt được "sai khoá" với "mạng chậm" biến lỗi cấu hình thành thông điệp sửa được thay vì một request treo.

## Flow Summary

Main: người dùng lưu provider với `secret_ref` (`keyring://...` hoặc `env://...`) → `validate` của key-level kiểm literal + `parse_secret_ref` kiểm scheme/key → 200, response chỉ trả `{"$secret": "<scheme>://***"}`. Alternate: bấm "Kiểm tra kết nối" → resolve ref in-process → POST một completion tối thiểu với timeout ≤ 5 s → map kết quả sang taxonomy → cache kết quả 60 s theo (provider id, base_url, model, ref). Error: ref sai scheme/namespace → 422 `invalid_secret_ref`; keyring/env không có key → `UnresolvableSecretRefError` thành `code=AUTH` kèm thông điệp nêu ref (không nêu giá trị); endpoint treo → `TIMEOUT` ≤ 5 s, không 500.

## Acceptance Criteria

- F-058-AC-1 (Must): Given request luu provider co `api_key`/`secret` la chuoi literal (vd. `sk-...`), when write, then 422 `secret_literal` truoc khi ghi, 0 row, 0 audit row, va khong co lenh goi keyring/env nao. [nguồn: "literal refused before write — BR-F056-1"; `app/settings/registry.py:225-245`]
- F-058-AC-2 (Must): Given `secret_ref`, when write, then chi `keyring://<service>/<key>` hoac `env://<NAME>` duoc nhan; scheme khac, key rong, key chua `..` va `env://` ngoai namespace cho phep (`QA_`, `TEST_`, `E2E_`) bi tu choi 422 `invalid_secret_ref`. [nguồn: "secrets stored as refs only"; `app/security/secrets.py:22-27,73-99`]
- F-058-AC-3 (Must): Given mot provider da luu, when doc `GET /models/providers`, `GET /settings`, audit row va response cua test, then 0 lan xuat hien gia tri key tho; `assert_clean_text`/`scan_db` tren DB sau 20 lan luu tra `clean=true`. [nguồn: "test không trả/echo key"; ADR-006]
- F-058-AC-4 (Must): Given endpoint tra 401 (hoac 403), when test, then `code=AUTH`; endpoint tra 404/429/500 tra `HTTP_4xx`; host khong ton tai tra `DNS`; cert sai tra `TLS`; endpoint treo tra `TIMEOUT` — nam ma khac nhau, va response khong chua `Authorization`/key. [nguồn: "phân biệt 401 với timeout"; ADR-017 §4]
- F-058-AC-5 (Must): Given mot server gia lap ngu 30 s, when `POST /models/providers/{id}/test`, then request ket thuc trong ≤ 5.0 s (do `time_limit_seconds` cua test) voi `ok=false, code=TIMEOUT`, khong raise ra ngoai thanh 500. [nguồn: "bounded 5 s connection test"; ASR seed §D]
- F-058-AC-6 (Must): Given hai lan test cung provider trong 60 s, when goi lan hai, then chi mot request ra ngoai (dem qua stub transport), ket qua lan hai tu cache va co `cached=true`; qua 60 s hoac `?refresh=true` thi goi lai that. [nguồn: "test timeout ≤ 5 s và có cache 60 s"]

## In Scope

- Chuẩn hoá + validate `secret_ref` lồng trong bản ghi provider (dùng lại `parse_secret_ref`), resolve in-process qua `resolve_secret` + `KeyringSecretStore`/`EnvSecretStore` (`app/data/secrets.py`).
- Route `POST /models/providers/{id}/test` với taxonomy `AUTH|HTTP_4xx|TIMEOUT|TLS|DNS`, trần 5 s, cache 60 s.
- Bảo đảm zero-leak ở row/audit/response/log cho mọi nhánh của test.

## Out of Scope

- CRUD provider (F-057), bind role (F-059), factory/healthz (F-060).
- Ghi key vào keyring từ UI, rotation, OAuth device flow, proxy doanh nghiệp.
- Mở rộng allowlist `ENV_KEY_PREFIXES` của M-012/F-044 (xem Open Decision trong lean spec).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator (người dùng cục bộ, Q-04) | write | gửi `secret_ref`, không bao giờ gửi key thô |
| keyring / OS env | read (in-process) | nguồn giá trị duy nhất; không rời tiến trình |
| M-016/F-060 (factory) | read ref | resolve cùng seam, không đọc env trực tiếp |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| SecretRef | scheme (`keyring`/`env`), key | chỉ hai scheme; `env` trong namespace `QA_`/`TEST_`/`E2E_`; không `..` |
| ConnectionTestResult | ok, latency_ms, code, cached, checked_at | `code` ∈ taxonomy 5 giá trị; `latency_ms` ≤ 5000 |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F058-1 | Literal credential bị từ chối trước write; chỉ ref được lưu (BR-F056-1 kế thừa) | write provider | brief scope; `registry.py:225-245` |
| BR-F058-2 | Test là one-shot bounded 5 s, không retry, không stream | test route | ADR-017 §4 |
| BR-F058-3 | Taxonomy cố định `AUTH/HTTP_4xx/TIMEOUT/TLS/DNS`; không trả body hay header tho ra response | test route | ADR-017 §4; ADR-006 |
| BR-F058-4 | Kết quả test cache 60 s theo (id, base_url, model, ref); đổi mot truong nao thi cache vo hieu | test route | seed §D F-058 |

## Testing Strategy

- File mới: `services/agent-orchestrator/tests/test/test_model_connection_test.py` (transport được stub, không mạng thật).
- Bắt buộc: literal bị từ chối + 0 audit; scheme/namespace sai; 401 vs timeout; 5 taxonomy; server ngủ 30 s → ≤ 5.0 s; cache 60 s đếm request; leak-scan row/audit/response/log.
- Cổng (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_model_connection_test.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`. Leak-scan dùng lại `app/security/secrets.py:scan_db`/`scan_paths`.
