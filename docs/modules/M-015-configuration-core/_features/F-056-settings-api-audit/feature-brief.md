---
id: F-056
name: Settings API, Audit & Refresh
slug: settings-api-audit
module-id: M-015
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:30Z
last-updated: 2026-12-10T07:14:40Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/api/settings_router.py
  - services/agent-orchestrator/app/settings/store.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/api/events.py
  - services/agent-orchestrator/tests/test/test_settings_api.py
---
# Feature: Settings API, Audit & Refresh

## Description

F-056 là bề mặt HTTP của store cấu hình, cộng hai bảo đảm đi kèm: **không ghi mù** và **không rò secret**. Bảy route (`GET /settings/schema`, `GET /settings`, `GET /settings/explain/{key}`, `PUT /settings/{key}`, `DELETE /settings/{key}`, `POST /settings/validate`, `GET /settings/audit`) chạy trên `services/agent-orchestrator/app/api/server.py`, nơi hiện chỉ có `/healthz` và `/ws`; mọi response mang `ETag` và mọi lệnh ghi phải trình `If-Match`/`if_revision`, nên hai cửa sổ UI không thể ghi đè nhau trong im lặng. Mỗi thay đổi thành công ghi đúng một row vào `app_settings_audit`, bảng được hai trigger `BEFORE UPDATE`/`BEFORE DELETE` chặn cứng nên audit là append-only kể cả với SQL tay. Secret chỉ là **tham chiếu** `{"$secret": "keyring://…" | "env://…"}`: giá trị thô không vào DB, audit, log hay response, và việc resolve giá trị thô thuộc M-016 nên M-015 không bao giờ mở keyring. Sau khi commit, một event `settings.changed` được phát để mọi cửa sổ cập nhật mà không phải reload.

## Business Intent

Cấu hình sai hoặc bị ghi đè âm thầm là loại lỗi tốn thời gian nhất để truy: người dùng thấy hành vi lạ, không ai biết ai đã đổi cái gì. ETag + revision biến mọi lần ghi thành một giao dịch lạc quan có thể từ chối; audit append-only biến câu hỏi "ai đổi, khi nào, từ giá trị nào" thành một truy vấn; còn ràng buộc secret-chỉ-là-tham-chiếu là điều kiện để zero-leak của ADR-006 đứng vững — nếu API cho phép dán khoá thô vào ô cấu hình thì mọi nỗ lực che dấu ở biên LLM đều vô nghĩa. F-056 vì thế là hợp đồng tin cậy mà M-016..M-020 dựa vào, không chỉ là bộ endpoint tiện dụng.

## Flow Summary

Request → cổng token của app (`app.state.auth_required`, `server.py:212`) → parse `scope`/`scope_id` (F-055 invariant) → tra registry (F-054) → validate kiểu/enum và secret-ref (`parse_secret_ref`, `app/security/secrets.py:73`) → so `If-Match`/`if_revision` với `revision` hiện tại → một transaction qua `Repository` + `SingleWriterQueue` (M-009): ghi row (revision + 1) **và** một audit row → commit → `EventBus.publish("settings.changed", {key, scope, scope_id, revision})` (thread-safe, `app/api/events.py`) → response 200 kèm `ETag`. Nhánh lỗi: revision cũ ⇒ 409 kèm `current_revision`/ETag và không ghi gì; giá trị sai ⇒ 422; key ngoài registry ⇒ 422 `unknown_key`; `scope_id` không tồn tại ⇒ 422; thiếu precondition ⇒ từ chối trước khi mở transaction; `POST /settings/validate` chạy đúng chuỗi validate nhưng không tới bước ghi.

## Acceptance Criteria

