# M-019 — Wave-1 acceptance oracle (QA report)

**Phạm vi:** oracle thực thi cho 17 tiêu chí Must của F-067/F-068/F-069 (AC-1..AC-17), viết **trước khi**
implementation tồn tại, cùng map tiêu chí → test máy đọc được. Nguồn: `ba/00-lean-spec.md` (acceptance
index) + ba feature brief (AC text, entities, business rules, "Kịch bản kiểm thử bắt buộc").
**Chủ sở hữu:** qa-engineer wave 1 — `qa/acceptance-map.json`, báo cáo này và bốn tệp oracle dưới đây.
Wave-2 đọc map + báo cáo này; nó không sửa oracle, chỉ chạy và phân loại đỏ.

Trạng thái hôm nay: **đỏ đúng lý do** — bốn tệp đỏ vì thiếu seam (`app.skills.*`, `SkillRegistry.select`,
`RunContext`, `src/components/skills/**`), không phải vì lỗi cú pháp hay fixture sai. Ngoại lệ có chủ đích:
`test_ac13_shipped_prepare_still_refuses_before_the_llm` **xanh ngay hôm nay** vì nó ghim hành vi F-049 đã
ship và F-069 không được đổi (AC-13 "hành vi hiện có của F-049 không đổi").

## 1. Tệp oracle (đường dẫn cố định theo work order)

| # | Tệp | Ca | AC |
|---|---|---|---|
| 1 | `services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py` | 11 | AC-1..AC-5 |
| 2 | `services/agent-orchestrator/tests/test/acceptance/test_f068_skill_scope_version.py` | 8 | AC-6..AC-11 |
| 3 | `services/agent-orchestrator/tests/test/acceptance/test_f069_skill_selection_runtime.py` | 9 | AC-12..AC-17 |
| 4 | `apps/desktop-ui/tests/skills_settings.test.ts` | 6 | AC-1..AC-4, AC-6, AC-9, AC-11..AC-15 (nửa UI) |

34 ca khác tên; map có **39 cặp** (một ca phục vụ nhiều AC ở nửa UI). Không ca nào dùng `xfail`, `skip`
có điều kiện hay mock hành vi đang được kiểm: mọi assert đọc qua seam công khai (loader F-049, registry
F-049, `AgentRuntime` + `ScriptedLLM`, mã nguồn `.tsx`) rồi đối chiếu trạng thái trên đĩa.

## 2. Hợp đồng seam mà oracle ràng buộc

Design `00-design-plan.md` chạy **song song** với wave này (không có bản design để đọc lúc viết oracle). Để
test và design không lệch tên, hợp đồng dưới đây đã gửi cho solution-designer ngay khi chốt
(`msg_2643339d7001esheFDQGdyepJr`, thread tới lead của design). Tên lấy từ entity của brief ở mọi chỗ
brief đã đặt tên; chỉ tên hàm/module là do oracle chọn.

**F-067 — `app/skills/install.py`**
`install_package(source, *, scope, root, project_root=None, expected_sha256=None, limits=None, audit=None) -> InstallReport`;
`InstallLimits(max_bytes=10485760, max_entries=2000)`; `InstallReport{status ∈ installed·already_installed·rolled_back·refused,
reason_code, skill_id, version, sha256, size_bytes, entry_count, installed_path, offending_entry}`;
reason code đóng: `path_escape`, `symlink_escape`, `size_exceeded`, `manifest_missing`, `schema_invalid`,
`checksum_mismatch`, `duplicate_conflict`, `io_error`. `audit` nhận writer cùng shape F-051
`append(event, level, kind, plugin_id, target, decision, ...)`.

