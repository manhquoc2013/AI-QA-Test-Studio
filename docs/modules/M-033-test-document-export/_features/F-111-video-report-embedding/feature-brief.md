---
id: F-111
name: Video Evidence Report Embedding
slug: video-report-embedding
module-id: M-033
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:01:43Z
last-updated: 2026-12-23T03:05:38Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/report.py
  - services/agent-orchestrator/app/evidence/campaign_report.py
  - services/agent-orchestrator/tests/test/test_video_report_embedding.py
---
# Feature: Video Evidence Report Embedding

## Description

Feature này hoàn thiện phần hiển thị bằng chứng video trong hai báo cáo HTML cục bộ của M-013:
trang theo case (`report.html` do `app/evidence/report.py` sinh) và trang campaign
(`campaign-report.html` do `app/evidence/campaign_report.py` sinh). Khi bundle của case có entry
`video` hợp lệ trong `manifest.json` (do F-118 ghi, `sha256` + `size` khớp file thật), trang case
nhúng `<video controls>` trỏ tới file video tương đối trong bundle với MIME đúng và
Content-Security-Policy cho phép phát media cục bộ (vẫn chặn script và nguồn từ xa), kèm link tải
dự phòng; trang campaign đánh dấu/link video cho case có bằng chứng video. Bundle không có video
hợp lệ thì hai báo cáo giữ nguyên như trước, không sinh thẻ hỏng.

## Business Intent

Video là bằng chứng thấy được lỗi theo thời gian, nhưng bản `report.html` hiện tại có thẻ `<video>`
mà CSP `default-src 'none'` không có `media-src` nên trình duyệt chặn phát, `type` bị cứng
`video/webm`, và trang campaign không chỉ ra case nào có video. Hoàn thiện hai trang này để kỹ sư
QA mở báo cáo offline là xem/tải được video của đúng case, mà vẫn giữ cam kết báo cáo tự chứa,
không script, không gọi mạng.

## Flow Summary

Main: F-118 ghi video vào `<evidence_root>/<project_id>/<run_id>/<case_id>/` + entry
`kind="video"` trong `manifest.json` → `EvidenceStore.verify_bundle`/`verify_bundle_dir` chỉ trả
entry khớp `sha256` + `size` với tên file một segment → `render_bundle_report` dựng mục Video với
`<video controls>`, `<source src="<tên file tương đối>" type="<MIME theo đuôi>">` và link tải dự
phòng, CSP nới `media-src` cho media cùng bundle → `campaign_report` thêm link video trong ô Bằng
chứng của case có bundle video hợp lệ.

Alternate: bundle không có entry `video` (cờ `evidence.video.enabled` tắt, case không phải trình
duyệt, chưa ghi video) → không có mục Video/thẻ `<video>`; trang campaign không thêm link video.

Error: entry `video` có file thiếu/rỗng/`sha256` lệch, hoặc tên file không an toàn (`..`, `\`,
đường dẫn tuyệt đối, symlink ra ngoài case dir) → entry bị loại, báo cáo coi như không có video,
không sinh `<video>`/href hỏng, render không crash; manifest hỏng JSON → bỏ qua entry.

## Acceptance Criteria

- AC-7 (Must): Given bundle case đã verify có entry `kind="video"` hợp lệ (file tồn tại, `size` +
  `sha256` khớp), when `EvidenceStore.render_report` ghi `report.html`, then trang có mục Video với
  `<video controls>` và `<source src="<tên file tương đối một segment>" type="<MIME đúng đuôi:
  .webm → video/webm, .mp4 → video/mp4>">`; CSP của trang cho phép tải media cục bộ của chính
  bundle đó (không bị `default-src 'none'` chặn) trong khi vẫn cấm script và mọi origin từ xa.
  Nguồn: module-brief "nhúng <video> vào HTML report"; Phụ lục P9 dòng M-033
  "`app/evidence/report.py`".
- AC-8 (Must): Given `report.html` có mục Video, when mở offline trực tiếp từ đĩa (không mạng),
  then trình duyệt không chặn video bởi CSP của trang, phần tử `<video>` trỏ tới file video trong
  bundle và có link dự phòng tải cùng file để vẫn lấy được video khi codec không phát được; trang
  không chứa script và không phát sinh request ra ngoài (không URL `http(s)` cho asset).
  [derived: nguồn chỉ nêu nhúng `<video>`; điều kiện phát được offline + link dự phòng là hệ quả
  của F-047 AC-52 "self-contained, opens offline"]
- AC-9 (Must): Given bundle case KHÔNG có entry `video` hợp lệ (cờ tắt, case không phải trình
  duyệt, chưa ghi video, hoặc entry có file thiếu/rỗng/hash lệch), when render `report.html`, then
  trang không có mục Video, không có thẻ `<video>` và không có link tải trỏ tới file không tồn
  tại; phần trạng thái `complete`/`incomplete` và các mục Screenshot/Trace/Log giữ nguyên; render
  không ném lỗi. Nguồn: module-brief "chuẩn hóa video evidence (cờ evidence.video.enabled,
  record_video_dir, nhúng <video> vào HTML report)"; F-118 AC-56/AC-59.
