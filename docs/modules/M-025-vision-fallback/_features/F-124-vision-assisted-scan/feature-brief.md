---
id: F-124
name: "Vision-Assisted Target Scan"
slug: vision-assisted-scan
module-id: M-025
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:11Z"
last-updated: "2026-12-23T00:00:00Z"
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md
  - docs/modules/M-025-vision-fallback/module-brief.md
  - docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/feature-brief.md
  - docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/feature-brief.md
  - docs/adr/ADR-019-vision-image-exception.md
  - docs/adr/ADR-020-pre-call-order.md
  - docs/adr/ADR-003-a11y-not-raw-dom.md
---

# Feature: Vision-Assisted Target Scan

## Description

F-124 nối cỗ máy vision đã có của M-025 — F-086 (chính sách/ngân sách/cầu dao), F-087 (chụp + redact + verify PNG) và F-088 (grounding guard) — vào hai luồng quét target: mobile (M-021/F-122) và desktop (M-022/F-123). Khi một state được quét có ít nhất một node tương tác enabled mà cây a11y không có accessible name (nút chỉ có icon, control tự vẽ, Compose/Flutter thiếu content-desc) — đúng nhóm node mà `build_element_model` bỏ qua vì `name` rỗng — hook của scan gọi vision-assist trong `app/vision/` để mô hình chỉ vào vùng tương tác trên ảnh đã redact. Guard chỉ chấp nhận một vùng khi tâm `bbox_norm` hit-test đúng một node tương tác enabled chưa có tên trong chính envelope `target-snapshot/1` của state đó, rồi gắn nhãn do mô hình đề xuất làm `name` cho một element bổ sung có `name_source="vision_assist"` và `review_flag=true` trong page của SiteModel. Vision không tạo element không có ref, không đổi tên node đã có tên a11y, không ghi `healing_patches`/diff, không thêm bảng/cột/setting key; tắt mặc định (`vision.enabled=false`) thì hai luồng quét giữ nguyên hành vi a11y thuần.

## Business Intent

Mục tiêu 2 "Tự quét Web/App/Mobile → bộ test": cây a11y của ứng dụng mobile/desktop bỏ sót các nút icon-only và control tự vẽ, khiến SiteModel và bộ test sinh ra thiếu đường đi và lệch độ phủ. Nối vision fallback hiện có vào bước quét bù được các node tương tác "vô hình với a11y" một cách có kiểm soát (grounding + ngân sách + redact), vẫn giữ cây a11y làm nguồn sự thật và để người kiểm duyệt thấy rõ element nào do vision gán nhãn.

## Flow Summary

Main: scan desktop (`scan_desktop_app`, F-123) hoặc scan mobile (F-122) gặp state có ≥1 node `clickable=true`, enabled, `name` rỗng, `bounds_px` diện tích > 0 → hook gọi vision-assist (chỉ khi `vision.enabled=true` và `vision.model_binding` không rỗng; mặc định tự gắn theo settings, caller có thể truyền assist tường minh) → `VisionPolicy` (F-086) đếm từ `vision_traces` với `run_id` = scan run, `case_id` = state key, `step_no` = 1 → chụp màn hình qua seam capture của target → `VisionCapturePipeline` (F-087) redact + verify + ép ≤ `vision.max_image_bytes` → gửi ảnh đã redact + tóm tắt cây a11y đã mask → mô hình trả JSON `{"regions":[{"bbox_norm":[x,y,w,h],"label":"..."}]}` → kiểm bbox/label → tâm bbox (px) hit-test theo `bounds_px` của các node trong envelope → đúng 1 node enabled + clickable + tên rỗng + chưa được gán ⇒ element bổ sung (`role` = role node, `name` = label đã mask, `name_source="vision_assist"`, `review_flag=true`, parser role+name của `build_element_model`) thêm sau các element a11y của page → 1 row `vision_traces` outcome `RESOLVED` → scan tiếp tục.

