# M-019 — Wave-2 verification battery (QA report)

**Source revision:** `1f72e59702f234801ebfe6c9a2b9a499a9c4f45c` (`chore(candidate): M-019 validation candidate`); docs revision `df914a69e`.
**Author:** qa-engineer (wave 2) — sole owner of the suite run on this revision.
**Scope:** 17 ACs of F-067/F-068/F-069, the SEC-1/2/3 oracles the design plan cites, the eight `/skills` routes, and the UI half of AC-1/AC-7/AC-9.
**Prior history:** the archived copy (`.archive/2026-12-11T10-41-21Z/qa/07-qa-report-w2.md`) keeps the 331c333a3 → 288b9a859 audit trail; this file is re-authored against `1f72e5970` with fresh receipts.

## 1. Result

**Pass.** Every AC-1..AC-17 has a green oracle on this revision; the two QA blockers from the previous grade (W3-D1 fresh-store pin 500, W3-D2 refused install returning 200) and the review blocker `PIN_SCOPE_ALWAYS_GLOBAL` are closed and re-verified by my own tests, not by the dev's word.

## 2. Commands, working directory, exit codes

| # | Command | cwd | Exit | Result | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **36 passed / 36** | `run_call_00_bAgLT3jkahZUlpatax0t5148` (fresh re-run) |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | reused in-session receipt, identical content (9 passed) |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | 0 | **10 pass / 10** | `run_call_02_90Ch1deuySSEjwTxhaqi3181` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` (literal command) | repo root | 0 | `> tsc --noEmit`, no diagnostics | lint receipt |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py tests/test/test_reasoning_policy.py -q` | `services/agent-orchestrator` | 0 | **63 passed, 1 skipped / 64** | reused in-session receipt, identical content |

The F-062-AC-6 pin `DEFAULT_SETTING_KEYS == ()` lives in `tests/test/test_reasoning_policy.py::test_f062_ac6_default_registry_stays_empty_and_bare_app_boots` and ran inside command 7 (green).

## 3. AC → test → verdict

| AC | Oracle(s) | Verdict |
|---|---|---|
| AC-1 install & validate | `test_f067…::test_ac1_dir_import_installs…`, `::test_ac1_zip_import_installs_and_reports_package_facts` | Pass |
| AC-1 consent surface (SEC-4 / MF-4) | `test_f067…::test_ac1_dry_run_consent_masks_secrets_and_publishes_requirements`, `::test_ac1_dry_run_reports_already_installed_and_the_frozen_ready_status`, `::test_ac1_consent_excerpt_samples_head_and_tail`; UI `AC-1 consent renders the masked excerpt, requires_mcp and permissions before Import`, `AC-1 the client sends scope and project_root…` | Pass |
| AC-2 zip-slip | `test_f067…::test_ac2_*` (4) | Pass |
| AC-3 caps | `test_f067…::test_ac3_byte_cap_boundary…`, `::test_ac3_entry_cap_boundary…`, `::test_ac3_zip_lies_about_file_size_and_is_refused_at_cap` | Pass |
| AC-4 checksum | `test_f067…::test_ac4_*` (2) | Pass |
| AC-5 rollback / staging | `test_f067…::test_ac5_duplicate_conflict_rolls_back…`, `test_f068…::test_ac5_staging_and_old_trees_are_swept_when_a_commit_fails` | Pass |
| AC-6 scope, read model, routes | `test_f068…::test_ac6_inventory_reports_project_source…`, `::test_ac6_unregistered_project_root_is_refused`, `::test_ac6_skills_routes_mount_behind_the_token_and_refuse_bad_scopes`, `::test_ac6_router_refuses_traversal_and_ignores_a_body_root` | Pass |
| AC-7 preview / apply | `test_f068…::test_ac7_preview_reports_diff_and_writes_nothing…`, `::test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused`, `::test_ac7_apply_over_http_needs_digest_and_matching_token`; UI `D-7 apply carries the previewed digest and token the router verifies` | Pass |
| AC-8 upgrade rollback | `test_f068…::test_ac8_upgrade_failure_rolls_back_and_keeps_digest` | Pass |
| AC-9 pin | `test_f068…::test_ac9_pin_blocks_upgrade_and_unpin_restores_latest`, `::test_ac9_pin_scope_uses_a_registered_project_id`, `::test_ac9_pin_selected_copy_is_effective_and_not_rejected`; UI `AC-9 the panel can pin and unpin a version and shows the current pin` | Pass |
| AC-10 uninstall / create | `test_f068…::test_ac10_uninstall_project_copy…`, `::test_ac10_uninstall_builtin_refused_without_writing`, `::test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside`, `::test_ac10_install_create_refuses_linked_component_and_writes_nothing_outside`, `::test_ac10_install_through_the_router_refuses_a_linked_component` | Pass |
| AC-11 list determinism | `test_f068…::test_ac11_two_builds_of_the_same_tree_are_byte_identical`, `::test_ac11_unloadable_skill_still_listed_as_rejected_row` | Pass |
| AC-12..AC-16 selection | `test_f069…` (7 tests) | Pass |
| AC-17 trace / determinism | `test_f069…::test_ac17_empty_selection_step_runs_and_traces_every_candidate`, `::test_ac17_two_runs_with_same_context_are_identical`; `test_f068…::test_ac17_selection_route_reads_the_trail_and_each_mutation_audits`, `::test_ac17_selection_trail_is_bounded_and_per_app` | Pass |

