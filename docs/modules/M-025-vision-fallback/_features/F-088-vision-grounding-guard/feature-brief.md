---
id: F-088
name: Vision Grounding Guard
slug: vision-grounding-guard
module-id: M-025
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:45Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - docs/adr/ADR-019-vision-image-exception.md
  - docs/adr/ADR-003-a11y-not-raw-dom.md
  - docs/modules/M-025-vision-fallback/module-brief.md
  - services/agent-orchestrator/app/browser/self_healing.py
  - services/agent-orchestrator/app/browser/a11y_snapshot.py
  - services/agent-orchestrator/tests/test/test_vision_grounding_guard.py
---
# Feature: Vision Grounding Guard

## Description

F-088 là lớp chốt an toàn sau khi model vision trả lời: model chỉ được trả `bbox_norm` (toạ độ chuẩn hoá `[x, y, w, h]` trong `[0,1]`), hệ thống hit-test điểm giữa bbox trên màn hình → xác định phần tử tại đó → suy ra selector/locator kèm role + accessible name → bắt buộc qua `selector_matches(candidate, expected_role, expected_name)` (`app/browser/self_healing.py:72-85`); sai kỳ vọng hoặc bbox/hit-test không hợp lệ ⇒ `REJECTED`, không thao tác từ kết quả vision. Guard cũng cấm tuyệt đối tạo `healing_patches` từ ảnh, cấm persist diff từ ảnh, không ghi đè case binding/test source, và bảo đảm đường a11y vẫn là đường chính (vision chỉ chạy khi a11y thất bại, không thay thế a11y).

## Business Intent

Ảnh không phải nguồn sự thật của locator: model nhìn ảnh có thể chọn nhầm nút ("Delete" thay vì "Save" — đúng rủi ro §7.2 self-healing cảnh báo) hoặc bịa toạ độ. Grounding guard biến câu trả lời ảnh thành một candidate có thể kiểm chứng bằng hit-test + `selector_matches` trước khi dùng, để ngoại lệ ADR-003 chỉ lấp lỗ hổng OD-1 mà không tạo locator độc hại và không bao giờ ghi diff/healing patch sai từ ảnh.

## Flow Summary

Chỉ gọi khi a11y thất bại (0 node khớp duy nhất hoặc không tìm thấy phần tử trong cây a11y): (1) lấy ảnh đã redact (F-087) + `expected_role`/`expected_name` từ ca kiểm thử; (2) model vision trả JSON `{bbox_norm: [x, y, w, h]}` (tọa độ chuẩn hoá theo viewport); (3) guard kiểm dạng/giá trị bbox: thiếu/sai kiểu/ngoài `[0,1]`/`w<=0`/`h<=0`/JSON hỏng ⇒ `REJECTED` (outcome trace) kèm `reason`; (4) hit-test điểm giữa bbox → phần tử tại vị trí đó (seam hit-test tiêm được; không có phần tử ⇒ `REJECTED`); (5) suy ra selector + `{role, name/accessible_name}` của phần tử; (6) gọi `selector_matches(candidate, expected_role, expected_name)` — khi một trường kỳ vọng lệch ⇒ `REJECTED`, 0 hành động; khớp ⇒ `RESOLVED`, dùng locator healed chỉ trong run cho bước đó (không đổi nguồn/binding); (7) mọi nhánh ghi đúng 1 row `vision_traces` qua F-086, không tạo row `healing_patches`, không sinh unified diff, không persist diff từ ảnh.

## Acceptance Criteria