Alternate: state không có node tương tác chưa tên ⇒ 0 lời gọi, 0 row; `vision.enabled=false`/binding rỗng/settings lỗi ⇒ `VISION_DISABLED`, 0 capture, 0 row; nhiều region hợp lệ ⇒ tối đa 1 element/node (region hợp lệ đầu tiên thắng); region đạt và region bị từ chối trong cùng reply ⇒ chỉ region đạt thêm element.

Error: bbox sai/ngoài [0,1], label rỗng hoặc chứa HTML, JSON hỏng, chèn chỉ thị ⇒ region bị từ chối kèm lý do typed (không còn region nào ⇒ outcome `REJECTED`), không lỗi; hết ngân sách (`BUDGET_EXHAUSTED`), cầu dao mở (`CIRCUIT_OPEN`), model không có (`MODEL_UNAVAILABLE`), capture/redact/ảnh quá lớn/adapter/guard lỗi ⇒ đúng 1 row outcome tương ứng, 0 element, scan tiếp tục như quét a11y thuần.

## Acceptance Criteria

- AC-21 (Must): Given cấu hình mặc định (`vision.enabled=false`, `vision.model_binding` rỗng) hoặc settings store thiếu/lỗi, when scan desktop/mobile chạy qua state có node tương tác chưa có tên, then assist trả `VISION_DISABLED` với 0 lần chụp màn hình, 0 outbound call, 0 row `vision_traces` mới, và kết quả scan (pages, elements, flows, `criteria_json`, suite/case sinh ra) giống hệt quét a11y thuần của F-122/F-123; F-086/F-087/F-088 giữ nguyên hành vi và test xanh; 0 migration (`SCHEMA_VERSION` giữ nguyên = 10), 0 đổi `ipc.schema.json`/`V2_KINDS`/Rust, 0 setting key mới, 0 dependency runtime mới; mã mới nằm ở file mới trong `app/vision/` + hook nhỏ ở hàm quét `app/targets/`. [nguồn: phụ lục P9 §5 — "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9"; P9 §6.5 — "phạm vi `F-124` là nối vision hiện có vào luồng quét (có thể chủ yếu là file mới trong `app/vision/` + hook nhỏ ở `app/targets/`)"; P9 §4 — "`M-025/F-124` sau cả hai"]
- AC-22 (Must): Given `vision.enabled=true`, `vision.model_binding` không rỗng và một scan chạy được, when scan gặp state có ≥1 node `clickable=true`, enabled, `name` rỗng, diện tích `bounds_px` > 0, then assist thử đúng 1 lần cho state đó (state không có node như vậy: 0 lần gọi, 0 row); ảnh gửi đi là PNG đã qua `VisionCapturePipeline` (redact + verify + ≤ `vision.max_image_bytes`), kèm tóm tắt cây a11y đã mask, không kèm HTML thô và không kèm toạ độ các node cần dán nhãn; đúng 1 row `vision_traces` được ghi qua seam F-086 với `run_id` = scan run id, `case_id` = state key (url/state_hash của page), `step_no` = 1, `redacted` = 1, `image_hash` khác null, `outcome` thuộc tập đóng `VisionOutcome`. [nguồn: phụ lục P9 M-025/F-124 — "vision fallback (grounding/budget/redact hiện có) cho luồng quét mobile/desktop"; review kiến trúc 2026-12-22 §4.2 — "Android qua ADB/UIAutomator + vision fallback (M-025 đã có) — nghiệm thu end-to-end "quét app → SiteModel → sinh bộ test""]
- AC-23 (Must): Given reply của mô hình là JSON `{"regions":[{"bbox_norm":[x,y,w,h],"label":"..."}]}` với một `bbox_norm` hợp lệ ([0,1], w>0, h>0, x+w≤1, y+h≤1) mà tâm bbox (px, theo viewport = kích thước ảnh chụp) nằm trong `bounds_px` của đúng 1 node enabled + clickable + tên rỗng + chưa được gán nhãn trong envelope của state, when assist xử lý, then sinh đúng 1 element bổ sung cho page đó: `ref` = `@<sid>:eN` của node (chỉ provenance), `role` = role node, `name` = label đã qua SecretMasker + bỏ markup + ≤ 80 ký tự, `name_source="vision_assist"`, `review_flag=true`, `locators` theo ladder role+name của `build_element_model`, `bbox_px` = bounds node; element được thêm SAU các element a11y của page, lưu cùng SiteModel và vào suite sinh từ page đó; row `vision_traces` có outcome `RESOLVED`. [nguồn: phụ lục P9 M-025/F-124 — "vision fallback (grounding/budget/redact hiện có) cho luồng quét mobile/desktop"; AGENTS.md — "**DOM rút gọn bằng Accessibility Tree**, không đưa HTML thô vào LLM (ADR-003)."]
- AC-24 (Must): Given reply chứa region mà tâm bbox nằm ngoài mọi node, hoặc nằm trong >1 node tương tác enabled (ambiguous), hoặc node trúng đã có accessible name, hoặc 2 region cùng trỏ 1 node, hoặc `bbox_norm` sai/ngoài [0,1], hoặc `label` rỗng/chứa thẻ HTML, when assist xử lý, then region đó bị từ chối kèm lý do typed và không có element nào được thêm, đổi tên hay xoá; node đã có tên a11y giữ nguyên role/name; vùng không có node trong envelope không bao giờ thành element (không có ref để act); không còn region nào đạt ⇒ outcome `REJECTED`, page giữ nguyên các element a11y. [nguồn: AGENTS.md — "**DOM rút gọn bằng Accessibility Tree**, không đưa HTML thô vào LLM (ADR-003)."; phụ lục P9 M-025/F-124 — "vision fallback (grounding/budget/redact hiện có) cho luồng quét mobile/desktop"]
- AC-25 (Must): Given reply của mô hình chứa selector CSS/HTML, chữ bao ngoài JSON, JSON hỏng, hoặc chỉ thị đổi chính sách/quyền công cụ, when assist phân tích, then mọi thứ ngoài object JSON `regions` (mỗi item chỉ `bbox_norm` số + `label` văn bản thuần) bị coi là dữ liệu và bỏ qua/từ chối; 0 row `healing_patches`, 0 diff, 0 thay đổi settings/policy/quyền công cụ, 0 exception ném vào scan; label lưu lại chỉ là văn bản đã mask và không bao giờ được hiểu là selector. [nguồn: AGENTS.md — "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)."; phụ lục P9 M-025/F-124 — "vision fallback (grounding/budget/redact hiện có)"]
- AC-26 (Must): Given assist gặp hết ngân sách (`vision.max_calls_per_run`/`vision.max_calls_per_step`), cầu dao mở sau `vision.close_after_fail` thất bại liên tiếp, model không có, capture lỗi, redact lỗi, ảnh vượt trần không nén được, adapter hoặc guard lỗi, when scan chạy, then mỗi lần thử đã vào ghi đúng 1 row `vision_traces` với outcome tương ứng trong tập đóng (`BUDGET_EXHAUSTED`/`CIRCUIT_OPEN`/`MODEL_UNAVAILABLE`/`CAPTURE_FAILED`/`REDACTION_FAILED`/`IMAGE_TOO_LARGE`/`ADAPTER_ERROR`/`GUARD_ERROR`; kill switch thì 0 row), assist không ném lỗi vào scan, state đó có 0 element bổ sung và scan hoàn tất với kết quả a11y thuần (các state khác không bị ảnh hưởng). [nguồn: phụ lục P9 M-025/F-124 — "vision fallback (grounding/budget/redact hiện có) cho luồng quét mobile/desktop"; `app/vision/outcomes.py:12-57`]
- AC-27 (Must): Given envelope của state chứa giá trị nhạy cảm (API key/JWT/password) trong text/name và có ảnh màn hình cần chụp, when assist chạy, then request outbound, row `vision_traces`, kết quả scan, SiteModel đã lưu và suite sinh ra chứa 0 secret thô và 0 byte ảnh gốc/ảnh chụp (chỉ `image_hash`), text/name đi qua `SecretMasker` thành placeholder `[REDACTED_*]`, label do mô hình trả về cũng được mask trước khi lưu, log chỉ chứa metadata an toàn (outcome, số region, `image_hash`), và 0 mã copy từ `knowledges/` (D-10). [nguồn: phụ lục P9 §5 — "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù); D-10 chỉ đọc `knowledges/`"; AGENTS.md — "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)."]

