# M-019 — Wave-2 verification battery (QA report, re-graded)

**Revision re-grade:** `0edeee9c4d63e9354acfa90e44e33f8c2245d8e8` (`chore(candidate): M-019 validation candidate`), sau `331c333a3`.
**Người chạy:** qa-engineer (wave 2) — chủ sở hữu lượt chạy suite trên revision này.
**Phạm vi:** 17 AC (F-067/F-068/F-069) + 4 oracle SEC-1/2/3 của design plan (dòng 41-57) + hợp đồng router 8 route `/skills` + nửa UI của AC-1/AC-7.

## 1. Kết luận

Battery **còn 1 lỗi sản phẩm**: **UI Apply luôn bị từ chối** — client `applyUpgrade` không gửi `source_sha256`, trong khi `apply_upgrade` bắt buộc digest đã preview. Máy chủ (29/29 pytest) và mọi gate khác đều xanh; AC-10 đã xanh với đủ 4 thành phần junction.

## 2. Bảng lệnh trên `0edeee9c4`

| # | Lệnh | cwd | Exit | Kết quả | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **29 passed / 29** (F-067 13, F-068 16) | `run_call_00_ET_to91ikGT7cSYQY17TvWL8485` |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | `run_call_00_9Y7hjsBASctJxLaYpPHg0105` |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | **1** | **8 pass / 1 fail / 9** — `D-7 apply carries the previewed digest and token the router verifies` | `run_call_01_ET_FXm3KtO18ZxFyy56bWml3799` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` | repo root | 0 | `tsc --noEmit`, no diagnostics | lint receipt |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py tests/test/test_reasoning_policy.py -q` | `services/agent-orchestrator` | 0 | **63 passed, 1 skipped / 64** | `run_call_01_GVEuwhAujZPvJquQ6hUZ0651` |

F-062-AC-6 pin `DEFAULT_SETTING_KEYS == ()` nằm ở `tests/test/test_reasoning_policy.py::test_f062_ac6_default_registry_stays_empty_and_bare_app_boots` và đã chạy trong lệnh 7 (xanh).

## 3. AC → test → verdict

| AC | Test (file) | Verdict |
|---|---|---|
| AC-1 install & validate | `test_f067…::test_ac1_dir_import_installs…`, `::test_ac1_zip_import_installs…`, **`::test_ac1_dry_run_consent_masks_secrets_and_publishes_requirements`** | Pass |
| AC-1 consent UI (SEC-4) | `skills_settings.test.ts::AC-1 consent renders the masked excerpt, requires_mcp and permissions before Import`, `::AC-1 the client sends scope and project_root…` | Pass |
| AC-2 zip-slip | `test_f067…::test_ac2_*` (4) | Pass |
| AC-3 caps | `test_f067…::test_ac3_byte_cap_boundary…`, `::test_ac3_entry_cap_boundary…`, **`::test_ac3_zip_lies_about_file_size_and_is_refused_at_cap`** | Pass |
| AC-4 checksum | `test_f067…::test_ac4_*` (2) | Pass |
| AC-5 rollback | `test_f067…::test_ac5_duplicate_conflict_rolls_back…` | Pass |
| AC-6 scope/read model | `test_f068…::test_ac6_inventory_reports_project_source…`, **`::test_ac6_unregistered_project_root_is_refused`**, **`::test_ac6_skills_routes_mount_behind_the_token…`**, **`::test_ac6_router_refuses_traversal_and_ignores_a_body_root`** | Pass |
| AC-7 preview/apply | `test_f068…::test_ac7_preview_reports_diff_and_writes_nothing…`, **`::test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused`**, **`::test_ac7_apply_over_http_needs_digest_and_matching_token`** | Pass (server); **Fail (UI client)** |
| AC-8 upgrade rollback | `test_f068…::test_ac8_upgrade_failure_rolls_back…` | Pass |
| AC-9 pin | `test_f068…::test_ac9_pin_blocks_upgrade_and_unpin_restores_latest` | Pass |
| AC-10 uninstall | `test_f068…::test_ac10_uninstall_project_copy_reveals_workspace_version`, `::test_ac10_uninstall_builtin_refused_without_writing`, **`::test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside`**, **`::test_ac10_install_create_refuses_linked_component_and_writes_nothing_outside`** | **Pass** |
| AC-11 deterministic list | `test_f068…::test_ac11_*` (2) | Pass |
| AC-12..AC-16 selection | `test_f069…` (7) | Pass |
| AC-17 trace/determinism | `test_f069…::test_ac17_*` (2), **`test_f068…::test_ac17_selection_route_reads_the_trail_and_each_mutation_audits`** | Pass |

