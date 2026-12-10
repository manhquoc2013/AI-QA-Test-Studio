---
id: F-054
name: Typed Settings Registry
slug: typed-settings-registry
module-id: M-015
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:24Z
last-updated: 2026-12-10T07:14:39Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_settings_registry.py
---
# Feature: Typed Settings Registry

## Description

F-054 dựng tầng lưu cấu hình **có kiểu** cho toàn bộ P6: một bảng `app_settings` duy nhất ở bậc migration v5→v6 (`services/agent-orchestrator/app/storage/migrations.py:36` đang giữ `SCHEMA_VERSION = 5`, ladder ở `:322-328`) cộng một registry khai báo cho mọi key. Mỗi key phải khai `type`, `default`, `allowed_scopes`, cờ `secret` và cờ `restart`; không tồn tại đường tạo key "untyped". Registry được dựng một lần lúc khởi động: trùng key hoặc thiếu schema thì tiến trình dừng ngay với thông điệp nêu tên key (fail-fast); lúc chạy, mọi lần ghi vào key không đăng ký bị từ chối 422 trước khi mở transaction, và giá trị sai kiểu bị chặn ở cùng cổng validate. Nhờ vậy các module tiêu thụ (M-016..M-019) chỉ việc khai key rồi đọc giá trị đã resolve, không tự mở bảng cấu hình riêng — đúng lý do phụ lục P6 §E chọn một bảng chung thay vì bảng riêng cho provider/binding/policy.

## Business Intent

Nếu mỗi module tự lưu cấu hình theo cách riêng, cùng một khoá sẽ có nhiều định nghĩa, không ai biết giá trị nào là hợp lệ, và mỗi lần đổi schema là một lần phá module khác. Registry có kiểu biến cấu hình thành hợp đồng kiểm chứng được: key lạ bị chặn ngay ở cổng ghi, kiểu sai bị chặn trước DB, `default` là một phần của định nghĩa thay vì một dòng dữ liệu ai cũng có thể sửa. Bậc schema v6 là **cửa một chiều** duy nhất của P6 (mọi module sau dùng chung), nên nó phải đúng ngay lần đầu thay vì vá dần.

## Flow Summary

Khai registry (danh sách `SettingKey`: key, type, default, allowed_scopes, secret, restart) → dựng registry lúc boot: kiểm trùng key, kiểm đủ schema, kiểm `type` thuộc tập đóng; sai ⇒ raise nêu tên key, `create_app` không hoàn tất, `/healthz` không bao giờ phục vụ → `GET /settings/schema` trả metadata cho UI/M-020 và cho QA → đường ghi: tra registry theo key; key lạ ⇒ 422 `unknown_key`, không mở transaction → validate kiểu/enum + chuẩn hoá JSON canonical → ghi `value_json`/`revision`/`updated_by` qua `Repository` + `SingleWriterQueue` (M-009) → đường đọc: key không có row ở lớp nào ⇒ trả `default` của registry với `source: "default"` và 0 row được tạo.

## Acceptance Criteria