## In Scope

- Seam vision-assist mới trong `app/vision/` (file mới, tên do designer chốt; gợi ý `scan_assist.py`): nhận envelope `target-snapshot/1` đã mask + capture seam + client model + settings, trả danh sách element bổ sung và bản tóm tắt (`proposed`, `accepted`, `rejected` theo lý do, `outcome`).
- Reuse nguyên hành vi F-086 (`VisionPolicy`, `vision_traces`), F-087 (`VisionCapturePipeline` redact/verify/cap, `mask_vision_text`), F-088 (luật `bbox_norm` + hit-test + fail-closed) và `SecretMasker`; không sửa hành vi các seam này.
- Luật "node chưa có tên": node enabled + `clickable=true` + `name` rỗng/sau strip rỗng + diện tích `bounds_px` > 0 — nhóm node mà `build_element_model` bỏ qua (`app/explorer/element_model.py:143-145`); đây là điều kiện kích hoạt assist cho một state.
- Hook nhỏ ở hai hàm quét: `scan_desktop_app` (`app/targets/desktop.py`, F-123) và hàm quét mobile của F-122 (`app/targets/android.py` / `core.py` — tuỳ F-122 chốt): tham số assist tuỳ chọn, mặc định tự gắn assist theo `read_vision_settings` (fail-closed), không truyền/không bật ⇒ hành vi y hệt F-122/F-123.
- Gắn element bổ sung vào page của SiteModel (sau các element a11y) với `name_source="vision_assist"`, `review_flag=true`, `source="vision_assist"`, `bbox_px`; tóm tắt assist nằm trong kết quả scan và metadata page đã lưu.
- Capture seam cho scan: hàm chụp màn hình của target (Android `adb screencap`, desktop screenshot tool) do caller/adapter cấp, injectable; không có ⇒ outcome `CAPTURE_FAILED`, scan tiếp tục.
- Test mới (fixture envelope + ảnh PNG + fake client + capture giả), không cần thiết bị/mạng.

