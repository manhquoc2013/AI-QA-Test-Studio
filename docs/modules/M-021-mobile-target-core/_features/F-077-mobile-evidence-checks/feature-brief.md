---
id: F-077
name: "Mobile Evidence & Machine Checks"
slug: mobile-evidence-checks
module-id: M-021
status: proposed
classification: local
priority: medium
created: "2026-12-19T02:50:03Z"
last-updated: "2026-12-19T06:10:00Z"
locked-fields: []
version: 5
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/campaigns/service.py
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/app/targets/mobile_evidence.py
  - services/agent-orchestrator/tests/test/test_target_mobile_evidence.py
---

# Feature: Mobile Evidence & Machine Checks

## Description

Bổ sung evidence profile cho case kiểm thử trên target di động: hằng `MOBILE_TARGET_KINDS = ("screenshot", "log", "ui_tree")` trong `app/evidence/store.py` được `_evidence_profile` của `app/campaigns/service.py` trả về khi `case_id` có row trong `target_bindings` (D-5); case có `command` trong payload vẫn nhận `PROCESS_EVIDENCE_KINDS`, còn lại giữ `V2_KINDS` nguyên vẹn; DB trước v7 chưa có bảng `target_bindings` được coi như "không có row" (không lỗi). Cơ chế verify bundle (`verify_bundle`, `verify_bundle_dir`) kiểm sha256 từng file: đủ ba kind và hash khớp mới `complete`; thiếu `ui_tree` hoặc hash lệch thì `incomplete` và mobile record không bao giờ được ghi PASS. Feature thêm module thuần Python `app/targets/mobile_evidence.py` với `MACHINE_CHECK_KINDS = ("ui_contains", "ui_not_contains", "role_state", "app_running")`: spec check đọc từ payload test case khoá `machine_checks` (không từ LLM), chạy trong `CampaignService.record_case_result` sau khi chạy case, kết quả lưu `execution_runs.check_results_json`; bất kỳ spec nào `passed=false` đều override verdict tính được từ exit code thành `FAIL` (exit code 0 không cứu được). Log chứa mật khẩu/secret được `EvidenceStore.record_masked_text` uỷ quyền cho `SecretMasker` đóng băng mask thành placeholder `[REDACTED_*]` theo đúng ngữ cảnh (hậu tố `_PASSWORD`/`_API_KEY`/`_JWT`) trước khi ghi + ghi manifest, và `assert_clean_text` xác nhận sạch.

## Business Intent

Cho phép case mobile chứng minh đúng những gì QA cần thấy — ảnh chụp, log, cây UI — thay vì đòi evidence v2 của web, đồng thời biến yêu cầu UI thành phán quyết máy kiểm chứng được (không phụ thuộc exit code 0 của process hay đánh giá LLM). Cách làm này giữ zero-leak cho log thiết bị, không phá hợp đồng evidence hiện có của M-013 (không đổi `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`, không đổi verdict cho case web/process) và không thêm dependency runtime (không Appium/vision/OCR).

## Flow Summary

