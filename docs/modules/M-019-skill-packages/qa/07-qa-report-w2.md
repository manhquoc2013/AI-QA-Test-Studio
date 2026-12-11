# M-019 — Wave-2 verification battery (QA report)

**Revision đo:** `331c333a3ef19f6bebdaf6649d33ffa7708a853b` (`chore(candidate): M-019 validation candidate`)
**Người chạy:** qa-engineer (wave 2) — chủ sở hữu duy nhất của lượt chạy suite trên revision này.
**Phạm vi:** 17 AC của F-067/F-068/F-069 + bốn oracle SEC-1/SEC-2/SEC-3 mà design plan (dòng 41-57) trích dẫn nhưng chưa tồn tại + probe 8 route `/skills`.

## 1. Kết luận ngắn

Battery **đỏ**: 1 ca đỏ trong `test_f068_skill_scope_version.py` — oracle SEC-2 mới
`test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside`. Đây là **lỗi sản phẩm**,
không phải lỗi oracle: `uninstall_skill` xoá một package nằm **ngoài** cây project khi đường dẫn đi qua
một junction (Windows) hoặc khi link nằm ở thành phần `.qa` / `.qa/extensions`. D-9 và threat model
SEC-2/MF-2 yêu cầu lstat-refuse **mọi** thành phần trước khi create/replace/delete.

Ba oracle SEC còn lại **xanh** trên implementation hiện tại. Hai lệch hợp đồng nhỏ (design ↔ code) được
ghi ở §5.

## 2. Bảng lệnh — working directory, exit code, số test

| # | Lệnh | cwd | Exit | Kết quả | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **1** | **23 passed, 1 failed / 24** (F-067 12/12 xanh; F-068 11/12, đỏ `test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside`) | `run_call_00_A0Tu1KRF4CLRjN8wY1dy5717` |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | `run_call_01_6EuMEiNOFS13BUQB11Nv5408` |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | 0 | 6 pass, 0 fail | `run_call_02_A4BAXcVTWAzxfEa5yjXD2538` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt (No violations) |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` | repo root | 0 | `tsc --noEmit`, no diagnostics | lint receipt (No violations) |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py -q` | `services/agent-orchestrator` | 0 | **50 passed, 1 skipped / 51** | `run_call_01_3PKbHlkdXFbjTlOCbdHN9100` |
| 8 | `python -m pytest tests/test/test_reasoning_policy.py -q` (F-062-AC-6 pin `DEFAULT_SETTING_KEYS == ()`, test `test_f062_ac6_default_registry_stays_empty_and_bare_app_boots`) | `services/agent-orchestrator` | 0 | 13 passed / 13 | `run_call_00_givX5hpY4PzPsAcFgjK97243` |

Ghi chú: lệnh 1 chạy hai file trong **một** invocation; ca đỏ duy nhất thuộc F-068 nên phép chia
F-067 12/12 — F-068 11/12 là suy ra trực tiếp từ receipt đó, không phải lần chạy thứ hai.

## 3. Oracle đã bổ sung (lỗ hổng design plan dòng 41-57)

| Oracle | File / test | Điều khiển | Kết quả |
|---|---|---|---|
| SEC-1 | `test_f067_skill_package_install.py::test_ac3_zip_lies_about_file_size_and_is_refused_at_cap` | D-1: archive khai `file_size` = 16 nhưng giao 2 MiB, cap 1 MiB | **XANH** — refused, không byte nào vào cây, 1 deny row. Reason trả về là `io_error` (xem F-W2-02) |
| SEC-2 | `test_f068_skill_scope_version.py::test_ac6_unregistered_project_root_is_refused` | D-9: `project_root` không có trong `projects.workspace_path` → 403 `project_root_unregistered`, không tạo thư mục; root đã đăng ký thì cài được | **XANH** |
| SEC-2 | `test_f068_skill_scope_version.py::test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside` | D-9: junction tại `.qa`, `.qa/extensions`, `.qa/extensions/project`, `.qa/extensions/project/skills` | **ĐỎ — defect W2-D1** |
| SEC-3 | `test_f068_skill_scope_version.py::test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused` | D-9: token gắn với digest đã preview; nguồn đổi sau preview → `duplicate_conflict`, digest trên đĩa không đổi; ca đối chứng không swap thì apply thành công | **XANH** |
| D-7 (bổ trợ) | `test_f068_skill_scope_version.py::test_ac6_skills_routes_mount_behind_the_token_and_refuse_bad_scopes` | 8 route `/skills` mounted, anonymous 401 (không 404), scope `builtin`/`global` 403, `project_root` lạ 403 | **XANH** |

Cập nhật `qa/acceptance-map.json`: thêm 5 cặp `(ac_id, file, test_name)` — AC-3, AC-6 ×2, AC-7, AC-10
(tổng 44 cặp). Không ca nào trong file mới dùng skip/xfail có điều kiện; link được tạo bằng
`os.symlink`, fallback `cmd /c mklink /J` (junction) và loại link đã dùng được ghi trong thông điệp lỗi.

## 4. Phủ AC