- **F-056-AC-1** (Must): Given row hiện tại `revision=3`, when `GET` trả `ETag: "3"` rồi `PUT /settings/{key}` với `if_revision=3`, then 200 `{revision: 4}` + `ETag: "4"` và row đổi giá trị; `PUT` với `if_revision=2` ⇒ 409 kèm `current_revision=3` và ETag hiện tại, 0 thay đổi row/audit; `PUT` thiếu `if_revision` hoặc `if_revision` không phải số nguyên ≥ 0 ⇒ 422; `PUT` sai kiểu ⇒ 422; `if_revision=0` trên `(key,scope,scope_id)` chưa có row ⇒ tạo `revision=1`; `if_revision=0` khi row đã có ⇒ 409. (nguồn: "responses carry an ETag and a write must present If-Match/revision"; "→ 200 {revision} | 409 stale | 422 invalid")
- **F-056-AC-2** (Must): Given một row override đang tồn tại, when `DELETE /settings/{key}?scope=&scope_id=` với `If-Match` đúng, then 204, row biến mất và lần `GET` kế tiếp trả giá trị kế thừa; `If-Match` cũ ⇒ 409 và không xoá; thiếu `If-Match` ⇒ 428 `precondition_required` và không xoá; row không tồn tại ⇒ 404. [derived: contract chỉ nêu "DELETE … xoá override" và "a write must present If-Match/revision"; 204/428/404 là mã cho ba trường hợp chưa được viết ra] (nguồn: "DELETE /settings/{key}?scope=&scope_id=       → xoá override (về giá trị kế thừa)")
- **F-056-AC-3** (Must): Given mỗi request thay đổi thành công, when hoàn tất, then `app_settings_audit` tăng đúng 1 row với `key`, `scope`, `scope_id`, `revision`, `old_value_json`, `new_value_json`, `actor`, `at`; create ⇒ `old_value_json IS NULL`, update ⇒ cả hai non-null, delete ⇒ `new_value_json IS NULL`; các request 409/422/404/428 và mọi request đọc/`validate` ⇒ 0 row mới; nếu ghi audit lỗi thì thay đổi bị huỷ cùng transaction (fail closed). [derived: bảng không có cột `action` (phụ lục §E) nên loại thay đổi được mã hoá bằng old/new NULL] (nguồn: "audit row is written per change")
- **F-056-AC-4** (Must): Given `app_settings_audit` có N row, when `UPDATE` hoặc `DELETE` bảng đó — qua kết nối của app lẫn một `sqlite3` connection trực tiếp — then trigger `BEFORE UPDATE`/`BEFORE DELETE` chặn bằng `RAISE(ABORT,'app_settings_audit is append-only')` (`sqlite3.IntegrityError`), N row giữ nguyên từng byte, `INSERT` mới vẫn thành công, và index `app_settings_audit_key_at` tồn tại. (nguồn: "BEFORE UPDATE and BEFORE DELETE triggers that RAISE(ABORT) so audit is append-only")
- **F-056-AC-5** (Must): Given key khai `secret=True`, when `PUT` một literal thô (vd `sk-live-…`) ⇒ 422 và không ghi; `PUT` `{"$secret":"keyring://qa-studio/openai/api_key"}` hoặc `{"$secret":"env://QA_STUDIO_MODEL_KEY"}` ⇒ 200 với `value_json` trong DB đúng bằng chuỗi ref; `PUT` `{"$secret":"env://OPENAI_API_KEY"}` ⇒ 422 `invalid_secret_ref` và không ghi, vì `ENV_KEY_DENY` (`app/security/secrets.py:27`) chặn namespace `OPENAI` và lỗi này không được "sửa" bằng cách nới deny-list; when quét sau 20 lần ghi, then literal thô xuất hiện 0 lần trong DB (`scan_db`, `app/security/secrets.py`), trong audit, trong log (`caplog`) và trong mọi response; `GET`/`explain`/`audit` chỉ trả ref đã che locator; `resolve()` trên key secret không mở keyring (0 lời gọi). (nguồn: "Secrets are references only: the stored value is $secret with keyring:// or env:// scheme; the raw secret never enters DB, audit, log or response"); namespace env: `app/security/secrets.py:26-27,94-98`; xem ADR-006
- **F-056-AC-6** (Must): Given một subscriber WS và một thay đổi thành công, when transaction commit, then subscriber nhận đúng một `settings.changed {key, scope, scope_id, revision}` và tại thời điểm nhận, `GET` đã thấy `revision` mới (không có event "trước commit"), trong ≤ 1 s; transaction rollback ⇒ 0 event; 0 subscriber không làm request thất bại; `/healthz` trả `event_names` gồm `settings.changed` (8 tên) và `publish` tên lạ vẫn bị từ chối. (nguồn: "WS event settings.changed after commit"; phụ lục §F "WS: `settings.changed {key, revision}` phát sau commit"; §D "WS phát sau commit ≤ 1 s")
- **F-056-AC-7** (Must): Given body `{key, scope, scope_id, value}`, when `POST /settings/validate`, then giá trị hợp lệ ⇒ 200 `{valid: true, normalized_value}`; giá trị sai kiểu/ngoài enum/secret-ref sai ⇒ 200 `{valid: false, errors[]}`; body thiếu `key` hoặc `value` ⇒ 422; trong mọi trường hợp `revision`, số row `app_settings` và `app_settings_audit` không đổi và keyring không bị mở. [derived: contract chỉ nói "dry-run, không ghi"; chọn 200 + `valid:false` để form của M-020 hiển thị lỗi inline thay vì ném HTTP error] (nguồn: "POST   /settings/validate                     → dry-run, không ghi")

## In Scope

- Bảy route trong phụ lục §F: `/settings/schema`, `/settings`, `/settings/explain/{key}`, `PUT /settings/{key}`, `DELETE /settings/{key}`, `/settings/validate`, `/settings/audit`.
- ETag + `If-Match`/`if_revision`: bảng mã 200/204/404/409/422/428 và bất biến "không ghi khi precondition sai".
- Audit: một row mỗi thay đổi, đọc audit đã che secret, trigger append-only, index `(key, at)`.
- Secret-ref: chỉ nhận `{"$secret": "<scheme>://<key>"}` với scheme `env`/`keyring`, dùng lại `app/security/secrets.py`; zero-leak ở DB/audit/log/response.
- Event `settings.changed` sau commit (một tên mới trong `WS_EVENT_NAMES`).
- `POST /settings/validate` là dry-run dùng chung chuỗi validate với `PUT`.