Evidence highlights re-confirmed on this revision: fresh-store `PUT /skills/SK-9/pin` → 200 and stored at `project/P-1`; the P-1 pin is invisible to a second registered project P-2 (`pinned=false`) and a ghost id → 403 `project_root_unregistered`; `POST /skills/install` on a `.qa` junction → 422 `symlink_escape` with nothing written outside; uninstall refuses junctions at `.qa`, `.qa/extensions`, `.qa/extensions/project` and `.../skills`; the trail keeps the newest 500 rows and is per-app; dry run masks the API key/password, samples head AND tail, and returns `already_installed` / `ready`.

## 4. Remaining defects (none blocking)

| ID | Severity | Owner | Status |
|---|---|---|---|
| W2-D2 — WO-01 says a lying `file_size` is "refused at cap+1" with `size_exceeded`; `ZipExtFile` truncates so the refusal is `io_error` | Low | solution-designer | Oracle asserts the documented class `{size_exceeded, io_error}`; the security outcome holds (refused, zero bytes, one deny row) |
| W2-D3 — D-7 names `GET /skills/trace` while the router mounts `/skills/selection`; D-2 names `skills.install_max_*` while the catalog ships one `skills.limits` (default 8 MiB vs design 10 MiB) | Low | solution-designer | Documentation ↔ code divergence; the shipped default is stricter |
| G4-O1 — `GET /skills?project_id=<unknown>` can 500 because `_pin_scope` raises outside the list route's `try` | Low | backend-developer | Read from code, not oracled; pin/unpin already answer 403 correctly |

## 5. Residual risk

1. **win32 symlink branch unverifiable**: this host cannot create symlinks (no privilege), so the SEC-2 oracle falls back to `cmd /c mklink /J` junctions — the realistic Windows vector. The `os.symlink` branch needs a Linux CI run.
2. **Boot → audit chain not end-to-end**: a `create_app(connection=…)` app never boots the extension loader, so the audit test injects the same sink object the boot installs; the production wiring is asserted at that seam, not through a full server boot.
3. **dry run over HTTP**: `POST /skills/install {dry_run:true}` has no full HTTP case; consent is covered at the library seam plus the UI contract.
4. **G4-O1** stays untested (Low).

## 6. Acceptance map

