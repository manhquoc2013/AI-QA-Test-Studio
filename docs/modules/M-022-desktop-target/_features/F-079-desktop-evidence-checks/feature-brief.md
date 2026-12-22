---
id: F-079
name: Desktop Evidence & Checks
slug: desktop-evidence-checks
module-id: M-022
status: proposed
classification: local
priority: medium
created: 2026-12-19T03:04:31Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/app/campaigns/service.py
  - services/agent-orchestrator/app/targets/mobile_evidence.py
  - services/agent-orchestrator/tests/test/test_target_desktop_evidence.py
---
# Feature: Desktop Evidence & Checks

## Description

Bổ sung evidence profile cho case kiểm thử trên target desktop: hằng mới `DESKTOP_TARGET_KINDS = ("screenshot", "log", "ui_tree")` trong `app/evidence/store.py` (đặt cạnh `MOBILE_TARGET_KINDS`, không đổi `MOBILE_TARGET_KINDS`/`V2_KINDS`/`PROCESS_EVIDENCE_KINDS`), được `_evidence_profile` của `app/campaigns/service.py` trả về khi row `target_bindings` của `case_id` có `target_kind = 'desktop'`; case mobile (`android`/`ios`) vẫn nhận `MOBILE_TARGET_KINDS`, case process (`command` trong payload) giữ `PROCESS_EVIDENCE_KINDS`, còn lại giữ `V2_KINDS`. Cơ chế verify bundle sha256 hiện có (`verify_bundle`/`verify_bundle_dir`) áp cho `DESKTOP_TARGET_KINDS`: đủ ba kind và hash khớp mới `complete`, thiếu `ui_tree` hoặc hash lệch → `incomplete` và case desktop không bao giờ được ghi `PASS`. Feature dùng lại module machine check thuần Python hiện có `app/targets/mobile_evidence.py` (`evaluate_machine_checks`) trong `CampaignService.record_case_result` cho check `role_state` (và các check `ui_contains`/`ui_not_contains`/`app_running` đã có) trên envelope `ui_tree.json` của snapshot desktop; bất kỳ check nào `passed=false` đều override verdict thành `FAIL` dù exit code 0. Thêm ràng buộc vận hành: raw snapshot/cây a11y không bao giờ được ghi vào app log (log chỉ chứa metadata an toàn như `snapshot_id`, số node, cờ, mã lỗi); secret được `SecretMasker`/`assert_clean_text` xử lý trước khi lưu evidence/trả LLM.

## Business Intent

Cho phép case desktop có bộ evidence đúng nghiệp vụ (ảnh chụp, log, cây UI) thay vì đòi evidence v2 của web, đồng thời biến yêu cầu UI thành phán quyết máy kiểm chứng được (`role_state` không phụ thuộc exit code 0 hay đánh giá LLM) và bảo đảm log vận hành không rò rỉ nội dung cây a11y/secret. Cách làm này giữ nguyên hành vi web/process/mobile hiện có của M-013 và M-021 (không đổi `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS`, không migration mới, không vision, không thêm dependency runtime).

## Flow Summary

Main: case desktop có row `target_bindings` (`target_kind='desktop'`) → `_evidence_profile(conn, case_id)` đọc `target_kind` và trả `DESKTOP_TARGET_KINDS` → evidence bundle gồm `screenshot`, `log`, `ui_tree` (`ui_tree.json` = envelope `target-snapshot/1`) ghi dưới evidence root qua `EvidenceStore` + manifest sha256/size → `verify_bundle`/`verify_bundle_dir` đối chiếu đủ ba kind và hash để đánh dấu `complete`/`incomplete` → sau khi chạy case, `CampaignService.record_case_result` gọi `evaluate_machine_checks` với spec từ payload test case khoá `machine_checks`: `role_state` khớp node theo `role`+`name` và kiểm `state` ∈ `present`/`absent`/`enabled` trên `ui_tree.json`; mọi check đạt + exit 0 → giữ verdict, mọi check fail → verdict `FAIL`, kết quả lưu `execution_runs.check_results_json`. Alternate: case mobile (`android`/`ios`) vẫn trả `MOBILE_TARGET_KINDS`; case process → `PROCESS_EVIDENCE_KINDS`; case web/mặc định → `V2_KINDS`; case không cấu hình `machine_checks` → `check_results` là `None`, verdict giữ đường hiện có. Error: thiếu `ui_tree` hoặc sha256 không khớp → `incomplete`, verdict không thể là `PASS`; `role_state` sai (kể cả `state="absent"` khi node còn hiện diện)/không có node khớp → `FAIL` dù exit code 0; DB pre-v7 thiếu bảng `target_bindings` → coi như không có row, trả `V2_KINDS` không crash; log chứa secret được `SecretMasker` mask theo placeholder `[REDACTED_*]` trước khi ghi + `assert_clean_text` xác nhận sạch; app log không bao giờ chứa raw snapshot/cây a11y (chỉ metadata `snapshot_id`/số node/cờ/mã lỗi).