## Out of Scope

- Sửa `app/vision/{fallback,grounding,capture,policy,redact,settings,outcomes,png_codec}.py` (F-086/F-087/F-088 đã released); chỉ gọi lại công khai của chúng.
- Element cho vùng không có node trong envelope (không có ref để `act(snapshot_id, ref, action)`); OCR/đọc chữ; vision trong luồng web (M-010/F-105) hay quét bảo mật (M-024); vision gán nhãn lúc chạy test (healing F-085/F-089 ở M-006/M-013 giữ nguyên).
- Sửa `app/storage/migrations.py` (không bảng/cột mới; `SCHEMA_VERSION` không đổi), `app/settings/registry.py` (không key mới), `app/explorer/*`, `app/generator/*`, `app/schemas/test_artifact.py`, `apps/**`, `crates/**`, `ipc.schema.json`.
- UI duyệt element `review_flag` (M-020), sinh thêm case từ coverage-gap (M-035/F-107), sửa đổi SiteModel/flow graph ngoài việc thêm element bổ sung vào page.
- Thêm dependency runtime; copy mã `knowledges/` (D-10); đổi policy/binding của vision fallback.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / tester | execute (local) | Bật `vision.enabled=true` + `vision.model_binding` cho project; chạy scan desktop/mobile; thấy element `review_flag=true` để kiểm duyệt |
| Scan flow (F-123 `scan_desktop_app`, F-122 scan mobile) | invoke (local) | Gọi vision-assist cho state có node tương tác chưa tên; nhận assist tường minh hoặc mặc định theo settings; không gọi khi `vision.enabled=false` |
| Vision scan assist (`app/vision/scan_assist.py`) | orchestrate (local, opt-in) | Dùng `VisionPolicy`, `VisionCapturePipeline`, `SecretMasker`, `vision_traces`; trả element bổ sung + tóm tắt; không ghi locator/healing patch |
| Vision model (qua LLM adapter, binding `vision.model_binding`) | external (untrusted input) | Chỉ nhận ảnh đã redact + cây a11y đã mask; chỉ trả `bbox_norm` + `label` văn bản; mọi trả lời là dữ liệu, không có thẩm quyền |
| Anonymous network caller | none | Không thêm route mạng/API/CLI; assist chỉ gọi model đã cấu hình nội bộ |