`qa/acceptance-map.json` declares every case above. The threat-model criterion **MF-4** (consent surface) is mapped to the two consent oracles and carries `"due_stage": "utility-evidence-auditor"`: its final confirmation is the evidence auditor's at release, while the executing oracles are green here. `ai-kit verify --as-gate --module M-019` on this revision reports `acceptance_oracle: findings 0` (the only blocking finding is the unrelated missing `reviewer/08-review-report.md` for the code-reviewer stage).

## 7. Write boundary

Only QA-owned files were written: the three acceptance test files, `apps/desktop-ui/tests/skills_settings.test.ts`, `qa/acceptance-map.json` and this report. No production code, `app_shell.test.ts`, `docs/intel/**`, `_state.md`, design or BA files were touched.

---

# Grade 5 — `c66b7307b33444689b9eaec38f483e2de071ed83`

Candidate thay đổi trail theo app (create_app → LLMFactory → AgentRuntime), `rolled_back` → 5xx, pin project thiếu project → 403, lỗi pin store phải nổi lên. Base `1f72e5970` đã Pass; mục 1–7 giữ nguyên làm lịch sử.

## 5.1 Lệnh và exit code trên `c66b7307b`

| # | Lệnh | cwd | Exit | Kết quả | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **40 passed / 40** | `run_call_00_ET_rZh0EE8VFrWMTrwtpzE87279` |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | `run_call_01_ET_tymlRtkofhEmvTTmHNsk4804` |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | 0 | **10 pass / 10** | `run_call_01_ET_BDZVWsBGQweHczyyoT6a6504` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` (literal) | repo root | 0 | `> tsc --noEmit`, no diagnostics | lint receipt |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py tests/test/test_reasoning_policy.py -q` | `services/agent-orchestrator` | 0 | **63 passed, 1 skipped / 64** (gồm pin F-062-AC-6 `DEFAULT_SETTING_KEYS == ()`) | `run_call_05_ET_hHVZpryZ79jgXZFGlzs41619` |

## 5.2 Bốn hành vi mới — oracle và kết quả

| Hành vi | Oracle | Kết quả |
|---|---|---|
| Trail theo từng app qua create_app → LLMFactory → AgentRuntime | `test_ac17_two_apps_keep_separate_selection_trails`: hai app, mỗi app dựng runtime từ `app.state.llm_factory.runtime_for(...)`, mỗi runtime chọn một bước; `for_app(app_a)` chỉ có `step-a`, `for_app(app_b)` chỉ có `step-b`, và `GET /skills/selection` của từng app trả đúng bước của mình | **Pass** |
| `rolled_back` không phải 200 | `test_ac10_a_rolled_back_install_is_not_a_200`: (a) lỗi cưỡng bức ở bước swap (`os.replace`) → route trả **422 `io_error`** (refusal đóng), không copy nào còn lại; (b) report `status="rolled_back"` không có mã refusal → route trả **500** với `detail` của giao dịch thất bại | **Pass** |
| Pin project thiếu project không được nới thành global | `test_ac9_project_pin_without_a_project_is_refused`: `PUT /skills/SK-9/pin {"scope":"project"}` không kèm project → **403 `project_root_unregistered`**; store global không có `SK-9` | **Pass** |
| Lỗi pin store không bị đọc thành "không có pin" | `test_ac9_pin_store_fault_surfaces_instead_of_no_pins`: `settings.resolve` ném lỗi cho `skills.pins` → `GET /skills` trả **5xx**, không trả 200 với `pinned=false` | **Pass** |

## 5.3 AC → test → verdict (đầy đủ 17 AC trên `c66b7307b`)

