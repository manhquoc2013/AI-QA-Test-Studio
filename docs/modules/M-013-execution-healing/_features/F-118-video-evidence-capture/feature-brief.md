---
id: F-118
name: "Video Evidence Capture"
slug: video-evidence-capture
module-id: M-013
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:00Z"
last-updated: "2026-12-22T09:02:00Z"
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/campaigns/service.py
  - services/agent-orchestrator/app/agents/runner_healer.py
  - services/agent-orchestrator/app/browser/playwright_binding.py
---

# Feature: Video Evidence Capture

## Description

Khi cờ `evidence.video.enabled` (M-015, mặc định tắt) được bật cho một project, mỗi case chạy trình
duyệt (Playwright) sẽ ghi lại video màn hình trong lúc chạy, và file `.webm` kết quả được đưa vào
đúng bundle bằng chứng của case tại `<evidence_root>/<project_id>/<run_id>/<case_id>/`.
`EvidenceStore` ghi file và đăng ký entry `kind: "video"` trong `manifest.json` kèm `sha256` và
`size`; cổng verdict của campaign kiểm bundle theo profile hiện có — profile của case trình duyệt
đòi thêm `video` khi cờ bật. Feature đóng khoảng trống "báo cáo test kèm evidence ảnh/video":
F-047 đã có khuôn manifest v2 và thẻ `<video>` trong `report.py`, nhưng chưa có đường nào thật sự
sinh file `.webm` cho từng `run_id/case_id` — `V2_KINDS` chỉ khai báo loại `video` mà không có
bước thu.

## Business Intent

Bằng chứng dạng ảnh tĩnh chỉ cho thấy một khoảnh khắc của lỗi; nhiều lỗi thật (rung/race, animation
kẹt, điều hướng sai) chỉ thấy khi xem cả quá trình. Bật video theo opt-in giúp kỹ sư QA tái hiện và
chứng minh lỗi mà không phải chạy lại, trong khi mặc định tắt để không tốn thời gian và dung lượng
đĩa cho các lượt chạy không cần đến. Video nằm trong bundle cùng `sha256` để báo cáo HTML tham
chiếu được qua thẻ `<video>` mà không cần thêm cơ chế bằng chứng mới.

## Flow Summary

Main: chủ project bật `evidence.video.enabled=true` qua settings M-015 → campaign/runner chạy một
case trình duyệt → đường wiring đọc cờ theo project scope, tạo thư mục ghi tạm cho case và bật
`record_video_dir` của Playwright khi spawn tiến trình con → tiến trình kết thúc, ghi `.webm` →
`EvidenceStore.record(kind="video", ...)` lưu `.webm` vào
`<evidence_root>/<project_id>/<run_id>/<case_id>/` và append entry `video` (`sha256`, `size`) vào
`manifest.json` → xoá thư mục ghi tạm → `record_case_result` kiểm bundle theo profile (case trình
duyệt đòi thêm `video` khi cờ bật) → báo cáo HTML dùng entry `video` để nhúng `<video>` (cơ chế có
sẵn của F-047/F-111).

Alternate: cờ tắt/thiếu → đường chạy và bundle y như trước, không truyền tham số ghi video, không
tạo file; case thuộc target `desktop`/`android`/`ios` hoặc case tiến trình không Playwright → không
ghi và không đòi video kể cả khi cờ bật.

Error: không sinh được `.webm` (Playwright thoát không có video, file rỗng) → case trình duyệt
không đủ profile, bundle `incomplete` và kết quả ghi `UNKNOWN` thay vì `PASS`; đường dẫn/tên file
không an toàn hoặc link trỏ ra ngoài evidence root → `EvidenceStore` từ chối ghi, lượt chạy không
crash; đọc cờ lỗi hoặc sai kiểu → coi như tắt (fail closed).

## Acceptance Criteria

- AC-55 (Must): Given catalog settings M-015 đã nạp, when client đọc settings schema, then khoá
  `evidence.video.enabled` tồn tại với `type="bool"`, `default=false`, không phải secret, và cho
  phép ghi ở project scope để bật theo từng project. Nguồn: review §4.4 "thêm cờ
  `evidence.video.enabled` (opt-in) trong settings (M-015)".