Main: khi `CampaignService` chuẩn bị chạy/đánh giá một case, `_evidence_profile(conn, case_id)` (`app/campaigns/service.py`) kiểm row `target_bindings` cho `case_id`: có row → trả `MOBILE_TARGET_KINDS`; không có row nhưng payload có `command` → `PROCESS_EVIDENCE_KINDS`; còn lại → `V2_KINDS`. Evidence recorder ghi `screenshot`, `log`, `ui_tree` vào evidence root (log đi qua `record_masked_text` → `SecretMasker` trước khi ghi), manifest ghi sha256; `verify_bundle`/`verify_bundle_dir` đối chiếu đủ ba kind và hash để đánh dấu `complete`/`incomplete`. Sau khi chạy case, `CampaignService.record_case_result` gọi bộ check trong `app/targets/mobile_evidence.py` với spec lấy từ payload test case khoá `machine_checks`: `ui_contains`/`ui_not_contains` so chuỗi con trên tên/giá trị node của `ui_tree.json`; `role_state` tìm node khớp `role`+`name` và kiểm `state` ∈ `present`/`absent`/`enabled`; `app_running` khớp `app_ref` với envelope. Alternate: case web giữ `V2_KINDS`, case process giữ `PROCESS_EVIDENCE_KINDS` (đường cũ không đổi); case mobile đủ ba kind + hash khớp → `complete` và PASS nếu exit code 0 + mọi check đạt; case không cấu hình `machine_checks` → `check_results` là `None`, verdict giữ đường hiện có. Error: thiếu `ui_tree` hoặc sha256 không khớp → `incomplete` (verdict không được là PASS); bất kỳ check nào `passed=false` → verdict `FAIL` dù exit code 0, lưu `check_results_json` gồm `{kind, passed, reason}`; log chứa secret được `record_masked_text` uỷ quyền `SecretMasker` đóng băng mask trước khi ghi — placeholder theo ngữ cảnh (`password=…` → hậu tố `_PASSWORD`; `Authorization: Bearer …` và `api_key=…` → hậu tố `_API_KEY`; JWT 3 phần độc lập `eyJ…` → hậu tố `_JWT`) — nên file + manifest không bao giờ chứa literal nhạy cảm; DB pre-v7 thiếu bảng `target_bindings` không crash.

## Acceptance Criteria