## 4. AC-10 (SEC-2) — đã xanh, liệt kê ca junction

`test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside` chạy 4 layout, mỗi layout dựng link bằng `os.symlink`, fallback `cmd /c mklink /J`, rồi uninstall:

- `.qa` → `refused symlink_escape`; package ngoài còn nguyên.
- `.qa/extensions` → `refused symlink_escape`; ngoài nguyên.
- `.qa/extensions/project` → `refused symlink_escape`; ngoài nguyên.
- `.qa/extensions/project/skills` → `refused symlink_escape`; ngoài nguyên.

`test_ac10_install_create_refuses_linked_component_and_writes_nothing_outside` phủ **create path** (`install_package` → `_commit` → `refuse_linked_components`) với link tại `.qa` và `.../skills`: cả hai trả `status=refused`, `reason_code=symlink_escape`, không package nào xuất hiện ngoài cây.

## 5. Hợp đồng router đã tự kiểm (không dựa vào lời dev)

- 8 route `/skills` mounted; anonymous → **401** (không 404); scope `builtin`/`global` → **403** `builtin_read_only`; `project_root` lạ → **403** `project_root_unregistered`.
- **apply gate:** preview → apply thiếu `source_sha256` → **422 `duplicate_conflict`**; digest sai → 422; digest + token đúng → 200 `applied`, version 2.0.0. Package bị đổi sau preview → 422, cây cài đặt giữ digest cũ.
- **traversal:** `DELETE /skills/%2E%2E`, `..%5C..%5Cwindows`, `%2E%2E%2F%2E%2E` bị từ chối (404/422 `path_escape`), canary trong level `workspace` còn nguyên.
- **root không lấy từ body:** POST `/skills/install` kèm `root` trỏ thư mục ngoài → cài vào `app.state.extensions_root`, thư mục ngoài không được tạo.
- **selection:** `GET /skills/selection` đọc `PROCESS_TRAIL` (`app.state.skill_trail is PROCESS_TRAIL`); trace bơm vào trail hiện trong `steps`.
- **audit sink:** route truyền `app.state.extensions.audit`; install ghi 1 row; uninstall ghi 1 row cho **mỗi copy** bị xoá (2 level dir của scope project → 2 row, khớp D-3).

## 6. Defect còn lại

### W2-D4 — UI Apply không gửi digest đã preview (**High**, owner: backend-developer)

`apps/desktop-ui/src/components/skills/skillsClient.ts::applyUpgrade` gửi `apply_token`, `from_version`, `to_version`, `source`, `scope`, `project_root` — thiếu `source_sha256`. `manage.apply_upgrade` (`manage.py:444-451`) từ chối diff không có digest: *"the diff carries no previewed digest"*. Hệ quả: nút Apply trong Settings → Skills **luôn** nhận 422 `duplicate_conflict`; AC-7 chỉ chạy được ở tầng HTTP.

Bằng chứng (2 oracle độc lập): UI `run_call_01_ET_FXm3KtO18ZxFyy56bWml3799` (thiếu `source_sha256` trong body); server `test_ac7_apply_over_http_needs_digest_and_matching_token` (không digest → 422). Sửa: thêm `source_sha256: diff.source_sha256` vào body và vào type `SkillDiff`.

### W2-D2 — câu chữ WO-01 cho zip nói dối size (**Low**, solution-designer)

D-1/WO-M019-01 đòi `size_exceeded` "at cap+1"; `ZipExtFile` cắt theo `file_size` khai nên counter không tới cap+1 và archive hỏng CRC → `io_error`. Oracle chốt lớp `{size_exceeded, io_error}` (an toàn: refused, 0 byte, 1 deny row) và ghi lý do trong docstring; cần design sửa câu chữ hoặc dev thêm so declared-vs-actual.

### W2-D3 — lệch tên hợp đồng design ↔ code (**Low**, solution-designer)