**F-068 — `app/skills/manage.py`**
`list_skills(root, *, project_root=None, pins=None) -> SkillListReadModel{skills, rejected, digest}` với
`SkillView{skill_id, version, effective_level, source_path, sha256, size_bytes, pinned, shadowed_sources[{level, path, sha256, version}]}`;
`preview_upgrade(source, *, scope, root, project_root=None, pins=None) -> UpgradeDiff{skill_id, from_version,
to_version, files[{rel_path, change, sha_before, sha_after}], manifest_changes[{field, before, after}]}`;
`apply_upgrade(diff, *, scope, root, project_root=None, audit=None)`; `uninstall_skill(skill_id, *, scope,
root, project_root=None, audit=None) -> UninstallReport{revealed_level}`; `pin_skill(skill_id, version, *,
settings, scope, scope_id)` / `unpin_skill(skill_id, *, settings, scope, scope_id)` ghi setting `skills.pins`.

**F-069 — mở rộng `app/extensions/skills/registry.py`**
`RunContext(intent='', step='', tags=())`; `SkillRegistry.select(skill_ids, *, context=None, mcp_states=None,
charge=0, remaining_budget=...) -> SelectionOutcome` với `selected[{skill_id, charge}]`,
`rejected[{skill_id, reason_code, detail}]`, `charge`, `budget`, `remaining_budget`; reason code đóng:
`when_not_matched`, `mcp_not_healthy`, `budget_exceeded`, `unknown_skill`; `prepare(...)` giữ nguyên hành vi
ném; `AgentRuntime.run_step(..., skills=(), context=None)` ghi một `StepSelectionTrace{step_key, selected,
rejected, tokens_charged}` mỗi bước vào `runtime.selection_traces`.

**UI** — `apps/desktop-ui/src/components/skills/skillsSettings.ts` (thuần, không JSX):
`skillRows(payload) -> [{id, version, effectiveLevel, effectiveLabel, sourcePath, pinned, pinLabel, shadowed,
shadowedLabel, upgradeDisabled}]`, `rejectedRows(payload) -> [{path, reasonLabel}]`,
`rejectionLabel(code) -> string`, `installRefusalText(report) -> string`; component `SkillsSection.tsx`
render qua model đó.

Oracle chấp nhận **hai kênh lỗi** cho thao tác ghi (report `status=refused` hoặc exception mang
`reason_code`) bằng helper `_outcome`/`_reason`, vì brief không chốt kênh — đó là lựa chọn của design, không
phải của oracle. Ở seam runtime, `_step_trace` chấp nhận **một trong hai** điểm vào
(`AgentRuntime.run_step(skills=, context=)` hoặc `hooks.before_step(context=)` trả về trace) và chỉ đỏ khi
**cả hai** đều thiếu.

## 3. Map tiêu chí → test (39 cặp, 17/17 AC)

Máy đọc: `qa/acceptance-map.json`. Trạng thái: **R** = đỏ hôm nay vì thiếu seam (đúng kỳ vọng);
**G** = xanh hôm nay (ghim hành vi shipped).