- AC-20 (Must): Given module evidence và target mobile, when kiểm hằng số, then `evidence.store.MOBILE_TARGET_KINDS == ("screenshot", "log", "ui_tree")`, `MACHINE_CHECK_KINDS == ("ui_contains", "ui_not_contains", "role_state", "app_running")` trong `app/targets/mobile_evidence.py`; đồng thời `V2_KINDS` giữ nguyên `("screenshot", "trace", "video", "log")`, `PROCESS_EVIDENCE_KINDS` giữ nguyên `("log",)`, `SCHEMA_VERSION == 7` và không có entry `_LADDER` nào `>= 8` (F-077 không thêm migration). [nguồn: triage brief "evidence profile `MOBILE_TARGET_KINDS = (\"screenshot\",\"log\",\"ui_tree\")` ... `V2_KINDS` unchanged"; design D-5; QA wave 1 oracle AC-20]
- AC-21 (Must): Given bundle evidence mobile, when verify sha256 qua `verify_bundle`/`verify_bundle_dir` với `required=MOBILE_TARGET_KINDS`, then đủ ba kind và hash khớp → `complete`, `missing == []`; thiếu `ui_tree` → `incomplete` với `"ui_tree"` trong `missing` và mobile record không bao giờ được ghi `PASS`; file bị sửa sau manifest (hash lệch) → `incomplete` và verdict không phải `PASS`. [nguồn: phụ lục P7 §D seed F-077 "(1) bundle đủ 3 kind verify sha256 `complete`; thiếu `ui_tree` → `incomplete`"; triage brief "bundle verify sha256, missing `ui_tree` ⇒ `incomplete`"; QA wave 1 oracle AC-21]
- AC-22 (Must): Given case mobile có payload `machine_checks` gồm `ui_contains`/`ui_not_contains`, when chạy case với exit code 0 và check fail (chuỗi kỳ vọng không có trong `ui_tree.json`, hoặc chuỗi cấm xuất hiện), then verdict là `FAIL` — exit code 0 không cứu được — và `execution_runs.check_results_json` lưu danh sách check kèm `passed: false` và `reason`; khi mọi spec đạt, then verdict `PASS`. [nguồn: phụ lục P7 §D seed F-077 "(2) `ui_contains` fail ⇒ verdict `FAIL` (exit code 0 không cứu được)"; triage brief "`ui_contains` fail ⇒ verdict `FAIL` (exit code 0 cannot rescue)"; design D-5; QA wave 1 oracle AC-22]
- AC-23 (Must): Given log evidence chứa secret ở các ngữ cảnh khác nhau, when ghi bằng `EvidenceStore.record_masked_text("log", "stdout.log", text, ...)`, then `record_masked_text` uỷ quyền cho `SecretMasker` đóng băng (`app/security/secret_masker.py`, không sửa) mask trước khi ghi; placeholder họ `[REDACTED_*]` theo đúng luật ngữ cảnh của masker: `password=…` → hậu tố `_PASSWORD`; `Authorization: Bearer …` → hậu tố `_API_KEY` (luật header `_AUTH_HEADER_RE`/`_HEADER_RULES` thắng, không phải `_JWT`); `api_key=…` → hậu tố `_API_KEY`; JWT 3 phần độc lập `eyJ…` không nằm sau `Authorization:`/`token=` → hậu tố `_JWT`; 0 literal secret thô, `assert_clean_text` sạch, manifest có entry `kind == "log"`; oracle đặt mỗi secret đúng ngữ cảnh sinh placeholder hoặc so với `SecretMasker().mask(text)` làm expected, không đòi placeholder mà masker đóng băng không tạo được. [nguồn: phụ lục P7 §D seed F-077 "(3) mật khẩu trong log bị mask trước khi ghi"; triage brief "secrets in log masked before write (`SecretMasker`, `[REDACTED_*]`)"; SPEC_CONTRADICTION recovery B3: frozen `secret_masker.py` `_AUTH_HEADER_RE` maps `Authorization: Bearer ...` to API-key placeholder, `_JWT_RE` yields JWT placeholder only for standalone JWT]
- AC-24 (Must): Given spec `role_state` (`role`, `name`, `state` ∈ `present`/`absent`/`enabled`) hoặc `app_running` (`app_ref`) trong payload `machine_checks`, when envelope `ui_tree.json` khớp, then verdict `PASS`; khi state sai (kể cả `state="absent"` khi node vẫn còn hiện diện)/không có node khớp hoặc `app_ref` không khớp, then verdict `FAIL`; mọi check chạy thuần Python, 0 LLM, 0 mạng; negative control: case không có `machine_checks` → `check_results` là `None`, verdict giữ đường hiện có (không FAIL giả). [nguồn: triage brief "machine checks `ui_contains` / `ui_not_contains` / `role_state` / `app_running`"; design D-5 "`role_state` ... `state` ∈ `present`/`absent`/`enabled`"; QA wave 1 oracle AC-24]
- AC-25 (Must): Given DB v7 với ba case, when `_evidence_profile` chọn profile, then case mobile (có row `target_bindings`) → `MOBILE_TARGET_KINDS`; case process (payload có `command`) → `PROCESS_EVIDENCE_KINDS`; case web (mặc định) → `V2_KINDS`; DB pre-v7 không có bảng `target_bindings` → coi như không có row, trả `V2_KINDS` không crash; test hiện có của M-013 (`test_f047_evidence_v2.py`, `test_f053_verdict_rules.py`) vẫn xanh; không thêm dependency runtime (không `appium`/`uiautomator2`/`opencv`/`pillow`/`tesseract`/`unidecode`) và `mobile_evidence.py` không import LLM/vision. [nguồn: triage brief "`V2_KINDS` unchanged"; design D-5; phụ lục P7 §A.3 "Không phá hợp đồng cũ ... `V2_KINDS` của evidence giữ nguyên (chỉ thêm profile mới)"; QA wave 1 oracle AC-25]

## In Scope