## Entities

- `target-snapshot/1` envelope (M-021/F-074): `nodes[{ref, role, name, depth, parent_ref, clickable, enabled, bounds_px}]`, `truncated`, `snapshot_id`, `target_kind` — input của assist; ref `@<sid>:eN` chỉ provenance.
- `vision_traces` row (v7, F-086): `run_id`, `case_id`, `step_no`, `provider`, `model`, `image_hash`, `redacted`, `outcome` (tập đóng `VisionOutcome`), `reason`.
- Vùng đề xuất (`region`): `{bbox_norm:[x,y,w,h], label}` từ mô hình, hoặc bị từ chối `{bbox_norm?, reason}` (`invalid_bbox`, `empty_label`, `html_label`, `hit_test_empty`, `hit_test_ambiguous`, `name_present`, `duplicate_target`).
- Element bổ sung (`AssistedElement`): `page_url`, `ref` (provenance), `role`, `name` = label đã mask, `name_source="vision_assist"`, `review_flag=true`, `source="vision_assist"`, `bbox_px`, `locators` (ladder role+name), `ordinal` (sau element a11y).
- `ScanAssistResult`: `outcome` (tập đóng), `elements[]`, `rejected[]`, `summary{proposed, accepted, rejected, calls, image_hash}`.
- `vision_traces` đếm ngân sách: identity dùng cho scan là `run_id` = scan run id, `case_id` = state key (url hoặc `state_hash` của page), `step_no` = 1.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-124-1 | Opt-in & fail-closed: chỉ chạy khi `vision.enabled=true` và `vision.model_binding` không rỗng; tắt/rỗng/settings lỗi ⇒ `VISION_DISABLED`, 0 capture, 0 outbound, 0 row; chỉ dùng 6 key `vision.*` sẵn có, không thêm setting key | F-124 | phụ lục P9 §5; `app/vision/settings.py:14-55`; F-086 AC-1..AC-3 |
| BR-124-2 | Điều kiện kích hoạt: assist thử tối đa 1 lần cho mỗi state chỉ khi envelope có ≥1 node enabled + `clickable=true` + `name` rỗng + diện tích `bounds_px` > 0 ("node tương tác chưa tên"); không có ⇒ 0 lời gọi | F-124 | `app/explorer/element_model.py:143-145`; `app/targets/android.py:120-133`; `app/targets/desktop.py:290-294`; mặc định của BA |
| BR-124-3 | Ngân sách/cầu dao/trace dùng nguyên F-086: đếm từ `vision_traces` (không bộ đếm trong bộ nhớ) với `run_id`=scan run, `case_id`=state key, `step_no`=1; mỗi lần thử đã vào ghi đúng 1 row outcome thuộc tập đóng; kill switch 0 row; ảnh không bao giờ lưu, chỉ `image_hash` | F-124 | phụ lục P9 M-025/F-124 "budget/redact hiện có"; `app/vision/policy.py:1-6`; `app/vision/outcomes.py:12-57`; identity: mặc định BA |
| BR-124-4 | Grounding chấp nhận: `bbox_norm` hợp lệ; tâm bbox (px, theo kích thước ảnh chụp) nằm trong `bounds_px` của đúng 1 node enabled + `clickable=true` + `name` rỗng + chưa được gán; mỗi node tối đa 1 element, region hợp lệ đầu tiên thắng; ngược lại bị từ chối kèm lý do | F-124 | ADR-019; F-088 luật `bbox_norm`/hit-test (`app/vision/grounding.py`); `app/targets/android.py:130`; mặc định của BA |
| BR-124-5 | A11y là nguồn sự thật: không đổi tên/xoá node đã có accessible name; không tạo element không có ref trong envelope; `name` lấy từ label mô hình phải qua `SecretMasker`, bỏ markup (thẻ HTML ⇒ từ chối), ≤ 80 ký tự; element mang `name_source="vision_assist"`, `review_flag=true`, `source="vision_assist"` | F-124 | AGENTS.md ADR-003/KB-006; F-088; ADR-019 |
| BR-124-6 | Trả lời mô hình là dữ liệu không thẩm quyền: chỉ JSON `regions` (`bbox_norm` số + `label` văn bản thuần) được xét; selector/HTML/chỉ thị/JSON hỏng bị bỏ; 0 `healing_patches`, 0 diff, 0 đổi policy/settings/quyền | F-124 | F-088 AC-19; ADR-006; phụ lục P9 M-025/F-124 |
| BR-124-7 | Cô lập lỗi & bất biến phạm vi: assist không bao giờ ném lỗi vào scan (mọi lỗi thành outcome typed, 0 element cho state đó); không migration (`SCHEMA_VERSION` = 10), không đổi `ipc.schema.json`/Rust/`V2_KINDS`, không key/dependency mới; F-086..F-088 giữ nguyên; hook mặc định tắt ⇒ hành vi F-122/F-123 không đổi | F-124 | phụ lục P9 §4/§6.5, §5; `app/storage/migrations.py:39`; `app/targets/desktop.py`/`android.py` scan (F-122/F-123) |
| BR-124-8 | Zero-leak: chỉ ảnh đã redact (F-087, `redacted=1`) + cây a11y đã mask ra ngoài; 0 secret thô/0 byte ảnh trong trace, kết quả scan, SiteModel, suite, log; D-10 không copy `knowledges/` | F-124 | AGENTS.md KB-006/ADR-006; ADR-019; phụ lục P9 §5 |