- AC-56 (Must): Given `evidence.video.enabled` là false, thiếu, sai kiểu hoặc đọc lỗi, when một
  case trình duyệt (Playwright) chạy trong campaign, then không có tham số hay thư mục ghi video
  nào được truyền cho tiến trình chạy, bundle không có entry `video`, và command payload/verdict/
  profile bằng chứng giữ nguyên như trước feature — profile không áp nhánh browser nào mà theo
  đúng luật cũ theo payload (case có `payload.command` vẫn chỉ đòi `log`; case không có `command`
  vẫn đòi đủ `V2_KINDS` như cũ). Nguồn: review §4.4 "thêm cờ `evidence.video.enabled` (opt-in)".
- AC-57 (Must): Given `evidence.video.enabled` là true cho project, when một case trình duyệt chạy
  xong, then Playwright ghi video trong lúc chạy và file `.webm` được lưu trong
  `<evidence_root>/<project_id>/<run_id>/<case_id>/`; `manifest.json` có đúng một entry
  `kind="video"` với đường dẫn tương đối tới file `.webm`, `sha256` bằng hash của bytes đã lưu và
  `size` dương; `verify_bundle` báo entry hợp lệ (tồn tại, đọc được, hash khớp). Nguồn: review §4.4
  "bật Playwright `record_video_dir` khi chạy → lưu `.webm` vào bundle evidence theo
  `run_id/case_id`".
- AC-58 (Must): Given `evidence.video.enabled` là true và một case trình duyệt chạy ra `PASS`,
  when campaign ghi kết quả, then profile bằng chứng của case trình duyệt là `V2_KINDS` kèm
  `video` (screenshot, trace, video, log); nếu `.webm` thiếu, rỗng (size bằng 0) hoặc `sha256`
  lệch khi kiểm lại thì bundle `incomplete` và case được ghi `UNKNOWN`, không được `PASS`
  [derived: nguồn chỉ nêu lưu `.webm` vào bundle; việc đưa `video` vào profile bắt buộc khi cờ
  bật là hệ quả của BR-16/NFR-3 hiện có do BA chốt].
- AC-59 (Must): Given `evidence.video.enabled` là true, when một case gắn target `desktop`,
  `android`, `ios` hoặc case tiến trình không dùng Playwright chạy, then không ghi và không đòi
  entry `video`; profile `DESKTOP_TARGET_KINDS`/`MOBILE_TARGET_KINDS`/`PROCESS_EVIDENCE_KINDS` giữ
  nguyên. Nguồn: review §4.4 "bật Playwright `record_video_dir` khi chạy" (chỉ Playwright).
- AC-60 (Must): Given `evidence.video.enabled` là true, when bước thu video thất bại (tiến trình
  Playwright không tạo `.webm`, file rỗng, hoặc `EvidenceStore` từ chối ghi do đường dẫn/link
  không an toàn), then lượt chạy không crash và verdict của bản thân case không bị đảo (case `FAIL`
  vẫn `FAIL`); lý do thiếu video được ghi rõ trong bản ghi/bundle của case, còn case `PASS` tuân
  theo AC-58 (`UNKNOWN`, không `PASS`). Nguồn: review §4.4 "lưu `.webm` vào bundle evidence theo
  `run_id/case_id`" + Q-07 (từ chối đường dẫn không an toàn).

## In Scope

- Khai báo và đọc cờ `evidence.video.enabled` (bool, default false, fail closed) trong catalog
  settings M-015 đang ship (`app/settings/registry.py`, merge ở `app/api/server.py`) theo khuôn
  `vision.enabled` / `TARGET_SETTING_KEYS`.
- Wiring runner/campaign (`app/campaigns/service.py`, `app/agents/runner_healer.py`,
  `app/browser/playwright_binding.py` hoặc điểm spawn Playwright tương đương): đọc cờ theo project
  scope, bật `record_video_dir` cho case trình duyệt (ví dụ pytest-playwright `--video=on
  --output=<thư mục ghi tạm>`), thu `.webm` sau khi chạy.
- Ghi video vào bundle bằng `EvidenceStore.record` (`app/evidence/store.py`) với `kind="video"`,
  `sha256` + `size` trong `manifest.json`; profile bằng chứng thêm `video` cho case trình duyệt khi
  cờ bật.