- **F-067 (AC-1..AC-5)**: 12/12 xanh, gồm 4 ca biên cap/entry cũ + oracle SEC-1 mới.
- **F-068 (AC-6..AC-11)**: 11/12 xanh; **AC-10 đỏ** ở nhánh SEC-2 (link component). Các nhánh AC-6/AC-7/AC-8/AC-9/AC-11 xanh.
- **F-069 (AC-12..AC-17)**: 9/9 xanh.
- **UI (F-067..F-069 render)**: 6/6 xanh (`skills_settings.test.ts`).
- Tổng: 16/17 AC xanh hoàn toàn; **AC-10 đỏ** vì điều khiển D-9 chưa đạt.

## 5. Defect / finding

### W2-D1 — SEC-2 / D-9: uninstall xoá package ngoài cây project qua junction (**High**, owner: backend-developer)

Bằng chứng (receipt `run_call_00_A0Tu1KRF4CLRjN8wY1dy5717`):

```
'.qa' (junction) did not refuse: UninstallReport(status='uninstalled', removed_path='...\project-0\.qa\extensions\project\skills\SK-9')
'.qa' (junction) deleted or rewrote a file outside the project tree
'.qa/extensions' (junction) ... deleted or rewrote a file outside the project tree
'.qa/extensions/project' (junction) ... deleted or rewrote a file outside the project tree
'.qa/extensions/project/skills' (junction) ... deleted or rewrote a file outside the project tree
```

Nguyên nhân đọc được từ code: `app/skills/manage.py` chỉ kiểm `target.parent` và `target.parent.parent`
bằng `Path.is_symlink()`. Hai lỗ:
1. Trên Windows/Python 3.12, `os.path.islink()` trả `False` cho **junction** (3.12 thêm `os.path.isjunction`
   đúng vì lý do này); F-049 đã có `_is_link()` xử lý `FILE_ATTRIBUTE_REPARSE_POINT`
   (`app/extensions/loader.py:51`), M-019 không dùng lại.
2. Hai thành phần `.qa` và `.qa/extensions` không nằm trong phép kiểm nào.

Tác động: hai thao tác ghi (uninstall, và cùng lớp lỗi ở create/replace) có thể xoá/ghi ngoài cây project
khi kẻ tấn công cục bộ đặt junction trong project root. Sửa: lstat-refuse **mọi** thành phần từ
`project_root` xuống bằng `_is_link` của F-049. Route: backend-developer.

### W2-D2 — reason code cho zip nói dối size (**Low**, owner: solution-designer + backend-developer)

D-1/WO-M019-01 viết "a zip that under-states `file_size` is refused at **cap+1**" với `size_exceeded`.
Thực tế `ZipExtFile.read(n)` cắt theo `file_size` đã khai, nên byte counter không bao giờ tới cap+1; archive
hỏng CRC và bị từ chối với `io_error`. Điều khiển **an toàn vẫn đạt** (refused, 0 byte, 1 deny row) nên
oracle chốt theo lớp tương đương `{size_exceeded, io_error}` và ghi rõ lý do trong docstring. Cần design
viết lại WO-01, hoặc dev thêm phép so declared-vs-actual nếu mã `size_exceeded` là hợp đồng.

### W2-D3 — lệch tên hợp đồng design ↔ code (**Low**, owner: solution-designer)

- D-7 ghi `GET /skills/trace`; code mount `GET /skills/selection` (`app/api/skills_router.py:255`, probe xanh).
- D-2 ghi hai key `skills.install_max_bytes` / `skills.install_max_entries`; code ship một key
  `skills.limits` (object, default `max_bytes = 8 MiB`, `max_entries = 2000`) — `app/settings/registry.py:346`.
  Default cap thấp hơn design (10 MiB) nên không nới lỏng bảo mật, nhưng giá trị mặc định là tham số bảo vệ.

## 6. Rủi ro còn lại

1. **W2-D1 chưa sửa** → module không thể release; `test_ac10_…` phải đỏ cho tới khi sửa.
2. Môi trường này **không tạo được symlink** (thiếu quyền) nên oracle SEC-2 chỉ chạy nhánh junction; nhánh
   symlink cần một CI POSIX để phủ.
3. `install_package` (create/replace) có cùng lớp kiểm thành phần; oracle hiện chỉ phủ `uninstall_skill`.
4. F-067/F-068 dùng seam hàm; phần HTTP của AC-7/AC-10 (route apply/uninstall) chỉ được phủ gián tiếp qua
   test route-gating, không có ca end-to-end 403/422 cho hai route đó.

## 7. Ghi chú vận hành

- Không sửa production code, `app_shell.test.ts`, `docs/intel/**`, `_state.md`, `design/**`, `ba/**`.
- File đã sửa bởi QA: `services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py`
  (thêm 1 helper + 1 test), `.../test_f068_skill_scope_version.py` (thêm 4 test + 2 helper + 2 import),
  `qa/acceptance-map.json`, báo cáo này.
- Lượt chạy hợp lệ cho revision `331c333a3`; mọi sửa code sau thời điểm này làm receipt trên thành cũ.