| AC | Oracle chính | Verdict |
|---|---|---|
| AC-1 install/validate/consent | `test_f067…::test_ac1_dir_import_installs…`, `::test_ac1_zip_import_installs…`, `::test_ac1_dry_run_consent…`, `::test_ac1_dry_run_reports_already_installed…`, `::test_ac1_consent_excerpt_samples_head_and_tail`; UI 2 ca consent | Pass |
| AC-2 zip-slip | `test_f067…::test_ac2_*` (4) | Pass |
| AC-3 caps | `test_f067…::test_ac3_byte_cap_boundary…`, `::test_ac3_entry_cap_boundary…`, `::test_ac3_zip_lies_about_file_size…` | Pass |
| AC-4 checksum | `test_f067…::test_ac4_*` (2) | Pass |
| AC-5 rollback/staging | `test_f067…::test_ac5_duplicate_conflict_rolls_back…`, `test_f068…::test_ac5_staging_and_old_trees_are_swept…` | Pass |
| AC-6 scope/read model/routes | `test_f068…::test_ac6_inventory…`, `::test_ac6_unregistered_project_root_is_refused`, `::test_ac6_skills_routes_mount…`, `::test_ac6_router_refuses_traversal…` | Pass |
| AC-7 preview/apply | `test_f068…::test_ac7_preview_reports_diff…`, `::test_ac7_apply_token_bound…`, `::test_ac7_apply_over_http_needs_digest…`; UI apply body | Pass |
| AC-8 upgrade rollback | `test_f068…::test_ac8_upgrade_failure_rolls_back…` | Pass |
| AC-9 pin | `::test_ac9_pin_blocks_upgrade_and_unpin_restores_latest`, `::test_ac9_pin_scope_uses_a_registered_project_id`, `::test_ac9_pin_selected_copy_is_effective_and_not_rejected`, `::test_ac9_project_pin_without_a_project_is_refused`, `::test_ac9_pin_store_fault_surfaces_instead_of_no_pins`; UI pin control | Pass |
| AC-10 uninstall/create/rollback | `::test_ac10_uninstall_project_copy…`, `::test_ac10_uninstall_builtin_refused…`, `::test_ac10_uninstall_refuses_linked_skills_dir…`, `::test_ac10_install_create_refuses_linked_component…`, `::test_ac10_install_through_the_router_refuses…`, `::test_ac10_a_rolled_back_install_is_not_a_200` | Pass |
| AC-11 list determinism | `test_f068…::test_ac11_*` (2) | Pass |
| AC-12..AC-16 selection | `test_f069…` (7) | Pass |
| AC-17 trace/determinism | `test_f069…::test_ac17_*` (2), `test_f068…::test_ac17_selection_route_reads_the_trail…`, `::test_ac17_selection_trail_is_bounded_and_per_app`, `::test_ac17_two_apps_keep_separate_selection_trails` | Pass |

## 5.4 Defect còn lại (không chặn)

| ID | Mức | Owner | Trạng thái |
|---|---|---|---|
| W2-D2 — câu chữ WO-01 "refused at cap+1" vs `io_error` thực tế | Low | solution-designer | Oracle chốt lớp `{size_exceeded, io_error}`; an toàn giữ nguyên |
| W2-D3 — D-7 `/skills/trace` vs `/skills/selection`; D-2 `skills.install_max_*` vs `skills.limits` | Low | solution-designer | Lệch tài liệu ↔ code |
| G4-O1 — `GET /skills?project_id=<id lạ>` có thể 500 vì `_pin_scope` ném ngoài `try` của route list | Low | backend-developer | Chưa oracled; pin/unpin trả 403 đúng |

## 5.5 Rủi ro còn lại

1. **Win32 không tạo được symlink** → nhánh symlink của SEC-2 chưa kiểm chứng; oracle dùng junction (`mklink /J`), cần CI Linux cho nhánh `os.symlink`.
2. **Boot → audit chưa end-to-end**: app dựng bằng `create_app(connection=…)` không boot extension loader; test bơm đúng sink mà boot dùng.
3. **`POST /skills/install {dry_run:true}`** chưa có ca HTTP đầy đủ.
4. **G4-O1** chưa có oracle.
5. Oracle `rolled_back` dùng hai lớp: lỗi swap thật (ra `io_error` 422) và report `rolled_back` cưỡng bức để kiểm mapping 500 — nhánh sản xuất `rolled_back` từ một lần rollback hỏng chưa tái hiện được trong môi trường này.