## Acceptance Criteria

- AC-8 (Must): Given `app/evidence/store.py` sau khi thêm hằng, when kiểm hằng số, then `DESKTOP_TARGET_KINDS == ("screenshot", "log", "ui_tree")` tồn tại cạnh `MOBILE_TARGET_KINDS`, đồng thời `MOBILE_TARGET_KINDS == ("screenshot", "log", "ui_tree")`, `V2_KINDS == ("screenshot", "trace", "video", "log")`, `PROCESS_EVIDENCE_KINDS == ("log",)` giữ nguyên, `SCHEMA_VERSION == 7` và không có entry `_LADDER` nào `>= 8` (F-079 không thêm migration). [nguồn: phụ lục P7 §C F-079 — "(1) `DESKTOP_TARGET_KINDS=(\"screenshot\",\"log\",\"ui_tree\")`"; scope brief — "F-079 DESKTOP_TARGET_KINDS=(\"screenshot\",\"log\",\"ui_tree\")"]
- AC-9 (Must): Given DB v7 với các case có row `target_bindings` khác `target_kind`, when `_evidence_profile(conn, case_id)` chọn profile, then case `target_kind='desktop'` → `DESKTOP_TARGET_KINDS`; case `target_kind IN ('android','ios')` → `MOBILE_TARGET_KINDS`; case process (payload có `command`) → `PROCESS_EVIDENCE_KINDS`; case web/không binding còn lại → `V2_KINDS`; DB pre-v7 không có bảng `target_bindings` → coi như không có row, trả `V2_KINDS` không crash. [nguồn: phụ lục P7 §C F-079 "(1)"; scope brief — "F-079 seams app/evidence/store.py + app/campaigns/service.py"; `app/campaigns/service.py:506-533`; design D-5 M-021]
- AC-10 (Must): Given case desktop có payload `machine_checks` gồm `role_state` (`role`, `name`, `state` ∈ `present`/`absent`/`enabled`), when chạy case với exit code 0 và envelope `ui_tree.json` khớp/không khớp, then mọi check đạt → giữ verdict; một check fail (kể cả `state="absent"` khi node vẫn hiện diện hoặc không có node khớp) → verdict `FAIL` — exit code 0 không cứu được — và `execution_runs.check_results_json` lưu danh sách `{kind, passed, reason}`; chạy thuần Python, 0 LLM/0 vision/0 mạng; negative control: case không có `machine_checks` → `check_results` là `None`, verdict giữ đường hiện có. [nguồn: phụ lục P7 §C F-079 — "(2) `role_state`"; module-brief — "machine check UI (ui_contains/ui_not_contains/role_state/app_running)"; `app/targets/mobile_evidence.py:51-94`; `app/campaigns/service.py:307-321`]
- AC-11 (Must): Given snapshot/case desktop hoàn tất hoặc lỗi, when kiểm app log và dữ liệu lưu, then app log không chứa raw snapshot/cây a11y (`nodes`/envelope `ui_tree`) — chỉ metadata an toàn (`snapshot_id`, số node, `truncated`/`complete`, mã lỗi); 0 secret thô nhờ `SecretMasker`/`assert_clean_text` (placeholder `[REDACTED_*]`); evidence `ui_tree.json` chỉ được ghi dưới evidence root qua `EvidenceStore`. [nguồn: phụ lục P7 §C F-079 — "(3) 0 snapshot thô trong log app"; scope brief — "no raw snapshot in app log"; AGENTS.md KB-006/ADR-006]
- AC-12 (Must): Given bundle evidence của case desktop, when verify sha256 qua `verify_bundle`/`verify_bundle_dir` với `required=DESKTOP_TARGET_KINDS`, then đủ ba kind và hash khớp → `complete`, `missing == []`; thiếu `ui_tree` hoặc file bị sửa sau manifest (hash lệch) → `incomplete` và case desktop không bao giờ được ghi `PASS`; test hiện có của M-013/M-021 vẫn xanh; không thêm dependency runtime (không OCR/vision library) và không đổi logic verdict ngoài việc override `FAIL` do machine check. [derived: phụ lục P7 §C F-079 chỉ nêu hằng/`role_state`/log; evidence profile desktop + verify sha256 dùng chung cơ chế M-013/M-021 F-077 (`app/evidence/store.py:145-147,355-401`)]

## In Scope