- AC-10 (Must): Given campaign summary có các case, when `campaign_report.write` ghi
  `campaign-report.html`, then mỗi case có bundle video hợp lệ được đánh dấu/link video trong ô
  Bằng chứng trỏ tới video của chính case đó bằng đường dẫn tương đối an toàn (hoặc mở mục Video
  của case); case không có video hợp lệ giữ nguyên ô Bằng chứng như trước (không thêm link video
  hỏng); trang campaign vẫn không chứa script và không gọi mạng. [derived: Phụ lục P9 nêu
  `campaign_report.py` nhưng không nêu hình thức hiển thị]
- AC-11 (Must): Given `manifest.json` chứa tên file video không an toàn (chứa `..`, `\`, đường
  dẫn tuyệt đối, nhiều segment, symlink trỏ ra ngoài case dir, hoặc `<`/`"` trong tên), when render
  cả hai báo cáo, then giá trị đó không bao giờ xuất hiện trong `src`/`href` của HTML; mọi tên
  file hiển thị được HTML-escape; kết quả tương đương "không có video", render không crash, không
  đọc file ngoài bundle. Nguồn: Q-07; `app/evidence/store.py` SEC-M13-03 (AC-51/AC-54).

## In Scope

- Sửa `app/evidence/report.py`: CSP cho phép media cục bộ của bundle (giữ cấm script/remote), MIME
  `<source>` theo đuôi file, `<video controls>` + link tải dự phòng, bỏ mục Video khi không có
  entry `video` hợp lệ.
- Sửa `app/evidence/campaign_report.py`: đánh dấu/link video trong ô Bằng chứng của case có bundle
  video hợp lệ, dựa trên manifest/verify bundle.
- Dùng lại `verify_bundle_dir` (`app/evidence/store.py`) làm nguồn lọc entry; không đổi hợp đồng
  manifest v2.
- Test Python tại `services/agent-orchestrator/tests/test/` (feature test file do QA wave 1 viết
  test-first).

## Out of Scope

- Thu video (`evidence.video.enabled`, `record_video_dir`, ghi `.webm`) — M-013/F-118
  (BR-17..BR-20).
- Xuất tài liệu ISO 29119 (Markdown/DOCX/PDF/XLSX) — M-033/F-110.
- Video cho target desktop/android/ios; nhúng video vào tài liệu xuất của F-110.
- Tự chuyển mã/nén video, streaming/HLS, upload, gửi video cho LLM.
- Thay đổi bố cục/JSON `campaign-summary.json`, API route hiện có hay hợp đồng manifest v2.
- Mở báo cáo trong webview mới của app desktop — thuộc M-020.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng cục bộ (Q-04) — kỹ sư QA | owner | Mở `report.html`/`campaign-report.html` offline, xem/tải video |
| `EvidenceStore` (`verify_bundle`/`verify_bundle_dir`) | read | Lọc entry khớp hash + tên một segment trước khi đưa vào báo cáo |
| `report.py` / `campaign_report.py` | read | Chỉ đọc bundle + manifest; không ghi file bằng chứng, không gọi mạng |
| Model/LLM | none | Không gửi video/HTML cho LLM |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| Entry `video` trong `manifest.json` | trường `file` (một segment, tương đối) | `kind="video"`, `sha256`, `size` khớp file thật |
| File video trong bundle | `<case_dir>/<file>` | `.webm` (F-118) / `.mp4` — MIME theo đuôi |
| `report.html` theo case | `<case_dir>/report.html` | mục Video + CSP cho media cục bộ + link tải |
| `campaign-report.html` | `<root>/<project_id>/<campaign_id>/campaign-report.html` | ô Bằng chứng có link video cho case có video hợp lệ |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-5 | Chỉ hiển thị video khi entry `video` trong manifest đã verify (`sha256` + `size` khớp, tên một segment không thoát case dir); ngược lại coi như không có video | AC-9, AC-11 | `app/evidence/store.py` (SEC-M13-03); Q-07 |
| BR-6 | Báo cáo HTML tự chứa, mở offline: CSP chặn script và mọi nguồn từ xa, chỉ nới đúng mức cho media cục bộ trong bundle | AC-7, AC-8 | F-047 AC-52; review §4.4 |
| BR-7 | Việc nhúng video chỉ dựa vào entry manifest đã verify, không đọc cờ `evidence.video.enabled` (cờ chỉ điều khiển thu video ở F-118) [derived] | AC-7, AC-9 | module-brief; F-118 BR-17 |
| BR-8 | MIME của `<source>` suy từ đuôi file (`.webm` → `video/webm`, `.mp4` → `video/mp4`); đuôi khác bỏ thuộc tính `type` [derived] | AC-7 | `app/api/runs_router.py` (`.webm`/`.mp4` → video) |

## Testing Strategy

(populated by qa stage)