- **F-054-AC-1** (Must): Given registry đã dựng với N key, when gọi `GET /settings/schema`, then trả đúng N mục (không trùng, không thiếu), mỗi mục có `type` khác rỗng thuộc tập đóng `{string,int,number,bool,enum,object,list,secret}`, `allowed_scopes` khác rỗng, `default` (có thể `null`), `secret` và `restart` là boolean, `enum` chỉ xuất hiện khi `type="enum"`; 0 mục thiếu `type`. (nguồn: "GET    /settings/schema                       → metadata key (type, enum, scope, secret, restart)")
- **F-054-AC-2** (Must): Given registry có hai mục cùng `key`, when dựng registry (hoặc `create_app`), then tiến trình dừng fail-fast với lỗi nêu đúng tên key trùng ngay trong `create_app()` (`app/api/server.py:198-200`), **trước khi mở DB hay phục vụ route nào**, nên `/healthz` không bao giờ trả 200; điểm vào phục vụ `server.run()` (`app/api/server.py:372`) gọi `create_app()` không bắt ngoại lệ nên tiến trình thoát với mã khác 0 (oracle: subprocess trên `run()` với catalog trùng — việc của QA); không mục nào bị ghi đè im lặng để "chạy được". (nguồn: "duplicate key or a write to an unregistered key is refused (boot fail-fast naming the key; 422 on write)"); điểm vào phục vụ: `app/api/server.py:198-200,372` (không phải `app/main.py:38-77` — CLI readiness của M-009, không dựng catalog, `return 0`)
- **F-054-AC-3** (Must): Given một mục registry thiếu `type`, thiếu `allowed_scopes`, hoặc `type` ngoài tập đóng, when dựng registry, then fail-fast nêu tên key và trường thiếu/sai; không key untyped nào tồn tại trong tiến trình đang chạy. (nguồn: "every key declares schema/type/default/allowed scopes … no untyped keys"; phụ lục §D: "mọi key có schema (không untyped)")
- **F-054-AC-4** (Must): Given key `x` không có trong registry, when gọi `PUT /settings/x` hoặc `POST /settings/validate` với `key=x`, then cả hai trả 422 với body nêu `key` và mã `unknown_key`; số row `app_settings` và `app_settings_audit` không đổi và 0 transaction ghi được mở. (nguồn: "a write to an unregistered key is refused (boot fail-fast naming the key; 422 on write)")
- **F-054-AC-5** (Must): Given key khai `type="int"` và key khai `type="enum"` có danh sách hợp lệ, when ghi `"abc"`, ghi `true` cho key int, hoặc ghi giá trị ngoài danh sách enum, then 422 nêu `key`, `field`, kiểu mong đợi và (với enum) danh sách hợp lệ, 0 row được ghi; ngược lại giá trị hợp lệ được lưu dạng JSON canonical và đọc lại đúng giá trị đã gửi. (nguồn: "One typed store"; "every key declares schema/type/default/allowed scopes")
- **F-054-AC-6** (Must): Given key `k` khai `default=5` và không có row ở cả ba lớp, when gọi `GET /settings?scope=project&scope_id=P`, then trả `value=5`, `source="default"`, `revision=null`, và phép đọc không tạo row nào trong `app_settings`. (nguồn: "every key declares schema/type/default/allowed scopes")
- **F-054-AC-7** (Must, boundary — migration): Given DB đang `PRAGMA user_version=5` và đã có dữ liệu ở các bảng cũ, when chạy `migrate()`, then bậc 6 áp dụng trong đúng một transaction `BEGIN IMMEDIATE` + `PRAGMA user_version=6`: `app_settings` tồn tại với 7 cột (`key`,`scope`,`scope_id`,`value_json`,`revision`,`updated_at`,`updated_by`), `PRIMARY KEY (key,scope,scope_id)` và 3 CHECK (enum scope, `(scope='global')=(scope_id='')`, `revision>=1`); `sqlite_master.sql` của 5 bậc trước giữ nguyên từng byte; chạy lại `migrate()` là no-op; mở cùng DB bằng build `SCHEMA_VERSION=5` bị từ chối `"database schema v6 is newer than this build (v5)"`. (nguồn: "One typed store, one migration step v5→v6 … Additive only; steps 1..5 untouched; SCHEMA_VERSION 5→6"; phụ lục §E)

## In Scope

- Registry khai báo key: `type`, `default`, `allowed_scopes`, `secret`, `restart`, `enum`, mô tả — một nguồn duy nhất cho cả P6.
- Dựng registry fail-fast: trùng key, thiếu schema, `type` ngoài tập đóng.
- Bảng `app_settings` ở bậc v6: cột, khoá chính ba thành phần, 3 CHECK (phụ lục §E).
- `GET /settings/schema` làm hợp đồng cho M-020/F-072 và cho QA.
- Cổng validate kiểu/enum + chuẩn hoá JSON dùng chung cho `PUT` và `POST /settings/validate`.
- Ngữ nghĩa `default` của registry khi không có row ở lớp nào.

## Out of Scope

