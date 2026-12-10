# ADR-015 — Settings có kiểu, một bảng + audit, secret chỉ là tham chiếu keyring:// hoặc env://

**Status:** Accepted · **Module:** M-015 (F-054..F-056)

## Context

Năm bề mặt cấu hình của P6 cần đọc/ghi cùng một loại dữ liệu: key có kiểu, giá trị theo phạm vi, thay
đổi có truy vết. Hiện repo chưa có bảng cấu hình nào (schema ladder dừng ở v5) và code đọc `os.environ`
trực tiếp. API key không được nằm thô trong DB, log hay response.

## Decision

1. **Một settings store có kiểu**: registry key khai báo kiểu, enum, default, scope cho phép,
   `secret`, `restart_required`; boot fail-fast khi registry trùng key hoặc default sai.
2. **Một migration v6 duy nhất** cho cả P6: `app_settings(key, scope, scope_id, value_json, revision,
   updated_at, updated_by)` và `app_settings_audit` append-only (trigger chặn UPDATE/DELETE). Provider,
   binding, policy, ngưỡng reasoning đều là giá trị JSON có schema của key — không bảng riêng, nên các
   module sau không chạm `migrations.py`.
3. **Ưu tiên** global < workspace < project; `explain(key)` trả chuỗi nguồn; xoá override trả giá trị
   kế thừa. Ghi qua single-writer queue, ETag/revision, 409 khi revision cũ.
4. **Secret**: key đánh dấu `secret` chỉ nhận `{"$secret": "keyring://qa-studio/<provider>/api_key"}`
   hoặc `{"$secret": "env://TÊN_BIẾN"}`. Keyring là mặc định (Windows Credential Manager qua
   `app/data/secrets.py`), `env://` là đường lui cho CI/headless. Mọi giá trị khác bị từ chối ở
   validate; giá trị thô chỉ tồn tại trong bộ nhớ khi resolve.
5. API: `GET /settings/schema`, `GET /settings`, `GET /settings/explain/{key}`, `PUT/DELETE
   /settings/{key}`, `POST /settings/validate`, `GET /settings/audit`; WS `settings.changed`.

## Consequences

- Không có FK/SQL constraint cho provider/policy; bù bằng validator + test round-trip. Nếu cần truy vấn
  theo provider, thêm bảng additive ở v7 mà không phá hợp đồng.
- Audit là nguồn revert: mỗi thay đổi một dòng, secret đã che; retention mặc định 365 ngày.
- Leak-scan của M-012/F-044 chạy trong gate cho mọi module ghi secret.

## Alternatives rejected

- **Bảng riêng cho từng module**: nhiều bước ladder, tranh chấp `migrations.py` khi chạy song song, và
  audit mỗi nơi một kiểu.
- **Chỉ `env://`**: không đáp ứng yêu cầu lưu keyring; người dùng desktop không thể nhập key trong app.
- **Lưu secret thô trong `value_json`**: rò qua backup/export/log, trái ADR-006.
