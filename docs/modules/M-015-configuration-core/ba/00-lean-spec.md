---
module: M-015
stage: engineering-business-analyst
verdict: Pass
source: docs/MODULE_PLAN.md §1.2 (M-015/P6.1/F-054..F-056); reports/s-8fe2ad1ed3fc-272443114a54/phu-luc-p6-dang-ky-module-feature.md §D/§E/§F/§G; docs/MASTER_SPECIFICATION.md §4.1/§7.1/§10.1; docs/adr/ADR-006-secret-masker-zero-leak.md; docs/intel/_intake/TRI-1796882447492-3793.json; module-brief.md (read-only)
features: F-054, F-055, F-056
depends-on: M-002 (SQLite WAL/FTS5), M-009 (runtime platform)
revised: "rev1 — 2026-12-10, bản đầu cho P6.1"
---
# Lean Spec — M-015 Configuration Core
Mục tiêu (module-brief, nguyên văn): "Một store cấu hình có kiểu (bảng app_settings, ladder v6) làm nền chung cho mọi module P6: registry key có schema, phân tầng global < workspace < project, API đọc/ghi có ETag và audit append-only; secret chỉ là tham chiếu $secret (keyring://, env://), giá trị thô không vào DB, audit, log hay response." M-015 bán **cơ chế**; nội dung key do module tiêu thụ khai.
## Phạm vi & Non-goals
- **Trong phạm vi:** registry key có kiểu + fail-fast; `app_settings`/`app_settings_audit` ở bậc v6; ladder `global`<`workspace`<`project` với `explain()`; 7 route `/settings*` có ETag/`If-Match`, audit append-only, secret chỉ là ref; event `settings.changed` sau commit.
- **Non-goals:** key nghiệp vụ của M-016..M-019; resolve secret thô / keyring / test provider (M-016/F-058); UI Configuration Center (M-020/F-072); batch multi-key, import cấu hình, đồng bộ nhiều máy, RBAC (Q-04).
## Actors & Flows
- **Actors:** module tiêu thụ (khai `SettingKey` lúc import); settings store + `Repository`/`SingleWriterQueue` (M-009, đường ghi duy nhất); operator/QA (HTTP); auditor (đọc audit); M-020 (reader `schema`/`explain`, nghe event); `EventBus` (publish); `secrets` (M-012/F-044: ref + che dấu).
- **Main:** dựng registry (fail-fast) → `GET /settings/schema` → `GET`/`explain` tính ladder → `PUT`: precondition → validate kiểu + secret-ref → một transaction row+audit → commit → publish `settings.changed` → 200 kèm `ETag`.
- **Alternate:** `if_revision=0` trên key/scope chưa có row ⇒ tạo `revision=1`; xoá override ⇒ row mất, giá trị kế thừa trở lại; `POST /settings/validate` chạy đúng chuỗi validate nhưng dừng trước bước ghi.
- **Error:** 409 revision cũ (kèm `current_revision`/ETag, 0 ghi) · 422 key lạ/kiểu sai/`scope` sai/`scope_id` không tồn tại/secret-ref sai · 428 thiếu precondition khi `DELETE` · 404 xoá row không tồn tại · boot dừng nêu tên key khi registry trùng hoặc untyped — `create_app()` dựng catalog trước khi mở DB (`app/api/server.py:198-200`) nên `server.run()` không phục vụ route nào và thoát non-zero.
## Acceptance Index

| Feature | AC (ưu tiên) — taxonomy edge của nhánh lỗi | Đích kiểm | Đối chứng âm |
|---|---|---|---|
| F-054 Typed Settings Registry | F-054-AC-1..AC-6 (Must), AC-7 (Must/migration-boundary) — completeness, duplicate-id, malformed, unknown-key, type-boundary, empty-state | `tests/test/test_settings_registry.py` | trùng key vẫn boot; row ghi cho key lạ; bảng cũ đổi byte |
| F-055 Scope & Precedence | F-055-AC-1..AC-6 (Must), AC-7 (Must/derived) — precedence, explain-consistency, inherit-after-delete, cross-tenant-leak, scope-invariant, scope-denied, empty-state | `tests/test/test_settings_resolve.py` | đọc chéo project; `explain` thiếu lớp; xoá override trả giá trị cũ |
| F-056 Settings API, Audit & Refresh | F-056-AC-1..AC-5 (Must), AC-6 (Must/ordering), AC-7 (Must/derived) — stale-write, not-found, missing-precondition, audit-completeness, append-only, secret-leak, no-write | `tests/test/test_settings_api.py` | 409 vẫn ghi; audit sửa/xoá được; event trước commit; literal thô vào DB/log |