- Nội dung key nghiệp vụ của module khác (`models.*`, `reasoning.*`, `mcp.*`, `skills.*` do M-016..M-019 sở hữu) — M-015 chỉ cung cấp cơ chế và cổng ghi.
- Ladder global < workspace < project và `explain()` (F-055); ETag, audit append-only và WS (F-056).
- UI Configuration Center và form sinh từ `/settings/schema` (M-020/F-072).
- Đọc `os.environ`/keyring trực tiếp: secret chỉ là tham chiếu `$secret` (F-056); resolve giá trị thô thuộc M-016.
- Ghi nhiều key trong một transaction (batch), di trú dữ liệu từ file `.env`/`settings.json` cũ, và nới `CHECK` ở các bậc sau.
- Sửa `_state.md`, `docs/intel/**`, mã M-002/M-009/M-012 ngoài seam đã đọc.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Module tiêu thụ (M-016..M-019) | writer (khai báo) | Khai `SettingKey` lúc import; không tự tạo bảng cấu hình riêng, không ghi DB trực tiếp. |
| Registry (in-process) | gatekeeper | Dựng một lần lúc boot; fail-fast khi trùng/thiếu schema; không cho ghi key ngoài registry. |
| Settings store (in-process) | writer | Ghi qua `Repository` + `SingleWriterQueue` (M-009), bump `revision` mỗi lần ghi. |
| Operator/QA | reader + writer (HTTP) | Đọc schema, ghi giá trị qua `/settings` (F-056); không sửa registry lúc chạy. |
| `Repository` (M-009) | dependency | Đường ghi DB duy nhất; F-054 không mở kết nối ghi riêng. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `SettingKey` | `key`, `type` (∈ tập đóng 8 giá trị), `default` (JSON, có thể `null`), `allowed_scopes` (⊆ 3 cấp), `secret: bool`, `restart: bool`, `enum: [str]`, `description`. |
| `SettingRow` | `key`, `scope`, `scope_id`, `value_json` (JSON canonical), `revision ≥ 1`, `updated_at`, `updated_by`; PK `(key,scope,scope_id)`. |
| `RegistryCatalog` | Danh sách `SettingKey` đã kiểm duyệt, tra cứu theo key; bất biến sau khi dựng. |
| `MigrationStep6` | Bậc `user_version` 5 → 6: `app_settings` + `app_settings_audit` + index + 2 trigger, một transaction. |
| `SchemaEntry` | Mục trả bởi `GET /settings/schema`: metadata của một `SettingKey`, không kèm giá trị đã lưu. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F054-1 | Mọi key phải khai `type`, `default`, `allowed_scopes`; không tồn tại key untyped — thiếu là dừng boot, không phải cảnh báo. | registry | "every key declares schema/type/default/allowed scopes … no untyped keys" |
| BR-F054-2 | Key là duy nhất trong registry; trùng key ⇒ dừng boot với thông điệp nêu key, không ghi đè mục trước. | registry | "duplicate key … boot fail-fast naming the key" |
| BR-F054-3 | Mọi ghi đi qua cổng registry + validate trước DB: key ngoài registry hoặc sai kiểu ⇒ 422, 0 row, 0 audit. | write path | "a write to an unregistered key is refused … 422 on write" |
| BR-F054-4 | `value_json` là JSON canonical (sắp xếp khoá) để round-trip ổn định và so sánh byte được trong test. | storage | AC-F054-5; phụ lục §E |
| BR-F054-5 | `default` là thuộc tính registry, không phải row trong DB: đọc khi không có giá trị không được tạo dữ liệu. | resolve | AC-F054-6 |
| BR-F054-6 | Bậc v6 là bậc duy nhất của module: một `BEGIN IMMEDIATE` + bump `user_version`, additive, không sửa bậc 1..5, không `CREATE TABLE IF NOT EXISTS`. | schema | `app/storage/migrations.py:1-20,36,322-328`; "Additive only; steps 1..5 untouched" |
| BR-F054-7 | Registry không được đọc `os.environ` hay keyring để lấy giá trị; mọi giá trị nghiệp vụ đến từ DB hoặc `default`. | boundary | F-056 "Secrets are references only" |

## Testing Strategy

(populated by qa stage)