D-7 ghi `GET /skills/trace`, code mount `GET /skills/selection`; D-2 ghi `skills.install_max_bytes`/`skills.install_max_entries`, code ship một key `skills.limits` (default 8 MiB < 10 MiB của design — chặt hơn, nhưng là tham số bảo vệ).

### Quan sát nhỏ (không phải blocker)

`SkillsSection.tsx` có ô "Pin a version" nhưng không có control nào gọi `pinSkill`/`unpinSkill`: AC-9 không thao tác được từ UI (backend green).

## 7. Rủi ro còn lại

1. **W2-D4** phải sửa trước release; `node --test` sẽ còn đỏ cho tới lúc đó.
2. **Nhánh symlink POSIX không kiểm chứng được trên win32**: môi trường này không tạo được symlink (thiếu quyền), oracle rơi xuống junction — đúng vector thực tế của Windows, nhưng nhánh symlink cần CI Linux.
3. Một app dựng bằng `create_app(connection=...)` không boot extension loader → `app.state.extensions` là `None`; test audit bơm đúng sink mà boot sẽ bơm. Production boot có object này, nhưng không có ca end-to-end nào chứng minh chuỗi boot → audit bằng chính app thật.
4. `dry_run` consent mới phủ ở seam hàm và source UI; chưa có ca HTTP `POST /skills/install {dry_run:true}` end-to-end.

## 8. Ghi chú

- Không sửa production code, `app_shell.test.ts`, `docs/intel/**`, `_state.md`.
- File QA sửa trong lượt này: `test_f067_skill_package_install.py` (+1 test consent), `test_f068_skill_scope_version.py` (+5 test, helper `_http_app`/`_headers`), `apps/desktop-ui/tests/skills_settings.test.ts` (+3 test), `qa/acceptance-map.json`, báo cáo này.
- Receipt hợp lệ cho `0edeee9c4`; sửa `skillsClient.ts` sau thời điểm này làm receipt UI thành cũ.

---

# Re-grade 3 — revision `288b9a859B51BD4A1282A65630B3416F51D427D1`

Các mục 1–8 ở trên giữ nguyên làm lịch sử cho `331c333a3` và `0edeee9c4`. Mục này là kết quả trên `288b9a859`, bản sửa W2-D4 và bảy major của code review.

## 9.1 Bảng lệnh trên `288b9a859`

| # | Lệnh | cwd | Exit | Kết quả | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **1** | **34 passed, 2 failed / 36** — đỏ `test_ac9_pin_scope_uses_a_registered_project_id`, `test_ac10_install_through_the_router_refuses_a_linked_component` | `run_call_00_ET_Q5x70K7cQ8oAAaEPe0Sh8766` |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | `run_call_01_ET_ay3iZYXm41ZDX2wHcVqT0301` |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | 0 | **10 pass / 10** | `run_call_01_ET_GzWb6TDlV4V7CDaNKyOR5921` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` (lệnh literal; npm wrapper của dev từng treo ở host-memory admission — **ở lượt của QA nó chạy bình thường**, không thay bằng `tsc` trực tiếp) | repo root | 0 | `> tsc --noEmit` không lỗi | lint receipt |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py tests/test/test_reasoning_policy.py -q` | `services/agent-orchestrator` | 0 | **63 passed, 1 skipped / 64** (gồm pin F-062-AC-6 `DEFAULT_SETTING_KEYS == ()`) | `run_call_01_EfAmnQ9UmA8lmGwW3E0k1686` |

## 9.2 Bảy major — kiểm độc lập