| AC | Test | Trạng thái |
|---|---|---|
| AC-1 import thư mục, báo cáo đủ trường, lần load sau thấy `effective_level=project`; zip cùng kết quả; UI nối mục Kỹ năng | `test_ac1_dir_import_installs_and_next_load_has_effective_level_project`, `test_ac1_zip_import_installs_and_reports_package_facts`, UI `AC-1 the settings surface wires ...` | R |
| AC-2 zip-slip `../`, entry tuyệt đối, entry symlink bị từ chối; 0 byte ngoài đích; đúng một audit row deny | `test_ac2_zip_slip_entry_refused_and_no_file_escapes`, `test_ac2_absolute_entry_refused`, `test_ac2_symlink_entry_refused`, `test_ac2_refusal_writes_one_deny_audit_row_and_loads_nothing` + UI `AC-2 to AC-4 ...` | R |
| AC-3 trần byte và trần entry, biên `>` (bằng trần nhận, +1 từ chối), cây đích không đổi | `test_ac3_byte_cap_boundary_equal_accepted_over_refused`, `test_ac3_entry_cap_boundary_equal_accepted_over_refused` + UI `AC-2 to AC-4 ...` | R |
| AC-4 checksum khớp/lệch 1 ký tự; không khai thì `sha256` tính được là bản ghi; import lại cùng nội dung = `already_installed`, không thêm row allow | `test_ac4_declared_checksum_matches_installs_or_mismatch_refused`, `test_ac4_no_declared_checksum_returns_sha256_and_reimport_is_already_installed` + UI `AC-2 to AC-4 ...` | R |
| AC-5 xung đột cùng cấp ⇒ `duplicate_conflict`, `digest` trước = sau, staging dọn, một row deny | `test_ac5_duplicate_conflict_rolls_back_with_equal_digest` | R |
| AC-6 một dòng SK-9, `effective_level=project`, `source_path`/`sha256` bản project, `shadowed_sources` = bản workspace; khớp `LoadReport.overrides` | `test_ac6_inventory_reports_project_source_and_shadowed_workspace_copy` + UI `AC-6 the skills list row ...` | R |
| AC-7 diff trước khi ghi (added/removed/changed + `token_budget` trong `manifest_changes`), chỉ ghi sau confirm | `test_ac7_preview_reports_diff_and_writes_nothing_until_applied` | R |
| AC-8 upgrade lỗi giữa đường ⇒ rollback, `digest` trước = sau, một row deny | `test_ac8_upgrade_failure_rolls_back_and_keeps_digest` | R |
| AC-9 pin ghi `skills.pins`, pin giữ bản 1.2 hiệu lực và báo bản 1.3 là `pinned`; unpin trả về bản mới nhất; UI khoá nút upgrade | `test_ac9_pin_blocks_upgrade_and_unpin_restores_latest` + UI `AC-9 a pinned skill cannot be upgraded ...` | R |
| AC-10 gỡ bản project lộ bản workspace (`revealed_level`), đúng một row `uninstall`; gỡ `builtin` ⇒ `builtin_read_only`, không ghi | `test_ac10_uninstall_project_copy_reveals_workspace_version`, `test_ac10_uninstall_builtin_refused_without_writing` | R |
| AC-11 hai lần dựng cùng cây giống nhau từng byte, thứ tự theo `skill_id`, đủ 6 trường; skill không nạp được vẫn có dòng `rejected` với reason của loader; UI hiện dòng rejected | `test_ac11_two_builds_of_the_same_tree_are_byte_identical`, `test_ac11_unloadable_skill_still_listed_as_rejected_row` + UI `AC-11 an unloadable skill ...` | R |
| AC-12 `when` không khớp ⇒ bỏ `when_not_matched`, detail nêu tên điều kiện; không khai `when` ⇒ eligible | `test_ac12_when_mismatch_skips_skill_and_missing_when_is_eligible` + UI `AC-12 to AC-15 ...` | R |
| AC-13 `requires.mcp` không healthy ⇒ bỏ `mcp_not_healthy`, detail nêu tên server, không tính token; `prepare` F-049 vẫn ném trước khi gọi model (0 token) | `test_ac13_unavailable_requires_mcp_is_rejected_with_server_name_and_no_charge`, `test_ac13_shipped_prepare_still_refuses_before_the_llm` + UI `AC-12 to AC-15 ...` | R, **G** (ca thứ hai) |
| AC-14 biên `charge <= budget` chọn; `charge = budget` chọn; `charge = budget + 1` bỏ `budget_exceeded` | `test_ac14_token_budget_boundary_equal_selected_over_rejected` + UI `AC-12 to AC-15 ...` | R |
| AC-15 bảng quyết định 4 ứng viên: mỗi skill bị loại đúng một lý do thuộc tập đóng, detail khác rỗng; id lạ ⇒ `unknown_skill`, không ném | `test_ac15_decision_table_gives_every_skill_a_closed_reason`, `test_ac15_unknown_skill_is_reported_not_raised` + UI `AC-12 to AC-15 ...` | R |
| AC-16 vi phạm nhiều điều kiện ⇒ lý do đầu tiên theo `when → requires.mcp → token_budget` | `test_ac16_when_wins_over_mcp_and_budget_when_several_violated` | R |
| AC-17 bước `selected=[]` vẫn chạy (model được gọi), trace đủ `step_key`/`rejected`/`tokens_charged=0`; hai lần cùng ngữ cảnh giống nhau | `test_ac17_empty_selection_step_runs_and_traces_every_candidate`, `test_ac17_two_runs_with_same_context_are_identical` | R |

