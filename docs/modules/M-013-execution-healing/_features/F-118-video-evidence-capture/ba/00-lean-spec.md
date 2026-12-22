---
module: M-013
feature: F-118
stage: engineering-business-analyst
output: lean
source: "Rà soát kiến trúc & đề xuất tối ưu — AI-QA-Test-Studio (2026-12-22) §4.4 'Chuẩn hóa video evidence'; Phụ lục P9 dòng M-013/F-118; MASTER_SPECIFICATION Q-07/§6.3; M-013 ba/00-lean-spec BR-16/NFR-3"
features: F-118
depends-on: M-015 (settings), M-013/F-047 (evidence bundle v2)
---
## Scope & Non-Goals
In: cờ opt-in `evidence.video.enabled` (M-015, bool, default false, fail closed); bật `record_video_dir` của Playwright cho case trình duyệt khi cờ bật; ghi `.webm` vào bundle `<evidence_root>/<project_id>/<run_id>/<case_id>/` qua `EvidenceStore` với entry `manifest.json` `kind="video"` + `sha256` + `size`; profile bằng chứng case trình duyệt đòi `video` khi cờ bật; dọn thư mục ghi tạm.
Out: nhúng `<video>` vào `report.py`/`campaign_report.py` (M-033/F-111); xuất tài liệu ISO 29119 (M-033/F-110); video cho `desktop`/`android`/`ios`; đổi hợp đồng tool `qa-runner-mcp` hoặc `ipc.schema.json`; UI settings mới; upload/nén video; gửi video cho LLM; đổi `case_set_hash`/`build_sha`/quy tắc tái dùng `PASS` của `resume`.
## Actors & Flows
Actors: người dùng cục bộ (Q-04, kỹ sư QA — bật cờ ở project scope, xem bằng chứng); `CampaignService` + runner wiring (đọc cờ, ghi `.webm` qua `EvidenceStore`); `EvidenceStore` (persist + manifest `sha256`); Playwright suite con (ghi vào `record_video_dir` được cấp).
Main: bật `evidence.video.enabled=true` → case trình duyệt chạy → wiring đọc cờ theo project scope, cấp thư mục ghi tạm + bật `record_video_dir` → Playwright ghi `.webm` → `EvidenceStore.record(kind="video")` lưu vào `<root>/<project_id>/<run_id>/<case_id>/` + entry manifest (`sha256`, `size`) → dọn thư mục tạm → `record_case_result` kiểm bundle theo profile → báo cáo HTML (F-047/F-111) dùng entry `video`.
Alternate: cờ false/thiếu/sai kiểu/đọc lỗi ⇒ đi tiếp đường cũ (không tham số ghi video, không file, không entry `video`, profile giữ luật legacy: `command` payload ⇒ `PROCESS_EVIDENCE_KINDS`, còn lại ⇒ `V2_KINDS`); case `desktop`/`android`/`ios`/tiến trình không Playwright ⇒ không ghi, không đòi video kể cả khi cờ bật.
Error: Playwright không tạo `.webm` hoặc file rỗng ⇒ bundle `incomplete` (thiếu `video`) ⇒ case `PASS` ghi `UNKNOWN`; ghi bị `EvidenceStore` từ chối (segment/link không an toàn) ⇒ không crash, lý do ghi trong bản ghi/bundle, case `FAIL` vẫn `FAIL`.
## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng | Unhappy-path · edge |
|---|---|---|---|---|
| F-118 Video Evidence Capture | AC-55..AC-60 (Must) | `app/settings/registry.py`, `app/api/server.py`, `app/campaigns/service.py`, `app/agents/runner_healer.py`, `app/browser/playwright_binding.py`, `app/evidence/store.py` | schema settings có khoá; manifest `video` hash khớp; bundle thiếu video ⇒ `UNKNOWN` | boundary (cờ tắt ⇒ đường cũ; target desktop/mobile/process), empty/absent (không có `.webm`), invalid-link/tampered (`sha256` lệch, path/link thoát evidence root) |
## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-17 | `evidence.video.enabled` bool, default `false` (opt-in); thiếu/sai kiểu/đọc lỗi ⇒ `false` (fail closed) | review §4.4; Phụ lục P9 |
| BR-18 | Chỉ áp dụng cho case trình duyệt (Playwright) khi cờ bật; cờ tắt ⇒ không có nhánh browser trong profile, luật legacy giữ nguyên (`command` ⇒ `PROCESS_EVIDENCE_KINDS`); profile `DESKTOP_TARGET_KINDS`/`MOBILE_TARGET_KINDS`/`PROCESS_EVIDENCE_KINDS` giữ nguyên kể cả khi bật | review §4.4 |
| BR-19 | Cờ bật + case trình duyệt ⇒ profile `V2_KINDS + ("video",)`; `PASS` cần entry `video` hợp lệ (`size > 0`, `sha256` khớp); thiếu/rỗng/hỏng ⇒ `incomplete` ⇒ `UNKNOWN` [derived từ M-013 BR-16] | M-013 BR-16/NFR-3; review §4.4 |
| BR-20 | Video ghi qua `EvidenceStore` theo Q-07 `<root>/<project_id>/<run_id>/<case_id>/`; quy tắc chống thoát đường dẫn + `sha256` manifest áp dụng nguyên vẹn | Q-07; `app/evidence/store.py` |
## NFRs
| ID | Quality characteristic | Requirement | Target | Source |
|---|---|---|---|---|
| NFR-1 | Compatibility | Cờ tắt/thiếu ⇒ zero thay đổi hành vi: không tham số/thư mục ghi video, không file, không entry manifest, profile giữ luật legacy (`command` ⇒ `log`) | 0 khác biệt trên payload/verdict/bundle/profile so với trước feature | review §4.4 "opt-in" |
| NFR-2 | Evidence integrity | Entry `video` phải khớp `sha256` + `size`; bundle thiếu video khi cờ bật ⇒ `UNKNOWN`, không `PASS` | 100% entry manifest khớp hash | M-013 NFR-3 (SCR-2) |
| NFR-3 | Reliability / Storage | Lỗi thu video không làm crash lượt chạy; chỉ ghi video khi cờ bật; xoá thư mục ghi tạm | 0 file mồ côi ngoài bundle; 0 crash do video | Q-07; review §4.4 |
| NFR-4 | Security | Video nằm trong evidence root, không thoát đường dẫn (segment/symlink); không gửi video cho LLM | 0 ghi ngoài root; 0 outbound gửi video | Q-07; ADR-003/ADR-006 |
## Constraints & Data / Permission Boundaries
- Không migration DB: cờ đọc sống từ M-015 settings store theo project scope; không thêm cột bảng.
- Một layout bằng chứng duy nhất (Q-07); mọi ghi file qua `EvidenceStore` (segment sanitize, từ chối link/escape, append manifest dưới lock).
- Video là artefact nhị phân trong bundle; model/LLM không nhận video và không phán verdict từ video.
- Không sửa `app/evidence/report.py`/`campaign_report.py` (M-033/F-111); không đổi hợp đồng tool Rust.
- Phán quyết SPEC_CONTRADICTION QA wave-1 (AC-56 vs design S3): giữ AC-56/NFR-1 — nhánh browser trong `_evidence_profile` chỉ chạy khi cờ bật (`V2_KINDS + ("video",)`); cờ tắt rơi xuống luật legacy y nguyên (`command` payload ⇒ `PROCESS_EVIDENCE_KINDS`, còn lại ⇒ `V2_KINDS`). Design S3/mapping phải sửa theo (chủ: engineering-solution-designer).
## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Đường bật `record_video_dir`: cờ CLI pytest-playwright (`--video=on --output=<dir>`) hay fixture/conftest sinh kèm; tên file `.webm` giữ tên Playwright hay chuẩn hoá? | CLI + thư mục tạm theo case, chuẩn hoá `video.webm` khi tên không phải leaf an toàn | engineering-solution-designer |
| OD-2 | Bật cờ có làm mất hiệu lực `PASS` cũ được `resume` tái dùng (ghi trước khi bật, không có video)? | Không — `case_set_hash`/`resume` giữ nguyên (SCR-2 không đọc lại bundle); chỉ lượt chạy mới đòi video | engineering-solution-designer |
| OD-3 | "Case trình duyệt" được nhận diện thế nào (target_kind `web`, payload có Playwright, hay binding)? | target_kind `web` hoặc test sinh từ `pom_codegen`/payload Playwright | engineering-solution-designer |