| Major | Oracle | Verdict |
|---|---|---|
| 1. Pin scope dùng project id đã đăng ký, từ chối root lạ | `test_ac9_pin_scope_uses_a_registered_project_id` | **ĐỎ** — id lạ → 403 `project_root_unregistered` (đúng), nhưng id hợp lệ → **500** `SettingValueError: expected if_revision >= 0, got None` (W3-D1) |
| 2. Trail giới hạn 500 và theo từng app | `test_ac17_selection_trail_is_bounded_and_per_app` | Xanh — `PROCESS_TRAIL.max_entries == 500`; store 3 giữ `s2,s3,s4`; app B không thấy row của app A |
| 3. Bản copy do pin chọn không bị phát ra như rejected | `test_ac9_pin_selected_copy_is_effective_and_not_rejected` | Xanh — pin 2.0.0 thành version hiệu lực, `pinned=True`, `source_path` hiệu lực không có trong `rejected` |
| 4. `.staging-*` được dọn khi commit lỗi | `test_ac5_staging_and_old_trees_are_swept_when_a_commit_fails` | Xanh — lỗi cưỡng bức ở target thứ 2, cây trở về trước đó, không còn `.staging-*`/`.old-*` |
| 5. Panel pin/unpin và hiển thị pin hiện tại | UI `AC-9 the panel can pin and unpin a version and shows the current pin` | Xanh (10/10 UI) |
| 6. `dry_run` trả `already_installed` và status đóng băng `ready` | `test_ac1_dry_run_reports_already_installed_and_the_frozen_ready_status` | Xanh — trùng nội dung → `already_installed`; package mới (id khác) → `ready`; dry run không ghi gì |
| 7. Excerpt lấy cả đầu và cuối | `test_ac1_consent_excerpt_samples_head_and_tail` | Xanh — prompt 1.4k ký tự với marker ở hai đầu: excerpt giữ `HEAD-MARKER` và `TAIL-MARKER`, ngắn hơn prompt |

## 9.3 Hai deferred item đã đóng

- **UI pin path:** oracle `AC-9 the panel can pin and unpin a version and shows the current pin` kiểm `SkillsSection` gọi `pinSkill`/`unpinSkill`, render `pinLabel`/`pinned`, version field nối vào call; client gửi `version` + `scopeBody(options)`, unpin là `DELETE`. Xanh.
- **Install junction qua router:** oracle `test_ac10_install_through_the_router_refuses_a_linked_component` — junction `.qa` → `install_package` **có từ chối** (`reason_code=symlink_escape`, không ghi ra ngoài) nhưng route trả **HTTP 200** kèm body `{"status":"refused","reason_code":"symlink_escape",…}` thay vì 422 (W3-D2).

## 9.4 AC → test → verdict trên `288b9a859`

| AC | Verdict | Ghi chú |
|---|---|---|
| AC-1 (install, consent, dry run, excerpt) | **Pass** | 6 oracle xanh (Python 3 + UI 2 + consent HTTP gián tiếp) |
| AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | **Pass** | giữ nguyên từ mục 3, thêm oracle staging-sweep |
| AC-9 (pin) | **Fail** | route pin 500 trên store chưa có row (W3-D1) — backend OK, HTTP không |
| AC-10 (uninstall/create) | **Pass** | 4 junction component + create path + route gọi (route trả 200 sai mã, xem W3-D2) |
| AC-11..AC-18 (F-069) | **Pass** | 9/9 |

## 9.5 Defect trên revision này

### W3-D1 — `PUT /skills/{id}/pin` trả 500 khi chưa có row pin (**High**, owner: backend-developer)

`manage.pin_skill` (`manage.py:580`, cùng hình dạng ở `unpin_skill` `manage.py:602/611`) gọi `settings.put(..., if_revision=getattr(current, "revision", None))`; khi `current is None` (lần pin đầu tiên, DB mới) thì `if_revision=None` và `app/settings/store.py:330-336` ném `SettingValueError: expected if_revision >= 0, got None` → FastAPI 500. Hệ quả: AC-9 không dùng được qua HTTP/UI; nút Pin mới nối của panel sẽ 500. Sửa: khi chưa có row thì bỏ `if_revision` hoặc truyền `0`.

### W3-D2 — install bị từ chối nhưng route trả HTTP 200 (**High contract**, owner: backend-developer)

`POST /skills/install` trả body `{"status":"refused","reason_code":"symlink_escape",…}` với **200 OK**. D-7 quy định mọi refusal khác 403 là 422; client UI kiểm `code` nên sẽ coi đây là thành công. Điều khiển bảo mật vẫn giữ (không byte nào ra ngoài cây), nhưng lỗi bị che. Sửa: route map report `status=="refused"` → 422 `_refuse(reason_code)`.

## 9.6 Rủi ro còn lại (không đổi)

