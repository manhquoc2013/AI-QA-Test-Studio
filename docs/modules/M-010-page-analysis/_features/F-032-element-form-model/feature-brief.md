---
id: F-032
name: Element &amp; Form Model
slug: element-form-model
module-id: M-010
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:07Z
last-updated: 2026-12-09T03:23:08Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/element_model.py
  - services/agent-orchestrator/tests/test/test_explorer_element_model.py
  - services/agent-orchestrator/tests/explorer/test_element_form_fixture.py
---
# Feature: Element &amp; Form Model

## Description

`app/explorer/element_model.py` biến snapshot của mỗi trang thành mô hình element/form: với mọi phần tử hiển thị tương tác được (`textbox`, `combobox`, `checkbox`, `radio`, `slider`, `file`, `button`, `link`) nó lưu `role`, `name` (accessible name), `required`, `pattern`, `maxlength`, `input_type`, `options`, và danh sách locator xếp theo độ ổn định: role + name → label → `data-testid` → `id` → CSS path. Một locator chỉ được coi là ổn định khi nó resolve tới đúng một phần tử và vẫn resolve sau khi trang render lại; khi hai phần tử chia sẻ cùng role + name (hoặc không có locator duy nhất) mô hình gắn `ambiguous=true` và `review_flag=true` thay vì chọn bừa. Phần tử ẩn (`display:none`, `type=hidden`, `aria-hidden=true`) không vào mô hình, nên "mọi input hiển thị" không bị đếm sai.

## Business Intent

Sinh test cần locator bền và thuộc tính ràng buộc thật: locator role + name sống sót qua đổi CSS, còn `required`/`pattern`/`maxlength` là nguyên liệu trực tiếp cho case biên ở M-011. Đánh cờ mơ hồ thay vì đoán giúp pipeline không sinh test "mò" trỏ sai phần tử — một lớp lỗi tốn kém nhất khi chạy suite dài.

## Flow Summary

Main: `snapshot(page)` từ F-030 → lọc phần tử hiển thị và tương tác được → với mỗi phần tử: đọc role + accessible name + thuộc tính ràng buộc → sinh locator theo thứ tự ưu tiên → kiểm tra duy nhất bằng cách đếm match → chọn locator ổn định đầu tiên, lưu phần còn lại làm dự phòng. Alternate: nhiều locator cùng ổn định → giữ danh sách, `stable=true`, dùng cái đầu. Error: không có locator duy nhất → `ambiguous=true` + `review_flag=true`, vẫn ghi element với `stable=false`; form không có input hiển thị → danh sách rỗng, không lỗi; DOM thiếu `name` và label → dùng text/placeholder, ghi `name_source` để truy vết.

## Acceptance Criteria

- AC-1 (Must): Given 3 fixture form (đăng nhập, đăng ký, tìm kiếm), when dựng element model, then 100% input hiển thị có `role`, `name` khác rỗng và ≥ 1 locator được đánh `stable=true`. Nguồn: plan §2 P1 F-032 "Mọi input hiển thị có role+name+≥1 locator ổn định"; cổng "test trên 3 fixture form".
- AC-2 (Must): Given fixture form khai báo `required`, `pattern`, `maxlength`, `type` và `select` có options, when dựng mô hình, then các giá trị này được trích đúng cho từng phần tử (không thiếu, không gán chéo giữa hai field). Nguồn: "trích required/pattern/maxlength".
- AC-3 (Must): Given hai phần tử cùng `role` + `name` (hoặc một phần tử không có locator duy nhất), when dựng mô hình, then cả hai mang `ambiguous=true` và `review_flag=true`, không phần tử nào được tự động chọn làm đại diện. Nguồn: "mơ hồ bị đánh cờ".
- AC-4 (Must): Given locator `stable=true` của một field, when trang được render lại (reload) và mô hình dựng lần hai, then locator đó resolve đúng cùng phần tử ở cả hai lần. Nguồn: [derived: định nghĩa "ổn định" — sống qua render lại, không chỉ đúng một lần].
- AC-5 (Must): Given fixture form có input ẩn (`type=hidden`, `display:none`) và một trang không có input nào, when dựng mô hình, then input ẩn không xuất hiện trong mô hình và trang không input trả danh sách rỗng không lỗi. Nguồn: [derived: "input hiển thị" loại trừ phần tử ẩn; edge empty].

## In Scope

- `app/explorer/element_model.py`: trích role/name/thuộc tính ràng buộc/options, sinh và kiểm tra locator, đánh cờ mơ hồ.
- Thứ tự ưu tiên locator (role+name → label → `data-testid` → `id` → CSS path) và kiểm tra duy nhất.
- 3 fixture form dùng làm cổng.

## Out of Scope

- Bắt API (F-033), dựng edge/flow (F-034), lưu DB (F-035).
- Sinh locator XPath tuyệt đối hay locator theo vị trí (`nth-child`) làm lựa chọn chính.
- Sinh test/case từ mô hình — M-011.
- Vision/OCR để nhận phần tử không có trong a11y tree — open decision OD-1.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Crawler F-031 / adapter F-030 | provider | Cấp snapshot a11y cho mỗi trang |
| Element model F-032 | producer | Xuất `ElementModel` cho F-034, F-035 |
| F-034 / F-035 / M-011 | consumer | Dùng locator + thuộc tính ràng buộc |
| QA/CI | verifier | Chạy cổng trên 3 fixture form |

## Entities

- `ElementModel {page_url, elements[], ambiguous_count, review_flags[]}`.
- `Element {role, name, name_source, required, pattern, maxlength, input_type, options[], locators[], stable, ambiguous, review_flag}`.
- `Locator {strategy: role|label|testid|id|css, value, unique, priority}`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-032-BR-1 | Mọi input hiển thị phải có role + name + ≥ 1 locator ổn định | element model | plan §2 P1 F-032 |
| F-032-BR-2 | Locator ưu tiên role+name, rồi label, `data-testid`, `id`, CSS; không dùng XPath tuyệt đối | locator builder | [derived: bền qua đổi CSS, khớp ADR-003 a11y-first] |
| F-032-BR-3 | Mơ hồ phải bị đánh cờ (`ambiguous`, `review_flag`), không tự chọn đại diện | element model | plan §2 P1 F-032 |
| F-032-BR-4 | Phần tử ẩn không vào mô hình | element model | [derived: cụm "input hiển thị"] |
| F-032-BR-5 | `required`/`pattern`/`maxlength` giữ nguyên giá trị DOM, không chuẩn hoá lại | element model | plan §2 P1 F-032 |

## Testing Strategy

Cổng: `python -m pytest services/agent-orchestrator/tests/explorer/test_element_form_fixture.py -q` trên 3 fixture form (HTML tĩnh + snapshot tất định). Negative control: thêm field thứ ba trùng role+name → AC-3 fail nếu không đánh cờ; đổi CSS một field → AC-1 fail nếu locator chọn theo CSS path; bỏ `maxlength` khỏi mô hình → AC-2 fail. 0 `pytest.skip`: cả 3 form đều tĩnh, không có lý do skip. Đề xuất của BA; QA wave 1 chốt.
