---
id: F-047
name: Evidence v2 & Optimizer
slug: evidence-v2-optimizer
module-id: M-013
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:43Z
last-updated: 2026-12-09T10:21:01Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evidence/store.py
  - services/agent-orchestrator/app/evidence/report.py
  - services/agent-orchestrator/app/agents/optimizer.py
  - services/agent-orchestrator/tests/test/test_f047_evidence_v2.py
  - services/agent-orchestrator/tests/test/test_f047_optimizer.py
---
# Feature: Evidence v2 & Optimizer

## Description

Evidence bundle v2 nâng manifest hiện có (đã có `kind`/`path`/`sha256`/`size`) lên bộ artefact đủ để
một người ngoài tái hiện lỗi mà không cần mở lại trình duyệt: `screenshot`, `trace`, `video`, kèm
`log` và `a11y` khi có, mỗi entry mang `sha256` khớp file thật. Trên nền đó, feature sinh một báo cáo
HTML **tự chứa** — mở bằng `file://` khi ngắt mạng vẫn xem được verdict từng case và bằng chứng của
nó. `Optimizer` trả lời câu hỏi còn lại của người chạy: với ngân sách thời gian hữu hạn, tập case nhỏ
nhất nào vẫn đủ để kết luận? Nó trả về `{selected, deferred}` tất định, không bao giờ loại một case
chưa PASS khỏi `selected`.

## Business Intent

Bằng chứng là thứ biến một kết luận đỏ thành việc có thể sửa. Nếu bundle thiếu trace/video, kỹ sư
không tái hiện được lỗi; nếu báo cáo cần mạng hay cần server, nó không mở được trong môi trường khách
hàng và trở thành bằng chứng chết. Song song đó, chạy lại toàn bộ suite cho mọi thay đổi làm vòng phản
hồi chậm — Optimizer giữ lại đúng phần cần chạy để một campaign ngắn vẫn có kết luận trung thực.

## Flow Summary

Main: một case chạy xong → `EvidenceStore.record` ghi ảnh chụp, trace, video, log, a11y → kiểm
tính đầy đủ của bộ artefact bắt buộc → sinh `report.html` nhúng ảnh dạng data URI và trace/video theo
đường dẫn tương đối trong bundle → `Optimizer` đọc lịch sử verdict của campaign gần nhất → trả
`{selected, deferred}` kèm lý do cho từng case bị hoãn.

Alternate: môi trường không bật video/trace ⇒ bundle được đánh dấu theo loại artefact thực có và
`report.html` ghi rõ artefact nào thiếu [derived: nguồn chỉ nêu bundle phải có trace/video/screenshot;
cách ghi nhận khi môi trường tắt là do BA chốt].

Error: artefact **thuộc profile** của case thiếu hoặc `sha256` lệch ⇒ bundle `incomplete` kèm danh sách
thiếu, và case đó phải ghi `verdict='UNKNOWN'` — không giữ `PASS`; Optimizer không có lịch sử verdict ⇒
trả toàn bộ case là `selected` (không đoán).

## Acceptance Criteria

- AC-51 (Must): Given một lượt chạy có bằng chứng trình duyệt, when bundle được ghi, then
  `manifest.json` có entry `kind` `screenshot`, `trace`, `video` (kèm `log`), mỗi entry có
  `sha256` + `size`, và mọi file tồn tại trên đĩa với hash khớp giá trị trong manifest. Nguồn: plan §2
  P4 F-047 "Manifest có trace/video/screenshot + `sha256`".
- AC-52 (Must): Given một bundle hoàn chỉnh, when mở `report.html` qua `file://` với mạng bị ngắt,
  then báo cáo hiển thị verdict từng case và bằng chứng của nó mà không có tham chiếu `http(s)://`
  ra ngoài và không tài nguyên cục bộ nào bị thiếu (ảnh nhúng data URI, trace/video theo đường dẫn
  tương đối trong bundle). Nguồn: plan §2 P4 F-047 "báo cáo HTML tự chứa" + cổng "mở báo cáo".
- AC-53 (Must): Given lịch sử verdict của campaign gần nhất, when `Optimizer` chọn suite, then trả
  `{selected, deferred}` với mọi case có verdict khác `PASS` nằm trong `selected`, `selected` là tập
  con của tập case được yêu cầu, và cùng input cho cùng kết quả (tất định); có ít nhất một case `PASS`
  tái dùng được thì `selected` nhỏ hơn tập đầy đủ [derived: nguồn chỉ nói "chọn suite tối thiểu";
  định nghĩa "tối thiểu" = không bỏ case chưa PASS do BA chốt]. Nguồn: plan §2 P4 F-047 "chọn suite
  tối thiểu".