1. Win32 không có quyền tạo symlink → oracle SEC-2 chỉ chạy nhánh junction; nhánh symlink cần CI Linux.
2. App dựng bằng `create_app(connection=…)` không boot extension loader → `app.state.extensions` là `None`; test audit bơm đúng sink mà boot sẽ bơm, chưa có ca end-to-end boot → audit.
3. `POST /skills/install {dry_run:true}` chưa có ca HTTP đầy đủ (consent mới phủ ở seam hàm + source UI).
4. `GET /skills` với `project_id` lạ có thể 500 vì `_pin_scope` ném ngoài `try` của route list — chưa đưa vào oracle (ngoài phạm vi major, ghi nhận).

---

# Grade 4 — revision `1f72e59702f234801ebfe6c9a2b9a499a9c4f45c` (final)

Revision sửa W3-D1 (pin 500 trên store mới), W3-D2 (refused install trả 422) và blocker `PIN_SCOPE_ALWAYS_GLOBAL`. Các mục 1–9 giữ nguyên làm lịch sử.

## G4.1 Bảng lệnh trên `1f72e5970`

| # | Lệnh | cwd | Exit | Kết quả | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **36 passed / 36** | `run_call_00_ET_eLGSvvjKevOaHlUvE1168759` |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | `run_call_01_ET_ciaHdFtyv1omu25wgJ7b6510` |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | 0 | **10 pass / 10** | `run_call_02_ET_Xjh4Ng1jBy8hh1CM2NGo3916` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` (lệnh literal) | repo root | 0 | `> tsc --noEmit`, không lỗi | lint receipt |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py tests/test/test_reasoning_policy.py -q` | `services/agent-orchestrator` | 0 | **63 passed, 1 skipped / 64** (gồm pin F-062-AC-6 `DEFAULT_SETTING_KEYS == ()`) | `run_call_01_mgSBd9w3FzjJve7tEJc04147` |

## G4.2 Hai blocker của QA đã xanh

- **W3-D1**: `PUT /skills/SK-9/pin` với `project_id=P-1` (project đã đăng ký, store chưa có row pin) → **200**, pin ghi tại `scope=project, scope_id=P-1`; `DELETE …/pin` → 200, row biến mất. Cùng test: `project_id=P-ghost` → **403 `project_root_unregistered`**; pin của P-1 **vô hình** với P-2 (`GET /skills?project_id=P-1` → `pinned=true`, `?project_id=P-2` → `pinned=false`), tức `PIN_SCOPE_ALWAYS_GLOBAL` đã đóng. Oracle: `test_ac9_pin_scope_uses_a_registered_project_id`.
- **W3-D2**: `POST /skills/install` với junction `.qa` → **422** `{"code":"symlink_escape"}`, không package nào ra ngoài cây. Oracle: `test_ac10_install_through_the_router_refuses_a_linked_component`.

## G4.3 AC → test → verdict (1f72e5970)

| AC | Oracle chính | Verdict |
|---|---|---|
| AC-1 install/validate/consent | `test_ac1_dir_import_installs…`, `::test_ac1_zip_import_installs…`, `::test_ac1_dry_run_consent…`, `::test_ac1_dry_run_reports_already_installed_and_the_frozen_ready_status`, `::test_ac1_consent_excerpt_samples_head_and_tail`; UI 2 ca | **Pass** |
| AC-2 zip-slip | `test_ac2_*` (4) | **Pass** |
| AC-3 caps | `test_ac3_byte_cap_boundary…`, `::test_ac3_entry_cap_boundary…`, `::test_ac3_zip_lies_about_file_size…` | **Pass** |
| AC-4 checksum | `test_ac4_*` (2) | **Pass** |
| AC-5 rollback/staging | `test_ac5_duplicate_conflict_rolls_back…`, `::test_ac5_staging_and_old_trees_are_swept…` | **Pass** |
| AC-6 scope/read model/route | `test_ac6_inventory…`, `::test_ac6_unregistered_project_root_is_refused`, `::test_ac6_skills_routes_mount…`, `::test_ac6_router_refuses_traversal…` | **Pass** |
| AC-7 preview/apply | `test_ac7_preview_reports_diff…`, `::test_ac7_apply_token_bound…`, `::test_ac7_apply_over_http_needs_digest…`; UI apply body | **Pass** |
| AC-8 upgrade rollback | `test_ac8_upgrade_failure_rolls_back…` | **Pass** |
| AC-9 pin | `test_ac9_pin_blocks_upgrade_and_unpin_restores_latest`, `::test_ac9_pin_scope_uses_a_registered_project_id`, `::test_ac9_pin_selected_copy_is_effective_and_not_rejected`; UI pin control | **Pass** |
| AC-10 uninstall/create | `test_ac10_uninstall_project_copy…`, `::test_ac10_uninstall_builtin_refused…`, `::test_ac10_uninstall_refuses_linked_skills_dir…`, `::test_ac10_install_create_refuses_linked_component…`, `::test_ac10_install_through_the_router_refuses…` | **Pass** |
| AC-11 list determinism | `test_ac11_*` (2) | **Pass** |
| AC-12..AC-16 selection | `test_f069…` (7) | **Pass** |
| AC-17 trace/determinism | `test_f069…::test_ac17_*` (2), `test_ac17_selection_route_reads_the_trail…`, `::test_ac17_selection_trail_is_bounded_and_per_app` | **Pass** |

