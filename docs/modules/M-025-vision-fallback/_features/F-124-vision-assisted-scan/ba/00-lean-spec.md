---
module: M-025
feature: F-124
stage: engineering-business-analyst
output: lean
source: "phu-luc-P9-dang-ky-module-feature.md (M-025/F-124, mục tiêu 2, §4, §5, §6.5); module-brief M-025; F-086/F-087/F-088 briefs; F-123 brief; review kiến trúc 2026-12-22 §4.2; TRI-1797929801218-4563"
features: F-124
depends-on: M-021/F-122; M-022/F-123; M-025/F-086..F-088; M-015
---

# Lean Spec — F-124 Vision-Assisted Target Scan (M-025, vision-assisted-scan)

## Scope & Non-Goals
In: seam vision-assist mới trong `app/vision/` (file mới, gợi ý `scan_assist.py`) + hook nhỏ ở hàm quét desktop (`scan_desktop_app`, `app/targets/desktop.py`, F-123) và mobile (F-122): với state có ≥1 node enabled + `clickable=true` + `name` rỗng + diện tích `bounds_px` > 0, gọi vision theo policy/capture/redact/grounding hiện có (F-086/F-087/F-088), chấp nhận region khi tâm `bbox_norm` hit-test đúng 1 node tương tác chưa tên, thêm element bổ sung (`name_source="vision_assist"`, `review_flag=true`) sau element a11y của page, lưu cùng SiteModel và đi vào suite sinh từ page đó.
Out: sửa hành vi `app/vision/{fallback,grounding,capture,policy,redact,settings,outcomes,png_codec}.py`; element cho vùng không có node trong envelope (không có ref để act); OCR/đọc chữ; vision cho web (M-010/F-105), DAST (M-024), healing lúc chạy (M-006/M-013); sửa `migrations.py` (`SCHEMA_VERSION` = 10), `settings/registry.py` (key mới), `explorer/*`, `generator/*`, `test_artifact.py`, `apps/**`, `crates/**`, `ipc.schema.json`; UI duyệt `review_flag` (M-020); coverage-gap (M-035/F-107); dependency runtime mới; copy `knowledges/` (D-10).

## Actors & Flows
Actors: local user/tester (bật `vision.enabled=true` + `vision.model_binding`, chạy scan, duyệt element `review_flag=true`); scan flow F-123/F-122 (gọi assist, nhận assist tường minh hoặc mặc định theo settings); vision scan assist `app/vision/scan_assist.py` (orchestrate qua `VisionPolicy`, `VisionCapturePipeline`, `SecretMasker`, `vision_traces`); vision model qua LLM adapter theo binding (nguồn không tin cậy, chỉ trả `bbox_norm` + `label`); anonymous network caller (none).
Main: scan gặp state có node tương tác chưa tên → `read_vision_settings` (fail-closed) → `VisionPolicy` đếm từ `vision_traces` (`run_id`=scan run, `case_id`=state key, `step_no`=1) → capture seam → redact/verify/ép ≤ `vision.max_image_bytes` → gửi ảnh đã redact + cây a11y đã mask → model trả `{"regions":[{"bbox_norm":[...],"label":"..."}]}` → kiểm bbox/label → tâm bbox (px, theo kích thước ảnh chụp) hit-test theo `bounds_px` → đúng 1 node enabled + clickable + tên rỗng + chưa gán ⇒ element bổ sung (`role` node, `name` = label đã mask, `name_source="vision_assist"`, `review_flag=true`, `locators` ladder role+name, `bbox_px`) thêm sau element a11y → 1 row `vision_traces` `RESOLVED` → scan tiếp tục.
Alternate: state không có node tương tác chưa tên ⇒ 0 lời gọi, 0 row; `vision.enabled=false`/binding rỗng/settings lỗi ⇒ `VISION_DISABLED`, 0 capture, 0 row, kết quả scan y hệt F-122/F-123; nhiều region hợp lệ ⇒ tối đa 1 element/node, region đạt đầu tiên thắng; region đạt lẫn bị từ chối trong cùng reply ⇒ chỉ region đạt thêm element.
Error: bbox sai/ngoài [0,1], label rỗng/HTML, JSON hỏng, chèn chỉ thị ⇒ region bị từ chối kèm lý do typed (không còn region nào ⇒ `REJECTED`), không lỗi; `BUDGET_EXHAUSTED`/`CIRCUIT_OPEN`/`MODEL_UNAVAILABLE`/`CAPTURE_FAILED`/`REDACTION_FAILED`/`IMAGE_TOO_LARGE`/`ADAPTER_ERROR`/`GUARD_ERROR` ⇒ 1 row outcome tương ứng (kill switch 0 row), 0 element cho state đó, assist không ném lỗi vào scan, scan hoàn tất với kết quả a11y thuần.

## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng | Unhappy-path · edge |
|---|---|---|---|---|
| F-124 Vision-Assisted Target Scan | AC-21..AC-27 (Must) | file mới `app/vision/scan_assist.py` (+ tên designer chốt); hook `app/targets/desktop.py`, `app/targets/android.py`/`core.py` (theo F-122); test mới `tests/test/test_vision_scan_assist.py` | opt-in trước capture/outbound; grounding hit-test 1 node; 1 row `vision_traces`/lần thử; 0 migration/key/dependency | boundary (tắt mặc định, state không có node chưa tên, bbox biên), error (12 outcome đóng, hit-test rỗng/ambiguous, node đã có tên, trùng node), empty (0 region đạt ⇒ `REJECTED`, 0 element), leak (secret trong text/label/ảnh → `[REDACTED_*]`, chỉ `image_hash`), injection (selector/HTML/chỉ thị bị bỏ) |

## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Opt-in & fail-closed: chỉ chạy khi `vision.enabled=true` + `vision.model_binding` không rỗng; tắt/rỗng/settings lỗi ⇒ `VISION_DISABLED` 0 capture/0 outbound/0 row; dùng 6 key `vision.*` sẵn có, 0 key mới | P9 §5; `app/vision/settings.py:14-55`; F-086 AC-1..AC-3 |
| BR-2 | Kích hoạt: tối đa 1 lần thử/state khi envelope có ≥1 node enabled + `clickable=true` + `name` rỗng + diện tích `bounds_px` > 0; không có ⇒ 0 lời gọi, 0 row | `app/explorer/element_model.py:143-145`; `app/targets/android.py:120-133`; `app/targets/desktop.py:290-294`; mặc định BA |
| BR-3 | Ngân sách/cầu dao/trace nguyên F-086: đếm từ `vision_traces` (`run_id`=scan run, `case_id`=state key, `step_no`=1), mỗi lần thử đã vào 1 row outcome tập đóng, kill switch 0 row, ảnh chỉ lưu `image_hash` | P9 M-025/F-124 "budget/redact hiện có"; `app/vision/policy.py:1-6`; `outcomes.py:12-57`; identity: mặc định BA |
| BR-4 | Grounding chấp nhận: `bbox_norm` hợp lệ; tâm bbox (px, theo kích thước ảnh chụp) trong `bounds_px` của đúng 1 node enabled + clickable + tên rỗng + chưa gán; 1 element/node, region hợp lệ đầu thắng; còn lại bị từ chối kèm lý do | ADR-019; F-088 (`app/vision/grounding.py`); `targets/android.py:130`; mặc định BA |
| BR-5 | A11y là nguồn sự thật: không đổi tên/xoá node đã có name; không element không ref; label qua `SecretMasker`, bỏ markup (thẻ HTML ⇒ từ chối), ≤ 80 ký tự; element `name_source="vision_assist"`, `review_flag=true`, `source="vision_assist"` | AGENTS.md ADR-003/KB-006; F-088; ADR-019 |
| BR-6 | Trả lời model là dữ liệu không thẩm quyền: chỉ JSON `regions` (`bbox_norm` số + `label` văn bản thuần) được xét; selector/HTML/chỉ thị/JSON hỏng bị bỏ; 0 `healing_patches`, 0 diff, 0 đổi policy/settings/quyền | F-088 AC-19; ADR-006; P9 M-025/F-124 |
| BR-7 | Cô lập lỗi & bất biến phạm vi: assist không ném lỗi vào scan; 0 migration (`SCHEMA_VERSION` = 10), 0 đổi `ipc.schema.json`/Rust/`V2_KINDS`, 0 key/dependency mới; F-086..F-088 giữ nguyên; hook tắt mặc định ⇒ F-122/F-123 y hệt | P9 §4/§5/§6.5; `migrations.py:39` |
| BR-8 | Zero-leak: chỉ ảnh đã redact (F-087, `redacted=1`) + cây a11y đã mask ra ngoài; 0 secret thô/0 byte ảnh trong trace, kết quả scan, SiteModel, suite, log; D-10 không copy `knowledges/` | AGENTS.md KB-006/ADR-006; ADR-019; P9 §5 |