- `MOBILE_TARGET_KINDS = ("screenshot", "log", "ui_tree")` trong `app/evidence/store.py`; nhánh chọn profile trong `_evidence_profile` (`app/campaigns/service.py`) theo `target_bindings` (D-5), process theo `command`, còn lại `V2_KINDS`, an toàn khi bảng `target_bindings` chưa tồn tại.
- `verify_bundle`/`verify_bundle_dir` sha256 cho evidence mobile: thiếu `ui_tree`/hash lệch → `incomplete`.
- Module mới `services/agent-orchestrator/app/targets/mobile_evidence.py`: `MACHINE_CHECK_KINDS`, runner cho `ui_contains`, `ui_not_contains`, `role_state`, `app_running`; spec từ payload test case khoá `machine_checks`; thuần Python, không LLM/vision/mạng.
- Hook trong `CampaignService.record_case_result`: chạy check, lưu `check_results_json`, mọi check fail override verdict thành `FAIL` kể cả exit code 0.
- `EvidenceStore.record_masked_text`: uỷ quyền `SecretMasker` đóng băng (không sửa `secret_masker.py`) mask trước khi ghi; placeholder `[REDACTED_*]` theo ngữ cảnh (`password=…` → `_PASSWORD`; `Authorization: Bearer …`/`api_key=…` → `_API_KEY`; JWT độc lập `eyJ…` → `_JWT`); ghi manifest, `assert_clean_text` sạch.
- Giữ nguyên `V2_KINDS` và `PROCESS_EVIDENCE_KINDS` (negative control hồi quy).
- Test `services/agent-orchestrator/tests/test/test_target_mobile_evidence.py`.
- Seam đọc: `app/evidence/store.py` (`V2_KINDS`, `PROCESS_EVIDENCE_KINDS`, `verify_bundle`, `EvidenceStore`), `app/campaigns/service.py` (`_evidence_profile`, `record_case_result`), `app/security/secrets.py` (`assert_clean_text`), `app/security/secret_masker.py`.

## Out of Scope

- Không đổi `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`, không đổi evidence profile của case web/process; không sửa logic verdict của M-013 ngoài việc áp verdict `FAIL` cho check mobile.
- Không thêm bảng/migration (bảng v7 đã do F-074 tạo; `SCHEMA_VERSION == 7`, không bước ladder ≥8); không chạm `migrations.py`.
- Không vision/OCR hay đánh giá ảnh bằng LLM (M-025); `screenshot` chỉ là evidence, không phân tích ảnh; không dùng LLM trong machine check.
- Không sửa `app/evidence/report.py`, `app/evidence/campaign_report.py` (M-027); không sửa `app/agents/runtime.py`/`app/agents/**` mới (M-023), `app/extensions/skills/registry.py`, `app/skills/selection.py`.
- Không đổi `ipc.schema.json`/Rust (`crates/**`, `apps/**`); không thêm dependency runtime; không gọi mạng.
- Không copy mã từ `knowledges/` (D-10).
- Không sửa `app/security/secret_masker.py` (đóng băng, ADR-006); placeholder là output của masker đóng băng, không tự đặt lại luật.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / tester | execute | Chạy case mobile, xem evidence (screenshot/log/ui_tree) và kết quả machine check trong evidence root cục bộ |
| CI operator / CLI caller | execute (local) | Chạy campaign headless/local; evidence ghi dưới evidence root theo D-12 |
| Agent runtime | read (evidence) | Đọc evidence đã mask để tóm tắt; không quyết verdict thay machine check |
| Machine check engine | evaluate (pure Python) | Chỉ đọc evidence đã ghi + spec `machine_checks` trong payload; không gọi mạng/LLM/vision |
| Anonymous network caller | none | Không có bề mặt mạng |

## Entities