## Testing Strategy

(populated by qa stage)

## Sources

- `docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md` — hàng `M-025/F-124` ("`app/vision/*` + hook target: vision fallback (grounding/budget/redact hiện có) cho luồng quét mobile/desktop"), mục tiêu 2, §4 (`M-025/F-124` sau cả hai), §5 (opt-in/zero-leak/D-10), §6.5 (file mới `app/vision/` + hook nhỏ `app/targets/`).
- `reports/AI-QA-Test-Studio-6748236e4895/ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md` §4.2 (dòng Mobile, Desktop, Đầu ra chung).
- `docs/modules/M-025-vision-fallback/module-brief.md`; F-086/F-087/F-088 briefs (`app/vision/fallback.py`, `grounding.py`, `capture.py`, `policy.py`, `outcomes.py`, `settings.py`).
- `docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/feature-brief.md` (AC-13..AC-19; BR-6/BR-7); `docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/feature-brief.md` (chưa có AC tại thời điểm BA — tên hàm scan mobile chờ F-122).
- `services/agent-orchestrator/app/targets/{envelope.py,android.py:83-146,desktop.py:250-300,core.py}`, `app/explorer/element_model.py:143-145`, `app/settings/registry.py`; `docs/adr/ADR-003, ADR-006, ADR-019, ADR-020`; AGENTS.md.