Toàn văn tiêu chí nằm trong `_features/*/feature-brief.md` (nguồn duy nhất); bảng trên chỉ giữ id. **Cổng kiểm** (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`.
## Cross-feature Business Rules

| ID | Rule (áp cho cả 3 feature) | Nguồn |
|---|---|---|
| BR-1 | Một `app_settings` + một `app_settings_audit` ở bậc v6 (`user_version` 5→6), additive, một transaction; steps 1..5 không đụng tới; mọi module P6 ghi qua đây, không bảng riêng. | "One typed store, one migration step v5→v6"; §E; `migrations.py:36,322-328` |
| BR-2 | Ghi cấu hình đi qua `Repository` + `SingleWriterQueue` (M-009); F-054..F-056 không mở kết nối ghi riêng, không ghi từ handler ngoài writer. | `app/repository/repository.py` (mẫu `_tx`) |
| BR-3 | Key phải đăng ký (`type`/`default`/`allowed_scopes`) trước khi ghi; trùng hoặc thiếu schema ⇒ dừng boot nêu tên key; key lạ ⇒ 422 `unknown_key`, 0 row/0 audit. | F-054; §D F-054 |
| BR-4 | Ladder `global`<`workspace`<`project`, bất biến `(scope='global')=(scope_id='')` ép ở API và ở CHECK; không rò giá trị giữa hai project. | F-055; §E |
| BR-5 | Secret chỉ là ref `{"$secret": "<env\|keyring>://<key>"}`; literal thô bị từ chối ở cổng ghi; che dấu dùng lại `app/security/secrets.py`, không viết lại logic masker. | "Secrets are references only"; ADR-006 |
| BR-6 | Mọi write mang precondition (`if_revision`/`If-Match`); mỗi thay đổi đúng một audit row; `settings.changed` chỉ phát sau commit. | F-056; §F |
## Non-Functional Requirements

| ID | Quality characteristic | Target đo được | Nguồn |
|---|---|---|---|
| NFR-1 | Hiệu năng đọc | `GET /settings` (50 key, 3 lớp) p99 ≤ 50 ms; ≤ 4 truy vấn/request (không N+1) | derived |
| NFR-2 | Hiệu năng ghi | `PUT` (validate + row + audit + commit) p99 ≤ 30 ms | derived |
| NFR-3 | Freshness | `settings.changed` tới subscriber ≤ 1 s sau commit và **không bao giờ** trước commit | §D F-056; §F |
| NFR-4 | Bảo mật zero-leak | 0 lần literal secret thô trong DB/audit/log/response sau 20 lần ghi; 0 lời gọi keyring khi `validate`/`resolve` ref | contract; ADR-006 |
| NFR-5 | Toàn vẹn audit | 0/20 lần `UPDATE`/`DELETE` audit thành công; 100% thay đổi thành công có đúng 1 audit row | §D F-056 |
## Constraints & Data/Permission Boundaries
- **Người dùng:** Q-04 một người dùng cục bộ, không RBAC — "role" chỉ là mức truy cập trong tiến trình; route `/settings*` chịu cùng cổng token `app.state.auth_required` (`app/api/server.py:212`).
- **Dữ liệu:** bảng mới không có FK (đánh đổi §E) ⇒ validator `scope_id` là lớp bù duy nhất; `value_json` canonical; audit không có cột `action` (create/update/delete suy từ `old_value_json`/`new_value_json` NULL).
- **Hợp đồng chéo:** `WS_EVENT_NAMES` mở rộng đúng một tên (`settings.changed`, 7→8); mirror `apps/desktop-ui/src/types/sop.ts` do M-007 sửa (lệch thì chặn release); `GET /settings/schema` là hợp đồng cho M-020/F-072.
- **Seam tái dùng (không viết lại):** `parse_secret_ref` (`app/security/secrets.py:73`), `assert_clean_text` (`:253`), `scan_db`, `EventBus.publish` (`app/api/events.py:31-39`), ladder (`app/storage/migrations.py:322-328`). Không copy mã từ `knowledges/` (D-10).
- **Ranh giới ghi của module:** `app/settings/**`, một router `/settings` trong `app/api/`, bậc v6 trong `migrations.py`; không sửa `apps/**`, `docs/intel/**`, mã M-002/M-009/M-012.
## Open Decisions

| ID | Quyết định | Đã chọn mặc định (ai có thể lật) |
|---|---|---|
| OD-1 | `workspace` scope_id được định danh bằng gì? | `projects.workspace_path` chuẩn hoá của project đang resolve (project chung đường dẫn chia sẻ lớp workspace); cách đọc khác: một id workspace máy-cục-bộ duy nhất — `engineering-solution-designer` + project owner |
| OD-2 | Cơ chế/header xác thực cho `/settings*` khi `auth_required` | `Authorization: Bearer`, so sánh constant-time như `_authorized` của `/ws` — `utility-security-auditor-design` |
| OD-3 | Bộ key khởi điểm do M-015 sở hữu | `[CẦN BỔ SUNG: danh sách key nghiệp vụ M-015 seed sẵn, nếu có]` — mặc định M-015 ship registry rỗng + cơ chế, M-016..M-019 tự khai key — software-project-manager / product owner |