- Không thêm bảng mới; dùng `target_snapshots`, `target_bindings` do F-074 tạo trong v7 (`target_bindings` là nguồn nhận diện case mobile).
- Evidence bundle mobile (thư mục evidence root): `screenshot`, `log`, `ui_tree` (`ui_tree.json` = envelope `target-snapshot/1`) + manifest sha256/size.
- Hằng: `MOBILE_TARGET_KINDS = ("screenshot", "log", "ui_tree")`; `MACHINE_CHECK_KINDS = ("ui_contains", "ui_not_contains", "role_state", "app_running")`; `V2_KINDS`/`PROCESS_EVIDENCE_KINDS` không đổi.
- Machine check spec từ payload test case khoá `machine_checks`: `{kind, text}` cho `ui_contains`/`ui_not_contains`; `{kind, role, name, state}` cho `role_state`; `{kind, app_ref}` cho `app_running` → kết quả `{kind, passed, reason}` lưu `execution_runs.check_results_json`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `MOBILE_TARGET_KINDS=("screenshot","log","ui_tree")`; `_evidence_profile` trả mobile khi `target_bindings` có row (bảng thiếu = không row), process khi payload có `command`, else `V2_KINDS`; `V2_KINDS`/`PROCESS_EVIDENCE_KINDS` nguyên vẹn | AC-20, AC-25 | triage brief; D-5; phụ lục §A.3 |
| BR-2 | Verify sha256: đủ 3 kind + hash khớp → `complete`; thiếu `ui_tree`/hash lệch → `incomplete`, mobile record không bao giờ PASS | AC-21 | phụ lục §D seed F-077; triage brief |
| BR-3 | Machine check `MACHINE_CHECK_KINDS` chạy thuần Python, spec đọc từ payload `machine_checks` (không LLM); `ui_contains`/`ui_not_contains` fail → verdict `FAIL`, exit code 0 không cứu được; kết quả lưu `check_results_json` | AC-22 | phụ lục §D seed F-077; D-5; triage brief |
| BR-4 | `role_state` khớp `role`+`name` và `state` ∈ `present`/`absent`/`enabled` (`state="absent"` phải fail khi node còn hiện diện); `app_running` khớp envelope `app_ref`; sai → `FAIL`; không cấu hình `machine_checks` → `check_results` None, không FAIL giả | AC-24 | triage brief; D-5; QA oracle AC-24 |
| BR-5 | `record_masked_text` uỷ quyền `SecretMasker` đóng băng (không sửa `secret_masker.py`) trước khi ghi; placeholder `[REDACTED_*]` theo ngữ cảnh (`password=…` → `_PASSWORD`; `Authorization: Bearer …`/`api_key=…` → `_API_KEY`; JWT độc lập `eyJ…` → `_JWT`); 0 literal; `assert_clean_text` sạch; manifest có entry `log` | AC-23 | phụ lục §D seed F-077; AGENTS.md KB-006/ADR-006; SPEC_CONTRADICTION B3 |
| BR-6 | Không thêm migration (không ladder ≥8)/dependency/vision; không chạm file M-027/M-023 | AC-20, AC-25 | triage brief; phụ lục §A.3; QA oracle AC-20, AC-25 |

## Testing Strategy

Kế hoạch (QA wave 1 đã tạo oracle, xác nhận lại khi rework): `services/agent-orchestrator/tests/test/test_target_mobile_evidence.py`, chạy đúng file `python -m pytest tests/test/test_target_mobile_evidence.py -q` (cwd `services/agent-orchestrator`); ruff `python -m ruff check tests/test/test_target_mobile_evidence.py`; giữ xanh hồi quy `tests/test/test_f047_evidence_v2.py`, `tests/test/test_f053_verdict_rules.py`; gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Fixture: bundle evidence tạm dưới thư mục tmp (đủ 3 kind, thiếu `ui_tree`, log bị sửa sau manifest), log cài secret đúng ngữ cảnh (`password=…`, `Authorization: Bearer …`, `api_key=…`, JWT 3 phần độc lập `eyJ…`) để assert placeholder `[REDACTED_*]` đúng hậu tố theo masker đóng băng (hoặc so với `SecretMasker().mask(text)`) + 0 literal + `assert_clean_text` + manifest entry; bảng case mobile (`target_bindings` row) vs process (`command`) vs web (mặc định) và DB pre-v7 thiếu `target_bindings` cho `_evidence_profile`; bộ check `ui_contains`/`ui_not_contains`/`role_state`/`app_running` với đầu vào đạt/sai, trong đó ca exit code 0 + `ui_contains` fail phải ra `FAIL` kèm `check_results_json`; ca `state="absent"` khi node còn hiện diện phải FAIL; ca không cấu hình `machine_checks` → `check_results_json` None, verdict PASS (không FAIL giả); kiểm `pyproject.toml` không có `appium`/`uiautomator2`/`opencv`/`pillow`/`tesseract`/`unidecode` và `mobile_evidence` không import LLM/vision. Không gọi mạng, không LLM.