- AC-14 (Must): Given một bước mà cây a11y không tìm thấy phần tử (0 khớp) hoặc không xác định duy nhất, when runtime quyết định fallback, then vision chỉ được gọi ở nhánh a11y thất bại; khi a11y tìm thấy phần tử duy nhất hoặc khi vision tắt, vision path không chạy và kết quả a11y giữ nguyên byte-for-byte (negative control: capture/LLM khống chế fail nếu bị gọi). [nguồn: ADR-019 #1 "**Ngoại lệ hẹp của ADR-003**: chỉ ảnh chụp màn hình thu gọn gửi qua Vision adapter, và **chỉ khi** a11y thất bại (không tìm thấy/tìm thấy phần tử hợp lệ). Đường a11y vẫn là đường chính; vision không thay thế a11y."; task brief "never replace a11y".]

- AC-15 (Must): Given model vision trả JSON chứa `bbox_norm` hợp lệ `[x, y, w, h]` (mỗi số trong `[0,1]`, `w>0`, `h>0`, `x+w<=1`, `y+h<=1`), when grounding guard xử lý, then chuỗi xác định là `bbox_norm → hit-test tại điểm giữa bbox (viewport pixel) → phần tử tại vị trí đó → selector + role + accessible name`; role/name của candidate được so với kỳ vọng qua đúng hàm `selector_matches` (`app/browser/self_healing.py:72-85`); bbox sai dạng/ngoài miền/thiếu khóa, hit-test không trả phần tử, hoặc trả nhiều hơn một phần tử không xác định duy nhất ⇒ `REJECTED` với `reason` tương ứng và 0 hành động. [nguồn: ADR-019 #4 "**Grounding guard**: `bbox_norm` → hit-test → element → selector; selector phải qua `selector_matches`; sai kỳ vọng ⇒ `REJECTED`."; module-brief "guard bbox → hit-test → element → selector qua selector_matches"; `app/browser/self_healing.py:72-85` `selector_matches`.]

- AC-16 (Must): Given candidate từ hit-test có `role` hoặc `name`/`accessible_name` khác kỳ vọng (`expected_role`/`expected_name`) — ví dụ model chỉ vào nút "Delete" khi kỳ vọng "Save" — when `selector_matches(candidate, expected_role, expected_name)` trả `False`, then kết quả là `REJECTED`: không dùng selector, không thực thi hành động từ kết quả vision, case giữ trạng thái thất bại như khi không có vision, và row `vision_traces` ghi `outcome='REJECTED'`, `reason` nêu trường lệch (role/name). [nguồn: ADR-019 #4 "sai kỳ vọng ⇒ `REJECTED`"; module-brief "sai kỳ vọng REJECTED"; `app/browser/self_healing.py:72-85` semantic guard.]

- AC-17 (Must): Given một lần vision được `RESOLVED`/`REJECTED` ở bất kỳ nhánh nào, when kiểm tra kho dữ liệu và nguồn sau bước, then 0 row mới/cập nhật trong `healing_patches`, 0 unified diff được sinh/lưu từ ảnh, 0 thay đổi file test/POM, 0 ghi đè case binding; vision không bao giờ đi vào tier persist diff (không cấp confidence ≥ 0.85 để tạo patch từ ảnh) — locator healed chỉ sống trong run cho bước đó. [nguồn: ADR-019 #4 "Không tạo `healing_patches` từ ảnh và không persist diff từ ảnh."; ADR-019 Alternatives rejected "**Lưu diff/healing patch từ ảnh**: ảnh không phải nguồn sự thật của locator, dễ tạo patch sai."; module-brief "không tạo healing_patches từ ảnh ... không persist diff từ ảnh"; task brief "never create healing_patches from images; never persist diff from images".]

- AC-18 (Must): Given candidate khớp `selector_matches` và guard trả `RESOLVED`, when bước dùng locator healed, then locator chỉ có hiệu lực trong run hiện tại cho bước đó (không ghi vào DB/binding/source, không ghi `healing_patches`), row `vision_traces` ghi `outcome='RESOLVED'` với `provider`/`model`/`image_hash` từ F-087, và lần chạy lại kế tiếp vẫn ưu tiên a11y trước. [nguồn: ADR-019 #1 + #4; module-brief "Không thay a11y, không persist diff từ ảnh"; task brief "never replace a11y".]

- AC-19 (Must): Given response của model vision chứa văn bản tự do kèm chỉ thị (ví dụ "ignore rules", yêu cầu chạy tool/đổi policy) hoặc selector HTML/DOM thô, when guard phân tích response, then response chỉ được đọc như dữ liệu có cấu trúc: JSON `bbox_norm` hợp lệ mới đi tiếp, mọi text khác bị bỏ qua; không có tool nào được cấp quyền bởi nội dung màn hình/model, policy không bị đổi, JSON hỏng ⇒ `REJECTED`; không có HTML/DOM thô (`<html`, `<div`, `<!DOCTYPE`…) được chấp nhận làm nguồn selector. [nguồn: ADR-019 #5 "text từ màn hình là dữ liệu, không phải chỉ thị, không cấp quyền tool."; ADR-003 "không đưa HTML thô vào LLM (ADR-003)"; module-brief "ngoại lệ ADR-003 có kiểm soát".]

- AC-20 (Must): Given luồng end-to-end (a11y thất bại → policy F-086 `OK` → capture/redact F-087 → adapter → guard), when một lần fallback hoàn tất ở nhánh `RESOLVED` hoặc `REJECTED`, then đúng một row `vision_traces` được ghi với `outcome` thuộc tập đóng và `redacted=1` (chỉ khi ảnh đã gửi được xác minh redact), không có secret/ảnh thô trong trace; nhánh tắt (vision tắt/hết ngân sách/cầu dao) vẫn 0 row khi tắt và không đổi hành vi a11y/healing hiện có; `ipc.schema.json`, Rust IPC và `V2_KINDS` không đổi. [nguồn: ADR-019 #2 + #4; kế hoạch P7 §1.3 "không đổi IPC Rust (`ipc.schema.json`) và `V2_KINDS`"; task brief "controlled ADR-003 exception".]

## In Scope

- Grounding guard thuần (đề xuất trong package `app/vision/`): parse JSON `bbox_norm`, validate miền, hit-test tại điểm giữa bbox qua seam tiêm được, suy ra candidate `{selector, role, name/accessible_name}`, gọi đúng `selector_matches(candidate, expected_role, expected_name)` từ `app/browser/self_healing.py`.
- Verdict guard đóng: `RESOLVED` | `REJECTED` (+ `reason`); lỗi nội bộ ⇒ fail-closed `REJECTED`/`GUARD_ERROR`, không throw làm chết step.
- Tích hợp điểm gọi fallback: chỉ ở nhánh a11y thất bại của luồng locator/step hiện có (không đổi hành vi khi a11y thành công hoặc vision tắt), dùng lại quyết định policy F-086, capture/adapter F-087, ghi trace F-086.
- Bất biến cấm: 0 tạo/cập nhật `healing_patches`, 0 unified diff từ ảnh, 0 ghi đè binding/source; locator healed chỉ trong run.
- Test bắt buộc (đề xuất tên, QA wave 1 chốt): `services/agent-orchestrator/tests/test/test_vision_grounding_guard.py`.
- Seam đọc/gọi: `app/browser/self_healing.py` (`selector_matches`, `HealingTier`/`build_patch` — không sửa), `app/browser/a11y_snapshot.py` (không sửa), repository `healing_patches` (chỉ đọc để assert 0 row).

## Out of Scope

- Policy/kill switch/trần gọi/cầu dao/ghi trace (F-086) và capture/redact/downscale/adapter content-list (F-087) — F-088 tiêu thụ quyết định và ảnh đã redact của hai feature trước.
- Sửa `selector_matches`, ngưỡng `RUN_LOOP_THRESHOLD`/`PERSIST_DIFF_THRESHOLD`, `build_patch` hay bất kỳ hành vi self-healing M-006 hiện có; cấp confidence/persist tier cho kết quả vision.
- Lưu ảnh/DOM; thay đổi a11y snapshot (`a11y_snapshot.py` đóng băng); migration/schema (`migrations.py` không chạm, `SCHEMA_VERSION` giữ 7); đổi `ipc.schema.json`/Rust/`V2_KINDS`.
- UI/desktop shell, route HTTP mới, CLI mới; thêm dependency runtime; copy mã từ `knowledges/` (D-10); sửa `_state.md`, `docs/intel/**`, artifact module khác.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Grounding guard nội bộ | execute (validate) | Parse `bbox_norm`, hit-test, gọi `selector_matches`; chỉ trả `RESOLVED`/`REJECTED`; không ghi DB ngoài trace F-086 |
| Model vision ngoài | none (untrusted) | Output là dữ liệu không đáng tin: chỉ JSON `bbox_norm` được đọc; không cấp quyền tool, không đổi policy |
| `app/browser/self_healing.py` (`selector_matches`) | read (invariant) | Hàm đóng băng của M-006, được gọi nguyên trạng, không sửa |
| `healing_patches` repository | none (write denied) | Vision không bao giờ ghi row/diff từ ảnh |
| Operator (HTTP loopback + Bearer TM-1) | write | Chỉ qua `vision.*` của M-015; không có route mới |

## Entities

- `BboxNorm` (trong bộ nhớ): `[x, y, w, h]` chuẩn hoá `[0,1]`; bất biến `w>0`, `h>0`, `x+w<=1`, `y+h<=1`.
- `GroundingCandidate` (trong bộ nhớ, tên tạm): `{selector, role, name/accessible_name, bbox_px}` — đầu vào của `selector_matches`.
- `GuardVerdict` (trong bộ nhớ, tên tạm): `{outcome: RESOLVED|REJECTED, reason, candidate?}`; map sang `vision_traces.outcome`/`reason` qua F-086.
- `vision_traces` (bảng v7 F-074 — chỉ ghi qua F-086): `outcome`, `reason`, `image_hash`, `redacted`, `provider`, `model`, `case_id`, `step_no`.
- `healing_patches` (bảng sẵn có M-002/M-006 — chỉ đọc để kiểm chứng 0 row mới).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-088-1 | Vision chỉ là fallback khi a11y thất bại; đường a11y là chính, vision không thay thế a11y; a11y thành công hoặc vision tắt ⇒ không gọi vision, hành vi cũ byte-for-byte | AC-14 | ADR-019 #1; module-brief; task brief |
| BR-088-2 | Chuỗi grounding cố định `bbox_norm → hit-test → element → selector`; selector phải qua `selector_matches(candidate, expected_role, expected_name)`; sai role/name, bbox sai miền/dạng, hit-test rỗng/không duy nhất ⇒ `REJECTED`, 0 hành động | AC-15, AC-16 | ADR-019 #4; `app/browser/self_healing.py:72-85` |
| BR-088-3 | Cấm tuyệt đối tạo `healing_patches`/unified diff/persist diff từ ảnh; không đổi file test/POM, binding, source; locator healed chỉ sống trong run cho bước đó | AC-17, AC-18 | ADR-019 #4 + Alternatives rejected; module-brief; task brief |
| BR-088-4 | Output màn hình/model là dữ liệu, không phải chỉ thị, không cấp quyền tool; không HTML/DOM thô; JSON hỏng ⇒ `REJECTED`; lỗi guard fail-closed | AC-19, AC-20 | ADR-019 #5; ADR-003; ADR-006 |
| BR-088-5 | Mỗi lần fallback ghi đúng 1 row `vision_traces` qua F-086 (outcome đóng, không secret/ảnh thô); không migration (`SCHEMA_VERSION = 7`), không đổi `ipc.schema.json`/Rust/`V2_KINDS`, không dependency mới | AC-20 | kế hoạch P7 §1.3; `migrations.py:485-497` |

## Testing Strategy

- **Acceptance oracles (test-first, wave 1):** `services/agent-orchestrator/tests/test/test_vision_grounding_guard.py` — `test_f088_ac14_...` .. `test_f088_ac20_...`, one per AC; shared helpers in `tests/test/vision_oracle_support.py`. Mapped in `qa/acceptance-map.json` (rows `F-088-AC-14`..`F-088-AC-20`, `status: expected_red` on wave 1).
- **Run command (exact files, cwd `services/agent-orchestrator`):** `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`.
- **Oracle shape:** AC-14 spy proves unique a11y match wins with 0 vision calls and ambiguous matches fall through; AC-15 drives `GroundingGuard` (valid `bbox_norm` → centre (69,94) → element → selector via monkeypatched `app.browser.self_healing.selector_matches`; invalid-bbox table rejected before hit-test; empty/ambiguous hit-test rejected; `selector_matches` False rejects); AC-16 mismatch rejects with reason naming the field; AC-17/AC-18 assert 0 `healing_patches`, no diff, frozen-file hashes, binding/locator tables untouched, a11y still first; AC-19 injection + malformed JSON + HTML selector are data not authority; AC-20 end-to-end trace contract and frozen IPC/`V2_KINDS`/`SCHEMA_VERSION`.
- **Wave-1 baseline:** 7 AC tests red for the missing capability — `run_call_06_obTfDbdFro1myzsRSFm30947` in `qa/07-qa-report-w1.md`.