## Out of Scope

- Chọn cơ chế/header xác thực cho các route `/settings*` — security design pass quyết (OD-2); F-056 chỉ yêu cầu chịu cùng cổng token với `app.state.auth_required`.
- Resolve giá trị thô từ keyring/env và test kết nối provider (`app/data/secrets.py`, F-058/M-016).
- UI Configuration Center 5 mục và hành vi form (M-020/F-072); mirror `settings.changed` trong `apps/desktop-ui/src/types/sop.ts` do M-007 sửa.
- Ghi nhiều key trong một transaction, rollback theo lô, import cấu hình từ file.
- Đồng bộ cấu hình giữa nhiều máy; phân quyền nhiều người dùng (Q-04: một người dùng cục bộ, không RBAC).
- Xoá lịch sử audit, nén/rotate audit, cờ "admin" để bỏ qua trigger.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator/QA | writer (HTTP) | Ghi/xoá qua `/settings` khi có quyền trên scope tương ứng; gửi `If-Match`/`if_revision` bắt buộc. |
| Auditor / người vận hành | reader | Đọc `GET /settings/audit` (đã che secret), không có đường sửa/xoá audit. |
| M-020 (Configuration Center) | reader | Đọc `/settings`, `/settings/schema`, `/settings/explain`; nghe `settings.changed` để refresh. |
| Settings store (in-process) | writer | Ghi row + audit trong một transaction qua `Repository`/`SingleWriterQueue`. |
| EventBus (M-009) | dependency | `publish` thread-safe, từ chối tên ngoài `WS_EVENT_NAMES`; chỉ phát sau commit. |
| `SecretMasker` / `secrets` (M-012, F-044) | dependency | `parse_secret_ref`, `assert_clean_text`, `scan_db`; M-015 không tự viết lại logic che. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `AuditRow` | `id` (AUTOINCREMENT), `key`, `scope`, `scope_id`, `revision`, `old_value_json`, `new_value_json`, `actor`, `at`; chỉ ghi thêm. |
| `ChangeRequest` | `key`, `scope`, `scope_id`, `value`, `if_revision`; mang precondition của lần ghi. |
| `ETag` | Chuỗi `"<revision>"` của row; đến từ `GET` và trả lại ở `PUT` 200. |
| `ValidateResult` | `valid: bool`, `errors[]`, `normalized_value`; không có tác dụng phụ. |
| `SettingsChangedEvent` | `{key, scope, scope_id, revision}` phát sau commit trên `WS_EVENT_NAMES`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F056-1 | Mọi lệnh ghi phải trình precondition: `if_revision` (body `PUT`) hoặc `If-Match` (header); thiếu ⇒ từ chối, không mở transaction. | write path | "a write must present If-Match/revision" |
| BR-F056-2 | Một thay đổi = một transaction gồm row + audit row (qua writer của M-009); audit lỗi ⇒ rollback cả hai. | write path | "audit row is written per change" |
| BR-F056-3 | `app_settings_audit` append-only ở tầng DB, không có cờ bỏ qua; sửa/xoá chỉ có thể bằng cách phá trigger (bị test chặn). | audit | AC-F056-4 |
| BR-F056-4 | Secret chỉ là ref `{"$secret": "<scheme>://<key>"}`, scheme ∈ `{env, keyring}`; validate dùng `parse_secret_ref` và **không** mở store (dry-run không đụng keyring). | secrets | `app/security/secrets.py:3,73`; ADR-006 |
| BR-F056-5 | Mọi payload ghi đi qua `assert_clean_text` (pre-write gate) và `scan_db` được dùng làm chứng cứ sau ghi; literal khoá thô bị từ chối kể cả ở key không khai `secret`. | secrets | `app/security/secrets.py:253`; ADR-006 |
| BR-F056-6 | Event chỉ phát sau commit, đúng một lần cho mỗi thay đổi; lỗi phát event không làm request đã commit trả lỗi (được log, không rollback). | refresh | AC-F056-6 [derived] |
| BR-F056-7 | Mọi route `/settings*` chịu cùng cổng token của app (`app.state.auth_required`, `server.py:212`); khi bật auth, thiếu token ⇒ 401 trước khi đọc DB. | security | Q-04; `server.py:210-215` |
| BR-F056-8 | Response không bao giờ chứa giá trị đã lưu của key `secret`: chỉ ref đã che locator (`{"$secret": "keyring://***"}`) hoặc `is_set: true`. | secrets | AC-F056-5; M-020/F-072 "field secret không hiện giá trị đã lưu" [derived] |

## Testing Strategy

(populated by qa stage)