## NFRs
| ID | Quality characteristic | Requirement | Target | Source |
|---|---|---|---|---|
| NFR-1 | Performance / bounded | Không có node chưa tên ⇒ 0 outbound, 0 capture; mỗi scan run ≤ `vision.max_calls_per_run` (mặc định 5) lời gọi model, ≤ 1 lần/state | 0 call khi không kích hoạt; `calls ≤ max_calls_per_run` | BR-1/BR-2/BR-3; `settings.py:21-34` |
| NFR-2 | Security / zero-leak | Request outbound chỉ gồm ảnh đã redact + a11y đã mask, không HTML thô, không toạ độ node cần dán nhãn; 0 secret thô/0 byte ảnh trong trace, kết quả scan, SiteModel, suite | leak-scan 0; 0 byte ảnh lưu; `redacted=1` | KB-006/ADR-006; ADR-003; ADR-019; BR-8 |
| NFR-3 | Reliability / isolation | Mọi lỗi assist thành outcome typed trong tập đóng, không exception vào scan, scan luôn hoàn tất với kết quả a11y thuần cho state lỗi | 0 unhandled exception; 1 row/lần thử đã vào | BR-3/BR-7; AC-26 |
| NFR-4 | Compatibility / regression | Tắt mặc định: kết quả scan desktop/mobile trên cùng fixture giống hệt F-122/F-123; test F-086..F-088 và F-122/F-123 xanh; ruff + `check_layers.py` xanh; `SCHEMA_VERSION` = 10 | 0 test hiện có đỏ; exit 0 ruff/check_layers | P9 §5; BR-1/BR-7 |

## Constraints & Data / Permission Boundaries
- Chỉ ghi file mới trong `app/vision/` + hook nhỏ ở hàm quét `app/targets/` (sau F-122 và F-123) + test mới; dùng nguyên `app/vision/*` hiện có qua API công khai, `app/targets/{envelope,errors,core}.py`, `app/explorer/element_model.py`, `app/security/secret_masker.py`.
- Không migration (`SCHEMA_VERSION` = 10), không bảng/cột/key mới; 1 local user, không auth/RBAC (Q-04); không thêm route mạng/CLI/API; element bổ sung nằm trong `project_id` của scan và chảy vào suite qua generator hiện có, không ghi locator/healing patch.
- Không lưu ảnh chụp/raw tree/secret; `act` vẫn chỉ nhận ref `@<sid>:eN`; BA chỉ ghi tài liệu trong feature folder (`feature-brief.md`, `ba/00-lean-spec.md`), không sửa mã nguồn/`docs/intel/**`/`_state.md`.

## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Hình dạng hook: tham số `vision_assist` tuỳ chọn + mặc định tự gắn theo `read_vision_settings`, hay scan luôn tự dựng assist | Tham số tuỳ chọn (mặc định `None` ⇒ đọc settings, fail-closed); caller truyền tường minh cho test | engineering-solution-designer |
| OD-2 | Tên hàm scan mobile + file chủ của F-122 (`[CẦN BỔ SUNG: tên hàm scan mobile của M-021/F-122]` — brief F-122 chưa được BA điền) | Áp cùng hook cho hàm quét mà F-122 chốt trong `app/targets/{android,core}.py` | F-122 design + engineering-solution-designer |
| OD-3 | Chuẩn hoá `case_id` state key (`page.url` hay `state_hash`) và `step_no` | `case_id` = state key ổn định của page, `step_no` = 1 | engineering-solution-designer |
| OD-4 | Trần số region/1 reply, độ dài label, và ngôn ngữ label | Tối đa 20 region, label ≤ 80 ký tự, giữ nguyên ngôn ngữ model trả (không dịch) | engineering-solution-designer / owner sản phẩm |
| OD-5 | Capture seam cho desktop (screenshot tool nào, opt-in thế nào) khi tool không có | Caller cấp capture; thiếu ⇒ `CAPTURE_FAILED`, scan tiếp tục | engineering-solution-designer + F-123 |