## 4. Bằng chứng đã chạy (mỗi tệp một lần, hôm nay)

| # | Lệnh (cwd) | Kết quả |
|---|---|---|
| 1 | `pytest tests/test/acceptance/test_f067_skill_package_install.py -q` — `services/agent-orchestrator` | **exit 1** · 11 failed / 11 collected · mọi ca `missing implementation seam app.skills.install (No module named 'app.skills')` · receipt `run_call_00_52KuIQbL5kD8n7qV2Lxg7235` (lượt chạy sau khi bỏ import thừa) |
| 2 | `pytest tests/test/acceptance/test_f068_skill_scope_version.py -q` — `services/agent-orchestrator` | **exit 1** · 8 failed / 8 collected · `app.skills.manage` (6 ca) và `app.skills.install` (2 ca dựng fixture qua install) · receipt `run_call_01_gVbAHjSmQP2kC7HRxTl99163` (sau khi siết assert AC-6/AC-7) |
| 3 | `pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` — `services/agent-orchestrator` | **exit 1** · 8 failed, **1 passed** / 9 collected · đỏ: `SkillRegistry.select(...)` (7) và `RunContext` (1); xanh: `test_ac13_shipped_prepare_still_refuses_before_the_llm` (ghim F-049) · receipt `run_call_02_z7xVuTkRxLmbNIYGJI0S8322` |
| 4 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` — repo root | **exit 1** · 6 failed / 6 total · 5 ca thiếu `apps/desktop-ui/src/components/skills/skillsSettings.ts`, 1 ca thiếu `SkillsSection.tsx` · receipt `run_call_02_Xg2FYeKuZTS90mmJVNJ88000` |
| 5 | `ruff check tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py tests/test/acceptance/test_f069_skill_selection_runtime.py` — `services/agent-orchestrator` | **exit 0** · All checks passed |

Không lệnh nào bị tính là "xanh": `n pass` = 0 ở cả bốn lượt, trừ 1 ca ghim hành vi shipped ở lượt 3.
Không ca nào đỏ vì `ImportError` lúc collect (mọi import seam nằm trong helper `importlib` + `pytest.fail`),
nên 34 tên trong map đều tồn tại và được gate `acceptance_oracle` nhìn thấy.

## 5. Cách từng AC bị phản chứng (không chỉ "đường vui")

- **Hai oracle cho mỗi tuyên bố ghi:** AC-1/3/4 so `InstallReport` với phép đo độc lập trên đĩa
  (`size_bytes` = tổng byte giải nén, `entry_count` = số file, `sha256` 64 hex) **và** đọc lại bằng
  `load_extensions`; AC-5/8 so `LoadReport.digest` trước/sau **và** so ảnh cây tệp (`_tree_text`).
- **Biên thay vì giá trị giữa:** AC-3 dùng đúng giá trị trần và trần − 1 theo số đo của chính sản phẩm
  (đối chiếu chéo với phép đo độc lập để không tự chứng minh); AC-14 dùng 499/500/501 trên budget 500.
- **Âm bắt buộc theo brief:** zip-slip, entry tuyệt đối (`C:/`), entry symlink (mode `S_IFLNK` trong zip —
  kiểm được trên Windows mà không cần quyền tạo symlink), checksum lệch 1 ký tự, diff bị sửa để trỏ
  `../../escape.md` (diff là dữ liệu không tin cậy khi áp dụng), uninstall `builtin`.
- **Bảng quyết định AC-15/AC-16** thay vì vài ca lẻ: 4 ứng viên đồng thời (chọn được / mcp hỏng / `when`
  lệch / budget vượt) và ca chồng vi phạm để chứng minh thứ tự `when → mcp → budget`.
- **Bất biến thay vì giá trị kỳ vọng** khi không biết trước: `digest` trước = sau, hai lần dựng giống nhau
  từng byte, hai lần `select` cùng ngữ cảnh giống nhau, không tệp nào xuất hiện ngoài đích.
- **Không gọi model thật:** runtime dùng `ScriptedLLM` sẵn có; AC-13 khẳng định `llm.calls == []` và
  `tokens_used == 0` khi gate từ chối.

## 6. Giả định (ghi để design/dev lật nếu sai)

1. **`sha256` của package** chưa được brief định nghĩa canonical hoá, nên oracle không tự bịa công thức:
   nó lấy digest do sản phẩm báo ở lần cài tham chiếu, kiểm 64 hex, rồi dùng chính giá trị đó cho ca
   "khớp" và lật 1 ký tự cho ca "lệch". Design/dev có thể chốt canonical hoá; oracle vẫn đúng.
2. **Trần mặc định** 10 MiB / 2000 entry (OD-2) do BA nêu; oracle không khoá mặc định, chỉ khoá **ngữ
   nghĩa biên** qua `InstallLimits` truyền tường minh.
3. **`when → requires.mcp → token_budget`** (OD-3, BA nêu) là thứ tự oracle kiểm ở AC-16; nếu design chốt
   thứ tự khác thì AC-16 phải sửa theo quyết định, không phải oracle tự nới.
4. **`when_not_matched` là skip thường, không phải bước hỏng:** AC-17 yêu cầu bước có `selected=[]` vẫn
   chạy, còn AC-13 giữ nguyên F-049 (từ chối trước khi gọi model). Oracle tách đúng hai điều đó: AC-13 kiểm
   ở gate + `prepare` shipped, AC-17 kiểm ở runtime với ứng viên bị loại bởi `when`. Nếu design chọn cho
   `mcp_not_healthy`/`budget_exceeded` cũng chỉ là skip thì AC-17 mở rộng được mà không mâu thuẫn.
5. **`skills.pins`** được kiểm qua một settings double tối thiểu (`resolve`/`put`/`delete`) vì store M-015
   đã có oracle riêng; oracle chỉ khẳng định **khoá** `skills.pins` và nội dung `{skill_id: version}`,
   không khẳng định lại ladder của M-015.
6. **Scope cài** là `workspace|project` (BA nêu); `builtin` chỉ đọc (AC-10).

## 7. Khoảng trống & bàn giao wave 2

1. **Route HTTP chưa chốt (OD-5).** Oracle ràng buộc seam Python/TS, không ràng buộc đường dẫn REST; ca UI
   chấp nhận `/skills/install` **hoặc** `/extensions/skills`. Nếu design chốt route khác, cập nhật regex
   trong `apps/desktop-ui/tests/skills_settings.test.ts` (một dòng) — không đổi ngữ nghĩa AC.
2. **Design chạy song song.** Nếu `00-design-plan.md` đặt tên seam khác §2, đối chiếu trước khi dev bắt đầu;
   lệch tên là chỉnh oracle theo design (QA sở hữu), không phải dev tự đổi tên test.
3. **Bằng chứng render** (ảnh viewport/theme cho mục Settings > Kỹ năng) chưa thuộc wave này: wave 1 chỉ
   khoá source-contract như `app_shell.test.ts`. Ảnh chụp có `sidecar` thuộc wave nghiệm thu/release.
4. **Ghim pin ở runtime:** AC-9 kiểm qua read model (`list_skills(..., pins=...)`). Việc registry/`prepare`
   lọc theo pin lúc agent chạy là quyết định của design (brief chỉ nói "pin thắng mọi lần nạp"); nếu design
   đưa pin vào đường nạp runtime, wave 2 thêm ca ở `test_f068` — oracle hiện tại không mâu thuẫn.
5. **Không kiểm `typecheck`/`lint` của tệp node:** `apps/desktop-ui/tsconfig.json` chỉ `include: ["src"]`,
   nên tệp test nằm ngoài typecheck (giống các test hiện có); runner của nó là `node --test`.

## 8. Design chạy song song — lệch hợp đồng đã phát hiện (chuyển solution-designer)

`design/00-design-plan.md` được ghi **sau** khi oracle chốt (design và wave này chạy song song). Đọc lại
cho thấy bốn lệch cần chốt **trước** khi dev wave-1 bắt đầu; đã gửi designer (`msg_2643d43d400111ZJZSpPACbtEa`,
nối tiếp `msg_2643339d7001esheFDQGdyepJr`). Oracle không tự đổi theo design ở các mục này vì mục (1) là
điều kiện nghiệm thu đã đóng băng.

| # | Design nói | Oracle/AC nói | Ai quyết |
|---|---|---|---|
| 1 | reason code `zip_slip·absolute_path·symlink_entry·too_many_entries·too_large` (§Seams, `InstallError`) | AC-2: `path_escape`/`symlink_escape`; AC-3: `size_exceeded` cho **cả** trần byte và trần entry | solution-designer sửa design, hoặc business-analyst duyệt đổi AC — design không tự đổi tập đóng của AC |
| 2 | `app/skills/loader.py::install_package(..., checksum, replace) -> InstallRecord`, `selection.py::select_skills`, `manage.effective_skills`, `SelectionTrail` | `app/skills/install.py::install_package(..., expected_sha256, limits) -> InstallReport`, `SkillRegistry.select`, `runtime.selection_traces` | designer chốt một bộ tên; QA re-point oracle một lượt (QA sở hữu 4 tệp) |
| 3 | Bảng "Acceptance mapping" trỏ `test_f067…::ac1_install_project_and_workspace`, `ac2_caps_and_hostile_entries`, `ac3_content_not_executed`… | Tên thật nằm ở `qa/acceptance-map.json` (39 cặp); `ac3_content_not_executed` không phải yêu cầu của AC-3 (AC-3 là biên trần) | designer cập nhật bảng theo map |
| 4 | WO-M019-04/VERIFY chạy `-k "not route"`, kỳ vọng có ca route | Oracle chưa có ca HTTP vì OD-5 còn mở lúc viết | designer xác nhận giữ `/skills` router ⇒ QA thêm nửa route |

Ghi nhận thêm: gate của module lúc này đang ở stage `engineering-solution-designer` và trả
`would_pass: false` với đúng một finding `brief_contract_resolution` trên dòng D-3 của design plan
(claim hành vi hiện có về `_level_dirs` thiếu anchor `path.ext:NNN`). Finding đó thuộc designer, không
thuộc wave này; vì gate đang chấm stage design nên các gate `acceptance_oracle`,
`no_tautological_acceptance`, `report_counts_match_map` **chưa** chạy trên map này — lượt ghi Pass của
QA/VERIFY sẽ là lần đầu chúng chấm.

## 9. Ranh giới ghi tệp

Chỉ ghi: bốn tệp oracle ở §1, `qa/acceptance-map.json`, báo cáo này. Không sửa
`services/agent-orchestrator/app/**`, `apps/desktop-ui/src/**`, `apps/desktop-ui/tests/app_shell.test.ts`,
`docs/intel/**`, `docs/adr/**`, `docs/modules/M-019-skill-packages/_state.md`, `design/**`, `ba/**`,
feature brief.