- Hằng `DESKTOP_TARGET_KINDS = ("screenshot", "log", "ui_tree")` trong `app/evidence/store.py` (cạnh `MOBILE_TARGET_KINDS`), không đổi `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS`.
- Chọn profile trong `_evidence_profile` (`app/campaigns/service.py:506-533`): đọc `target_bindings.target_kind`; `desktop` → `DESKTOP_TARGET_KINDS`, `android|ios` → `MOBILE_TARGET_KINDS`, không binding + `command` → `PROCESS_EVIDENCE_KINDS`, còn lại → `V2_KINDS`; an toàn khi bảng `target_bindings` chưa tồn tại.
- Verify bundle sha256 cho evidence desktop qua `verify_bundle`/`verify_bundle_dir`: thiếu `ui_tree`/hash lệch → `incomplete`.
- Machine check `role_state` (và các check hiện có) chạy qua `evaluate_machine_checks` trong `CampaignService.record_case_result` trên `ui_tree.json` của snapshot desktop; spec từ payload test case khoá `machine_checks`; fail → override verdict `FAIL` kể cả exit code 0; lưu `check_results_json`.
- Bảo đảm app log chỉ ghi metadata an toàn (không raw snapshot/cây a11y); `SecretMasker`/`assert_clean_text` trước khi ghi evidence/trả LLM.
- Test `services/agent-orchestrator/tests/test/test_target_desktop_evidence.py`.
- Seam đọc/dùng nguyên: `app/evidence/store.py` (`verify_bundle`, `verify_bundle_dir`, `EvidenceStore`), `app/campaigns/service.py` (`_evidence_profile`, `record_case_result`), `app/targets/mobile_evidence.py` (`evaluate_machine_checks`, `MACHINE_CHECK_KINDS`), `app/security/secret_masker.py`, `app/security/secrets.py` (`assert_clean_text`).

## Out of Scope

- Không đổi `V2_KINDS`, `PROCESS_EVIDENCE_KINDS`, `MOBILE_TARGET_KINDS`; không đổi evidence profile của case web/process/mobile; không sửa logic verdict của M-013 ngoài việc áp `FAIL` cho machine check fail.
- Không thêm bảng/migration (`SCHEMA_VERSION = 7`, bảng v7 đã do F-074 tạo); không sửa `app/storage/migrations.py`.
- Không vision/OCR hay đánh giá ảnh bằng LLM (M-025); `screenshot` chỉ là evidence, không phân tích ảnh; machine check thuần Python.
- Không sửa `app/targets/mobile_evidence.py` (dùng nguyên `evaluate_machine_checks`); không sửa `app/security/secret_masker.py` (đóng băng, ADR-006).
- Không sửa `app/evidence/report.py`, `app/evidence/campaign_report.py` (M-027), `app/agents/**` (M-023), `app/extensions/skills/registry.py`, `app/skills/selection.py`.
- Không đổi `ipc.schema.json`/Rust (`crates/**`, `apps/**`); không thêm dependency runtime; không gọi mạng.
- Không copy mã từ `knowledges/` (D-10); không sửa phạm vi F-078 (`app/targets/desktop.py`, `app/targets/core.py`), artifact module khác, `_state.md`, `docs/intel/**`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / tester | execute | Chạy case desktop, xem evidence (`screenshot`/`log`/`ui_tree`) và kết quả machine check trong evidence root cục bộ |
| CI operator / CLI caller | execute (local) | Chạy campaign headless/local; evidence ghi dưới evidence root theo D-12 |
| Agent runtime | read (evidence) | Đọc evidence đã mask để tóm tắt; không quyết verdict thay machine check |
| Machine check engine | evaluate (pure Python) | Chỉ đọc evidence đã ghi + spec `machine_checks` trong payload; không gọi mạng/LLM/vision |
| Anonymous network caller | none | Không có bề mặt mạng |

## Entities