- AC-54 (Must): Given một case vừa chạy xong trên đường chạy thật, when bước kiểm bundle chạy **trước
  khi ghi kết quả**, then bundle được đánh giá theo profile của case — `browser` đòi `screenshot` +
  `trace` + `video` + `log`, `process` (case không chạy trình duyệt) đòi `log`; kind thuộc
  profile mà thiếu hoặc `sha256` lệch ⇒ `incomplete` kèm danh sách thiếu và case phải ghi
  `verdict='UNKNOWN'`, không được `PASS`; kind ngoài profile là vắng-theo-thiết-kế, không tính là
  thiếu. Cổng này áp lúc ghi; `resume` tái dùng `PASS` theo BR-3, không đọc lại bundle. Nguồn: plan §2
  P4 F-047 cổng "kiểm manifest"; SEC-M13-02 (SCR-2, 2026-12-09).

## In Scope

- `services/agent-orchestrator/app/evidence/store.py`: thêm loại artefact v2, bước kiểm tính đầy đủ,
  sinh `report.html` tự chứa.
- `services/agent-orchestrator/app/agents/optimizer.py` (mới): chọn suite tối thiểu từ lịch sử verdict.
- `services/agent-orchestrator/tests/test_evidence_v2.py`, `tests/test_optimizer.py` (mới).
- `qa-runner-mcp` chỉ ở mức đường dẫn artefact (`evidence_dir`); không đổi hợp đồng tool của nó.

## Out of Scope

- Chụp trace/video thật trong trình duyệt (thuộc binding Playwright của M-006); feature này tiêu thụ
  artefact đã có và bảo đảm manifest/báo cáo đúng.
- Sửa verdict (F-053), heal (F-045), phân nhãn (F-046).
- Lưu trữ/nén bundle dài hạn, upload bundle lên dịch vụ ngoài, UI xem báo cáo trong app.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư QA (người dùng) | owner | Mở `report.html`, đọc bằng chứng, chọn chạy tiếp phần `deferred` |
| `EvidenceStore` | write | Ghi file dưới evidence root (Q-07); từ chối segment không an toàn |
| `Optimizer` | read | Đọc lịch sử verdict; không ghi DB, không gọi LLM |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| `manifest.json` | `path` | `kind`, `sha256`, `size`, `created_at` |
| `report.html` | đường dẫn trong case dir | nhúng dữ liệu, không tham chiếu mạng |
| `execution_runs` | `id` | `verdict`, `build_sha` (input của Optimizer) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-16 | Bundle v2 phải mở offline: manifest có `screenshot`/`trace`/`video` kèm `sha256`, báo cáo HTML tự chứa | AC-51, AC-52 | plan §2 P4 F-047 + điều kiện ra "báo cáo có trace + video/screenshot" |
| BR-3 | Case `PASS` chỉ tái dùng được khi cùng `build_sha` và `case_set_hash`; còn lại phải chạy lại | AC-53 | M-008 BR-3; spec §11 GĐ3 |
| BR-15 | Không có bằng chứng đầy đủ thì không được coi là bằng chứng PASS | AC-54 | plan §2 P4 F-046/F-047 |
| BR-4 | `build_sha` NULL hoặc unresolved ⇒ `UNKNOWN`, không được dùng để tái dùng kết quả | AC-53 | M-008 BR-4 |

## Testing Strategy

`tests/test_evidence_v2.py`: ghi đủ bộ artefact rồi đọc lại manifest, verify `sha256` từng file; bundle
thiếu `trace` bị đánh `incomplete`; `report.html` không chứa chuỗi `http://`/`https://` và mở được ở
chế độ offline (assert trên nội dung HTML + mọi `src` là data URI hoặc đường dẫn tương đối tồn tại).
`tests/test_optimizer.py`: lịch sử có 30 `PASS` + 20 lỗi ⇒ `selected` chứa đủ 20 lỗi và nhỏ hơn 50;
không có lịch sử ⇒ `selected` bằng toàn bộ; hai lần chạy cùng input cho cùng thứ tự.