## 5.6 Kết luận

Mọi AC-1..AC-17 xanh trên `c66b7307b`; bốn hành vi candidate thay đổi đều có oracle thực thi và xanh: 40 + 9 pytest, 10 UI, ruff, check_layers, typecheck, 63 regression. **Pass** ở mức QA wave 2.

---

# Grade 7 — `5c5b1374287e9e2fcb5b7d35b2d54e7025975ac1`

Candidate siết AC-9: `_governing_pins` hợp nhất pin của project và workspace cho **cả preview và apply**, `apply_upgrade(..., pins=)` từ chối `pinned` sau staging và trước kiểm digest/token/swap; reason của preview chuyển sang `pinned`. Security và code review đã Pass trên HEAD này.

## 7.1 Lệnh và exit code trên `5c5b13742`

| # | Lệnh | cwd | Exit | Kết quả | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **40 passed / 40** | `run_call_00_ET_f01Dbc9J61lsoScOlP3h4848` |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | `run_call_00_pFke0TzqLA3Cr8XQRt094123` |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | 0 | **10 pass / 10** | `run_call_01_0LQoucOes4ricxEnyUn77368` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` (literal) | repo root | 0 | `> tsc --noEmit`, no diagnostics | lint receipt |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py tests/test/test_reasoning_policy.py -q` | `services/agent-orchestrator` | 0 | **63 passed, 1 skipped / 64** (gồm pin F-062-AC-6 `DEFAULT_SETTING_KEYS == ()`) | `run_call_05_nXcX4SahW2PLeaN5xP1A9464` |

## 7.2 Chuỗi AC-9 qua router (test đã mở rộng)

`test_ac9_pin_blocks_upgrade_and_unpin_restores_latest` nay chạy thêm chuỗi HTTP trên một app có project `P-1` đã đăng ký, cài SK-9 1.2.0:

1. `POST /skills/SK-9/upgrade/preview` (1.4.0, chưa pin) → **200**, nhận `apply_token` + `source_sha256`.
2. `PUT /skills/SK-9/pin {"version":"1.2.0","project_id":"P-1"}` → **200**.
3. `POST …/upgrade/preview` lại → **422 `pinned`**.
4. `POST …/upgrade/apply` với token/digest đã preview → **422 `pinned`**, digest đã cài **không đổi**, cây file không đổi (không copy, không staging).
5. `DELETE /skills/SK-9/pin` → **200**.
6. `POST …/upgrade/preview` → **200**; `POST …/upgrade/apply` → **200**; `GET /skills` báo version **1.4.0**.

Phần library của cùng test vẫn giữ các khẳng định cũ (pin 1.2.0 giữ hiệu lực, bản 1.3.0 bị báo `pinned`, unpin trả 1.3.0). Docstring đầu file đã ghi `pins=None` trên cả `preview_upgrade` và `apply_upgrade`, kèm câu "a pinned `skill_id` refuses with reason `pinned` after staging and before the digest/token check and the swap".

## 7.3 AC → test → verdict (đầy đủ 17 AC trên `5c5b13742`)