- Không thêm bảng mới; dùng `target_snapshots`, `target_bindings` (v7, `target_kind='desktop'`) do F-074 tạo — `target_bindings.target_kind` là nguồn nhận diện case desktop.
- Evidence bundle desktop (dưới evidence root): `screenshot`, `log`, `ui_tree` (`ui_tree.json` = envelope `target-snapshot/1`) + manifest sha256/size.
- Hằng: `DESKTOP_TARGET_KINDS = ("screenshot", "log", "ui_tree")`; `MACHINE_CHECK_KINDS = ("ui_contains", "ui_not_contains", "role_state", "app_running")` (dùng nguyên); `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS` không đổi.
- Machine check spec từ payload test case khoá `machine_checks`: `{kind, role, name, state}` cho `role_state`, `{kind, text}` cho `ui_contains`/`ui_not_contains`, `{kind, app_ref}` cho `app_running` → kết quả `{kind, passed, reason}` lưu `execution_runs.check_results_json`.
- App log record (metadata an toàn): `snapshot_id`, `node_count`, `truncated`, `complete`, mã lỗi — không bao giờ chứa `nodes`/envelope.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `DESKTOP_TARGET_KINDS = ("screenshot", "log", "ui_tree")` cạnh `MOBILE_TARGET_KINDS`; `V2_KINDS`, `PROCESS_EVIDENCE_KINDS`, `MOBILE_TARGET_KINDS` không đổi | F-079 | phụ lục P7 §C F-079 "(1)"; `app/evidence/store.py:127-147` |
| BR-2 | `_evidence_profile` chọn theo `target_bindings.target_kind`: `desktop` → `DESKTOP_TARGET_KINDS`; `android`/`ios` → `MOBILE_TARGET_KINDS`; không binding + `command` → `PROCESS_EVIDENCE_KINDS`; còn lại → `V2_KINDS`; bảng thiếu (DB pre-v7) coi như không có row | F-079 | scope brief "seams app/evidence/store.py + app/campaigns/service.py"; `app/campaigns/service.py:506-533`; M-021 D-5 |
| BR-3 | `role_state` (`role`, `name`, `state` ∈ `present`/`absent`/`enabled`) chạy thuần Python trên `ui_tree.json` qua `evaluate_machine_checks`; fail ⇒ verdict `FAIL` (exit code 0 không cứu); spec từ payload `machine_checks`, không từ LLM | F-079 | phụ lục P7 §C F-079 "(2)"; `app/targets/mobile_evidence.py:26-48,51-94`; `app/campaigns/service.py:307-321` |
| BR-4 | Bundle desktop verify sha256 với `required=DESKTOP_TARGET_KINDS`: đủ 3 kind + hash khớp ⇒ `complete`; thiếu `ui_tree`/hash lệch ⇒ `incomplete`, không bao giờ `PASS` | F-079 | module-brief "evidence profile desktop (screenshot/log/ui_tree)"; `app/evidence/store.py:145-147,295-301,355-401` |
| BR-5 | 0 raw snapshot/cây a11y trong app log (chỉ metadata `snapshot_id`/số node/cờ/mã lỗi); `SecretMasker` + `assert_clean_text` trước khi ghi evidence/trả LLM, placeholder `[REDACTED_*]` | F-079 | phụ lục P7 §C F-079 "(3)"; scope brief "no raw snapshot in app log"; AGENTS.md KB-006/ADR-006 |
| BR-6 | Không migration mới (`SCHEMA_VERSION = 7`), không đổi `ipc.schema.json`/Rust, không thêm dependency runtime, không vision, không copy `knowledges/` (D-10) | F-079 | scope brief Non-goals; AGENTS.md; AGENTS.md (D-10) |

## Testing Strategy

`services/agent-orchestrator/tests/test/test_target_desktop_evidence.py` (phụ lục P7 §G): kiểm hằng `DESKTOP_TARGET_KINDS == ("screenshot","log","ui_tree")` + `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS`/`SCHEMA_VERSION == 7` bất biến; `_evidence_profile` với DB v7 đủ 4 loại binding (`desktop`, `android`/`ios`, process `command`, web/không binding) và DB pre-v7 không crash; bundle đủ 3 kind hash khớp → `complete`, thiếu `ui_tree`/hash lệch → `incomplete` (không PASS); `role_state` `present`/`absent`/`enabled` đạt/fail (kể cả `absent` khi node còn) override verdict `FAIL` dù exit 0, lưu `check_results_json`; negative control không `machine_checks` → `check_results=None`; leak-scan app log 0 raw snapshot/secret thô. Lệnh: `python -m pytest tests/test/test_target_desktop_evidence.py -q` (cwd `services/agent-orchestrator`); expected red until developer wave ships `DESKTOP_TARGET_KINDS` + `_evidence_profile` wiring.

## Sources

- `docs/modules/M-022-desktop-target/module-brief.md` §Purpose, §Scope.
- `reports/AI-QA-Test-Studio-6748236e4895/phu-luc-P7-dang-ky-module-feature.md` §C (F-079), §D (seed), §G (test file `test_target_desktop_evidence.py`).
- `reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md` §M-022.
- `docs/modules/M-021-mobile-target-core/ba/00-lean-spec.md` và `_features/F-077-mobile-evidence-checks/feature-brief.md` (hợp đồng evidence profile/machine check/`SecretMasker`).
- `services/agent-orchestrator/app/evidence/store.py:127-147,295-301,355-401`, `app/campaigns/service.py:307-321,506-533`, `app/targets/mobile_evidence.py:6-11,26-48,51-94`, `app/storage/migrations.py:413-444`, AGENTS.md (D-10, KB-006/ADR-006).