## G4.4 Defect còn lại (không chặn release)

| ID | Mức | Owner | Trạng thái |
|---|---|---|---|
| W2-D2 — câu chữ WO-01 "refused at cap+1" vs `io_error` thực tế | Low | solution-designer | Design wording; oracle chốt lớp `{size_exceeded, io_error}` có ghi lý do |
| W2-D3 — `GET /skills/trace` (D-7) vs `/skills/selection`; `skills.install_max_*` (D-2) vs `skills.limits` | Low | solution-designer | Lệch tài liệu ↔ code; default 8 MiB chặt hơn 10 MiB |
| G4-O1 — `GET /skills?project_id=<id lạ>` có thể 500 vì `_pin_scope` ném ngoài `try` của route list | Low | backend-developer | Chưa oracled (ghi nhận khi đọc code); pin/unpin đã trả 403 đúng |

## G4.5 Rủi ro còn lại

1. Win32 không có quyền tạo symlink → nhánh symlink của SEC-2 chưa chạy được; cần CI Linux cho `_make_dir_link` nhánh `os.symlink`.
2. App dựng bằng `create_app(connection=…)` không boot extension loader → audit sink được bơm bằng đúng seam mà boot dùng, chưa có ca end-to-end boot → audit.
3. `POST /skills/install {dry_run:true}` chưa có ca HTTP đầy đủ; consent phủ ở seam hàm + source/contract UI.
4. G4-O1 (low) chưa có oracle.

## G4.6 Kết luận

Mọi AC-1..AC-17 có oracle xanh trên `1f72e5970`; hai blocker W3-D1/W3-D2 và blocker `PIN_SCOPE_ALWAYS_GLOBAL` đã đóng bằng oracle của QA, không dựa vào lời dev. Battery xanh toàn bộ: 36 + 9 pytest, 10 UI, ruff, check_layers, typecheck, 63 regression. **Pass** ở mức QA wave 2; các mục Low ở G4.4 là ghi chú tài liệu, không phải điều kiện release.

## G4.7 Bổ sung map: criterion `MF-4` (threat model)

Gate `acceptance_oracle` trả `acceptance_criterion_deferred` cho dòng MF-4 của `security/03-threat-model.md` (consent surface: prompt excerpt đã mask + `requires_mcp` + `permissions` trước Import) vì map chỉ có các dòng `AC-n`. Đã chọn nhánh (a) — criterion **đã được đo** bởi test có thật, nên map thêm hai dòng `ac_id: "MF-4"` (kiểu các dòng `M18-4`/`S2` mà M-018 dùng cho criterion bảo mật):

- `{"ac_id": "MF-4", "file": "services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py", "test_name": "test_ac1_dry_run_consent_masks_secrets_and_publishes_requirements"}` — test định nghĩa tại dòng 740, xanh trong lượt 36 passed.
- `{"ac_id": "MF-4", "file": "apps/desktop-ui/tests/skills_settings.test.ts", "test_name": "AC-1 consent renders the masked excerpt, requires_mcp and permissions before Import"}` — test định nghĩa tại dòng 174, xanh trong lượt 10 passed.

Không dòng nào khác bị flag: gate chỉ trả đúng một finding (MF-4), và cả hai file map vẫn chạy xanh sau khi thêm. Không đặt `due_stage` cho MF-4 vì criterion đã có oracle thực thi trên revision này.