- Dọn thư mục ghi tạm của video sau khi đã ghi vào bundle (không để lại file thừa ngoài bundle).
- Test Python tại `services/agent-orchestrator/tests/test/` (feature test file do QA wave 1 viết
  test-first).

## Out of Scope

- Nhúng `<video>` vào HTML report trong `app/evidence/report.py` và `app/evidence/campaign_report.py`
  — thuộc `M-033/F-111` (Video Evidence Report Embedding); F-118 chỉ tạo entry `video` trong
  manifest để F-111/F-047 tiêu thụ.
- Xuất tài liệu kiểm thử ISO 29119 (Markdown/DOCX/PDF/XLSX) — thuộc `M-033/F-110`.
- Ghi video cho target mobile (`android`/`ios`) và desktop — ngoài Playwright; thuộc module target
  tương ứng.
- Thay đổi hợp đồng tool của `qa-runner-mcp` (Rust) hay `crates/qa-core-py/contracts/ipc.schema.json`.
- UI Configuration Center mới cho cờ (dùng màn settings hiện có của M-020) và tự động bật/tắt cờ
  theo lịch.
- Lưu trữ/nén/upload video ra dịch vụ ngoài; gửi video cho LLM.
- Thay đổi `case_set_hash`, `build_sha` hay quy tắc tái dùng `PASS` của `resume` (xem OD-2).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng cục bộ (Q-04) — kỹ sư QA | owner | Bật/tắt `evidence.video.enabled` qua settings M-015 (project scope); xem manifest/báo cáo; không RBAC nhiều người |
| `CampaignService` + runner wiring | write | Đọc cờ, bật ghi video cho case trình duyệt, ghi `.webm` vào bundle qua `EvidenceStore` |
| `EvidenceStore` | write | Ghi file + `manifest.json` dưới evidence root (Q-07); từ chối segment/link không an toàn |
| Playwright suite (tiến trình con) | write | Chỉ ghi `.webm` vào thư mục `record_video_dir` được cấp cho case |
| Model/LLM | none | Không gọi LLM, không phán verdict từ video |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| Setting `evidence.video.enabled` | `(key, scope, scope_id)` | `type=bool`, `default=false`, `secret=false` |
| `manifest.json` entry `video` | `path` (tương đối trong case dir) | `kind="video"`, `sha256`, `size`, `created_at` |
| File `.webm` trong bundle | `<evidence_root>/<project_id>/<run_id>/<case_id>/<tên>.webm` | Nội dung do Playwright ghi; hash khớp manifest |
| Thư mục ghi tạm video | theo run/case | Bị xoá sau khi đã ghi vào bundle |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-17 | `evidence.video.enabled` là bool, mặc định `false` (opt-in); thiếu/sai kiểu/đọc lỗi ⇒ coi như `false` (fail closed) | AC-55, AC-56 | review §4.4 "cờ `evidence.video.enabled` (opt-in) trong settings (M-015)"; quy ước opt-in Phụ lục P9 |
| BR-18 | Video chỉ áp dụng cho case trình duyệt (Playwright) khi cờ bật; khi cờ tắt không có nhánh browser nào trong profile bằng chứng — luật legacy theo payload giữ nguyên (`command` ⇒ `PROCESS_EVIDENCE_KINDS` = `log`); profile của case `desktop`/`android`/`ios`/tiến trình không đổi kể cả khi cờ bật | AC-56, AC-59 | review §4.4 "bật Playwright `record_video_dir` khi chạy" |
| BR-19 | Khi cờ bật, profile case trình duyệt là `V2_KINDS + ("video",)` và muốn `PASS` phải có entry `video` hợp lệ (`size > 0`, `sha256` khớp) trong bundle; thiếu/rỗng/hỏng ⇒ `incomplete` ⇒ `UNKNOWN` [derived] | AC-58, AC-60 | M-013 BR-16/NFR-3 (SCR-2) + review §4.4 |
| BR-20 | Video ghi vào bundle qua `EvidenceStore` theo layout Q-07 `<root>/<project_id>/<run_id>/<case_id>/`; mọi quy tắc chống thoát đường dẫn (segment, symlink) và hash manifest áp dụng nguyên vẹn | AC-57, AC-60 | Q-07; `app/evidence/store.py` (M-21) |

## Testing Strategy

(populated by qa stage)