| AC | Oracle chính | Verdict |
|---|---|---|
| AC-1 install/validate/consent | `test_f067…::test_ac1_*` (5) + UI 2 ca consent | Pass |
| AC-2 zip-slip | `test_f067…::test_ac2_*` (4) | Pass |
| AC-3 caps | `test_f067…::test_ac3_byte_cap_boundary…`, `::test_ac3_entry_cap_boundary…`, `::test_ac3_zip_lies_about_file_size…` | Pass |
| AC-4 checksum | `test_f067…::test_ac4_*` (2) | Pass |
| AC-5 rollback/staging | `test_f067…::test_ac5_duplicate_conflict_rolls_back…`, `test_f068…::test_ac5_staging_and_old_trees_are_swept…` | Pass |
| AC-6 scope/read model/routes | `test_f068…::test_ac6_inventory…`, `::test_ac6_unregistered_project_root_is_refused`, `::test_ac6_skills_routes_mount…`, `::test_ac6_router_refuses_traversal…` | Pass |
| AC-7 preview/apply | `test_f068…::test_ac7_preview_reports_diff…`, `::test_ac7_apply_token_bound…`, `::test_ac7_apply_over_http_needs_digest…`; UI apply body | Pass |
| AC-8 upgrade rollback | `test_f068…::test_ac8_upgrade_failure_rolls_back…` | Pass |
| AC-9 pin | `::test_ac9_pin_blocks_upgrade_and_unpin_restores_latest` (**nay gồm chuỗi preview/apply 422 `pinned` → unpin → 200**), `::test_ac9_pin_scope_uses_a_registered_project_id`, `::test_ac9_pin_selected_copy_is_effective_and_not_rejected`, `::test_ac9_project_pin_without_a_project_is_refused`, `::test_ac9_pin_store_fault_surfaces_instead_of_no_pins`; UI pin control | Pass |
| AC-10 uninstall/create/rollback | `::test_ac10_uninstall_project_copy…`, `::test_ac10_uninstall_builtin_refused…`, `::test_ac10_uninstall_refuses_linked_skills_dir…`, `::test_ac10_install_create_refuses_linked_component…`, `::test_ac10_install_through_the_router_refuses…`, `::test_ac10_a_rolled_back_install_is_not_a_200` | Pass |
| AC-11 list determinism | `test_f068…::test_ac11_*` (2) | Pass |
| AC-12..AC-16 selection | `test_f069…` (7) | Pass |
| AC-17 trace/determinism | `test_f069…::test_ac17_*` (2), `test_f068…::test_ac17_selection_route_reads_the_trail…`, `::test_ac17_selection_trail_is_bounded_and_per_app`, `::test_ac17_two_apps_keep_separate_selection_trails` | Pass |

## 7.4 Defect còn lại (không chặn)

| ID | Mức | Owner | Trạng thái |
|---|---|---|---|
| W2-D2 — câu chữ WO-01 "refused at cap+1" vs `io_error` thực tế | Low | solution-designer | Oracle chốt lớp `{size_exceeded, io_error}`; an toàn giữ nguyên |
| W2-D3 — D-7 `/skills/trace` vs `/skills/selection`; D-2 `skills.install_max_*` vs `skills.limits` | Low | solution-designer | Lệch tài liệu ↔ code |
| G4-O1 — `GET /skills?project_id=<id lạ>` có thể 500 vì `_pin_scope` ném ngoài `try` | Low | backend-developer | Chưa oracled; pin/unpin đã trả 403 đúng |

## 7.5 Rủi ro còn lại

1. **Win32 không tạo được symlink** → nhánh symlink của SEC-2 chưa kiểm chứng; oracle dùng junction (`mklink /J`), cần CI Linux.
2. **Boot → audit chưa end-to-end**: app `create_app(connection=…)` không boot extension loader; test bơm đúng sink mà boot dùng.
3. **`POST /skills/install {dry_run:true}`** chưa có ca HTTP đầy đủ.
4. **G4-O1** chưa có oracle.
5. Oracle `rolled_back` vẫn dùng hai lớp (lỗi swap thật → `io_error` 422; report `rolled_back` cưỡng bức → 500); nhánh rollback hỏng trong sản xuất chưa tái hiện được.

## 7.6 Kết luận

Mọi AC-1..AC-17 xanh trên `5c5b13742`, gồm chuỗi AC-9 mới (pin → preview 422 `pinned` → apply 422 `pinned` cây không đổi → unpin → preview 200 → apply 200). Battery: 40 + 9 pytest, 10 UI, ruff, check_layers, typecheck, 63 regression — tất cả exit 0. **Pass** ở mức QA wave 2. Hai dòng `MF-4` với `due_stage: utility-evidence-auditor` được giữ nguyên trong `qa/acceptance-map.json`.
