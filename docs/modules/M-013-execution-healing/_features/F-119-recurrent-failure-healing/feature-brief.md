---
id: F-119
name: Recurrent Failure Self-Healing
slug: recurrent-failure-healing
module-id: M-013
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:02:01Z
last-updated: 2026-12-22T09:43:49Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/recurrent_healer.py
  - services/agent-orchestrator/app/agents/runner_healer.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/tests/test/test_f119_recurrent_failure_healing.py
---
# Feature: Recurrent Failure Self-Healing

## Description

Khi một case `FAIL` liên tiếp ≥ N lượt với cùng một nguyên nhân (mặc định N=3 [derived], xem BR-21/OD-1),
`RunnerHealer` phân loại lỗi lặp thành một trong ba nhãn `locator` / `logic` / `data` kèm `evidence_ref`
của bundle bằng chứng lượt `FAIL` mới nhất. Lỗi `locator` được chuyển nguyên trạng sang đường
self-healing hai ngưỡng đã có của F-045/F-046 (0.65/0.85, `max_attempts`). Lỗi `logic` sinh một đề xuất
unified diff sửa `steps` của case (chỉ rõ `step_no`); lỗi `data` sinh đề xuất cập nhật `test_data`
(chỉ rõ khoá). Cả hai đề xuất được ghi thành dòng `healing_patches` với `approval_status=PENDING_APPROVAL`
— mở rộng `healing_patches` sang patch bước/dữ liệu chứ không chỉ selector — còn verdict của lượt chạy
giữ `FAIL` và case chưa bị sửa cho tới khi người duyệt chấp thuận. Feature đóng lỗ hổng của mục tiêu 6:
self-healing hiện tại chỉ chữa lỗi locator nên lỗi lặp do bước test hoặc dữ liệu test sai cứ lặp lại mãi.

## Business Intent

Một case sai bước test hoặc dùng dữ liệu test cũ sẽ lặp `FAIL` qua nhiều campaign, đốt thời gian chạy
và token mà không có lối thoát. F-119 biến chuỗi lỗi lặp đó thành đề xuất cụ thể để kỹ sư QA duyệt một
lần, thay vì tự ý sửa test (có thể che lỗi sản phẩm thật — M-013 BR-14) hay phớt lờ lỗi lặp. Ghi đề xuất
vào `healing_patches` tận dụng quy trình duyệt và bằng chứng hiện có của M-006/F-045, giữ nguyên nguyên
tắc không tự áp dụng patch.

## Flow Summary

Main: case `FAIL` trong campaign run → `RunnerHealer` đọc các lượt `execution_runs` gần nhất của case →
thấy ≥ N lượt `FAIL` liên tiếp cùng chữ ký lỗi [CẦN BỔ SUNG: ngưỡng N và định nghĩa "cùng nguyên nhân"] →
đọc bundle bằng chứng lượt mới nhất (verify `sha256`) → phân loại `locator` / `logic` / `data` kèm
`evidence_ref` → `locator`: chuyển đường heal F-045/F-046 cũ; `logic`: đề xuất unified diff `steps` +
`step_no`; `data`: đề xuất cập nhật khoá `test_data` → ghi đúng một dòng `healing_patches` loại tương ứng,
`PENDING_APPROVAL` → verdict lượt chạy vẫn `FAIL` → kỹ sư QA duyệt/từ chối qua API `healing_patches`
hiện có.

Alternate: chuỗi không đủ điều kiện (dưới N lượt `FAIL` liên tiếp, có `PASS` xen giữa, hoặc hai lượt
`FAIL` khác chữ ký) ⇒ không phân loại, không sinh patch; `locator` ⇒ không sinh patch bước/dữ liệu,
hành vi F-045 (HEALED ≥0.65, diff ≥0.85 `PENDING_APPROVAL`) giữ nguyên; đã có patch `PENDING_APPROVAL`
cùng (case, chữ ký, loại) ⇒ không tạo dòng trùng.

Error: bundle lượt `FAIL` mới nhất thiếu/đọc lỗi/hash lệch hoặc lỗi không quy được về đúng một nhãn ⇒
fail closed, không phân loại, không ghi `healing_patches` (như F-046 `insufficient_evidence`); đề xuất
rỗng hoặc sai đích (`step_no`/khoá `test_data` không tồn tại) ⇒ từ chối, không ghi dòng; lỗi ghi ⇒
không để dòng dở.

## Acceptance Criteria

- AC-61 (Must): Given một case có 3 lượt chạy `FAIL` liên tiếp gần nhất với cùng chữ ký lỗi (cùng
  nguyên nhân đã chuẩn hoá), when `RunnerHealer` chạy xong lượt mới nhất, then kết quả heal của case
  trả về đúng một bản phân loại lỗi lặp với nhãn ∈ {`locator`, `logic`, `data`} gắn `run_id` mới nhất và
  dẫn ít nhất một `evidence_ref` resolve được từ bundle lượt đó. [derived: nguồn không chốt N, không
  định nghĩa "cùng nguyên nhân" và không nói bản phân loại được trả ở đâu — BA chốt N=3, chữ ký lỗi
  chuẩn hoá theo F-046, trả trong kết quả heal; xem OD-1] Nguồn: review §4.6 "khi một case fail ≥ N lần
  liên tiếp cùng nguyên nhân → phân loại lỗi (locator / logic / data)".
- AC-62 (Must): Given chuỗi lỗi bị ngắt — ít hơn 3 lượt `FAIL` liên tiếp, hoặc có một `PASS` trong 3
  lượt gần nhất, hoặc hai lượt `FAIL` liên tiếp khác chữ ký lỗi — when `RunnerHealer` chạy xong, then
  không trả về bản phân loại lỗi lặp và không tạo dòng `healing_patches` nào. [derived: biên của "liên
  tiếp cùng nguyên nhân"] Nguồn: review §4.6 "khi một case fail ≥ N lần liên tiếp cùng nguyên nhân".
- AC-63 (Must): Given lỗi lặp được phân loại `locator`, when healer xử lý, then nó chuyển tiếp sang
  đường self-healing hiện có của F-045/F-046 không đổi tham số hay hành vi — ngưỡng 0.65/0.85
  (`RUN_LOOP_065`/`PERSIST_DIFF_085`), `max_attempts`, patch vẫn `PENDING_APPROVAL` — và không tạo
  patch `steps` hay `test_data`. Nguồn: review §4.6 "locator → self-healing hiện có"; Phụ lục P9
  "locator → healing hiện có".
- AC-64 (Must): Given lỗi lặp được phân loại `logic`, when healer đề xuất, then nó ghi đúng một dòng
  `healing_patches` loại `logic` nhắm vào `steps` của case (chỉ ra `step_no` bị sửa + unified diff phần
  thân `steps`) với `approval_status=PENDING_APPROVAL`; dòng này liệt kê được qua `list_healing_patches`
  và chuyển trạng thái được qua `set_healing_patch_status`; verdict của lượt chạy giữ nguyên `FAIL` và
  `steps`/payload của case chưa bị sửa trước khi người duyệt chấp thuận. Nguồn: review §4.6 "logic →
  đề xuất diff sửa `steps` (mở rộng `healing_patches` sang patch bước test, không chỉ locator)".
- AC-65 (Must): Given lỗi lặp được phân loại `data`, when healer đề xuất, then nó ghi đúng một dòng
  `healing_patches` loại `data` nhắm vào `test_data` của case (chỉ ra khoá `test_data` + giá trị/diff
  đề xuất) với `approval_status=PENDING_APPROVAL`; dòng này liệt kê và chuyển trạng thái được qua API
  `healing_patches` hiện có; verdict của lượt chạy giữ nguyên `FAIL` và `test_data` đã lưu không đổi
  trước khi người duyệt chấp thuận. Nguồn: review §4.6 "data → đề xuất cập nhật `test_data`"; Phụ lục
  P9 "logic/data → đề xuất patch bước/dữ liệu (mở rộng `healing_patches`)".
- AC-66 (Must): Given bundle bằng chứng của lượt `FAIL` mới nhất thiếu, không đọc được hoặc `sha256`
  lệch, hoặc lỗi không quy được về đúng một trong ba nhãn, when phân loại chạy, then không trả về bản
  phân loại và không ghi dòng `healing_patches` nào (fail closed, không đoán). [derived: M-013 BR-15
  "không bằng chứng ⇒ `insufficient_evidence`, không đoán"] Nguồn: review §4.6 "phân loại lỗi
  (locator / logic / data)"; M-013 BR-15.
- AC-67 (Must): Given đã có một patch `PENDING_APPROVAL` loại `logic`/`data` cho cùng (case, chữ ký
  lỗi, loại), when case `FAIL` lại và được phân loại lại cùng loại với cùng chữ ký, then không tạo thêm
  dòng `healing_patches` trùng; các dòng patch loại mới không làm đổi hình dạng hay hành vi của dòng
  patch `locator` cũ. [derived: nguồn nói "đề xuất" mỗi lỗi lặp — BA chống nhân bản dòng và giữ tương
  thích additive với M-006/F-021] Nguồn: Phụ lục P9 "logic/data → đề xuất patch bước/dữ liệu (mở rộng
  `healing_patches`)".

## In Scope

- Phát hiện lỗi lặp trong `RunnerHealer` (`app/agents/runner_healer.py`): chuỗi `FAIL` liên tiếp cùng
  chữ ký lỗi, gắn lượt `execution_runs` mới nhất.
- Phân loại `locator` / `logic` / `data` kèm `evidence_ref` resolve được từ bundle bằng chứng; fail
  closed khi thiếu/hỏng/mơ hồ.
- `locator` → đường self-healing hiện có của F-045/F-046 không đổi tham số hay hành vi.
- `logic` → đề xuất unified diff sửa `steps` (chỉ `step_no`); `data` → đề xuất cập nhật `test_data`
  (chỉ khoá).
- Ghi đề xuất thành dòng `healing_patches` `PENDING_APPROVAL`, mở rộng kho dữ liệu/API `healing_patches`
  additive để phân biệt loại patch và đích (chi tiết cột: OD-2; DDL chỉ đi qua bước v9→v10 của
  `M-002/F-106`).
- Chống trùng patch `PENDING_APPROVAL` theo (case, chữ ký, loại); giữ nguyên hình dạng/hành vi dòng
  `locator` cũ.
- Test Python tại `services/agent-orchestrator/tests/test/` (feature test do QA wave 1 viết test-first).

## Out of Scope

- Ghi pattern lỗi lặp vào learning store (`memory/`) và tối ưu vòng sau — thuộc `M-035/F-116`
  (`app/learning/`); F-119 chỉ phát phân loại/đề xuất ở phía thực thi.
- Tự áp dụng patch `logic`/`data` đã `APPLIED` vào `test_cases.steps`/`test_data` hay file test/POM
  (xem OD-4).
- UI duyệt patch / màn hình gợi ý (`M-007`, `M-020/F-121`).
- Thay đổi ngưỡng confidence 0.65/0.85, `max_attempts` hay luồng heal locator của F-045.
- Sửa `app/storage/migrations.py` — chỉ `M-002/F-106` được chạm (bước v9→v10).
- Lỗi hạ tầng / policy-blocked / timeout không bị phân loại thành `logic`/`data`; không thêm nhãn lỗi
  sản phẩm mới.
- `app/learning/*` và mọi DDL ngoài bước v9→v10.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng cục bộ (Q-04) — kỹ sư QA | owner | Duyệt/từ chối patch qua API `healing_patches` hiện có; không RBAC nhiều người |
| `RunnerHealer` | write | Phát hiện chuỗi lỗi lặp, phân loại, ghi đề xuất `healing_patches` `PENDING_APPROVAL`; không sửa case/file nguồn |
| `Analyzer` / evidence bundle (F-046) | read | Nguồn `evidence_ref`, kiểm `sha256`; thiếu/hỏng ⇒ `insufficient_evidence` |
| `heal_provider` (model, seam như F-045) | none | Chỉ đề xuất nội dung sửa; không phán verdict, không tự áp patch, không ghi DB |
| `M-035/F-116` (learning) | none | Ngoài quyền ghi của F-119 — chỉ tiêu thụ phân loại/đề xuất sau này |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| Phân loại lỗi lặp | (`case_id`, `run_id`) | `label ∈ {locator, logic, data}`, `signature` (chữ ký lỗi chuẩn hoá), `evidence_refs[]` |
| `execution_runs` (hiện có, chỉ đọc) | `run_id` | `case_id`, `verdict`, `created_at`, `evidence_dir` |
| `healing_patches` (mở rộng additive) | `patch_id` | `run_id`, `case_id`, `patch_kind` (`locator`/`logic`/`data`), `target` (`step_no` hoặc khoá `test_data`), `unified_diff`, `approval_status=PENDING_APPROVAL` (cột cụ thể: OD-2) |
| `test_cases` (hiện có, chỉ đọc) | `case_id` | `steps[]` (`step_no`, `action`, `input_data`, `expected_result`), `test_data{}` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-21 | Lỗi lặp = cùng case `FAIL` ≥ N=3 lượt liên tiếp cùng chữ ký lỗi chuẩn hoá [CẦN BỔ SUNG: ngưỡng N và định nghĩa "cùng nguyên nhân"]; streak bị ngắt (PASS/khác chữ ký/thiếu lượt) ⇒ không phân loại, không patch | AC-61, AC-62 | review §4.6; Phụ lục P9 dòng F-119 |
| BR-22 | Phân loại ∈ {`locator`, `logic`, `data`}; `locator` → self-healing hiện có F-045/F-046 (0.65/0.85 không đổi); `logic`/`data` chỉ đề xuất dòng `healing_patches` `PENDING_APPROVAL`, không tự áp, không đổi verdict, không heal lỗi sản phẩm thành xanh | AC-63, AC-64, AC-65 | review §4.6; Phụ lục P9; M-013 BR-13, BR-14 |
| BR-23 | Mỗi phân loại/đề xuất dẫn `evidence_ref` resolve được từ bundle lượt `FAIL` mới nhất; thiếu/hash lệch/mơ hồ ⇒ `insufficient_evidence`, không đoán, không ghi patch | AC-61, AC-66 | M-013 BR-15 |
| BR-24 | Mở rộng `healing_patches` additive (loại patch + đích + diff); dòng mới luôn `PENDING_APPROVAL` khi insert và duyệt qua API hiện có; hình dạng/hành vi dòng `locator` cũ giữ nguyên; mọi DDL chỉ nằm trong bước v9→v10 của `M-002/F-106` | AC-64, AC-65, AC-67 | review §4.6; Phụ lục P9 §4; M-006/F-021 |
| BR-25 | Tối đa một patch `PENDING_APPROVAL` cho mỗi (case, chữ ký lỗi, loại `logic`/`data`); lỗi lặp lại y hệt không sinh dòng trùng | AC-67 | [derived từ "đề xuất patch" + M-006 không tự áp dụng] |

## Testing Strategy

QA wave 1 viết feature test test-first (đỏ trước khi dev land), đặt tại
`services/agent-orchestrator/tests/test/`:

- Fixture `execution_runs` + bundle bằng chứng hash hợp lệ cho `RunnerHealer`: đủ 3 lượt `FAIL` cùng chữ
  ký ⇒ có phân loại (AC-61); streak bị ngắt/khác chữ ký ⇒ không phân loại, không patch (AC-62); bundle
  thiếu/hash lệch ⇒ fail closed (AC-66).
- `locator` ⇒ hành vi F-045/F-046 không đổi, không sinh patch bước/dữ liệu (AC-63); `logic`/`data` ⇒
  đúng một dòng `healing_patches` `PENDING_APPROVAL` (loại + đích + diff), verdict vẫn `FAIL`,
  `steps`/`test_data` không đổi, liệt kê/chuyển trạng thái qua API hiện có (AC-64, AC-65).
- Lặp lại cùng (case, chữ ký, loại) ⇒ không sinh dòng trùng; dòng `locator` cũ không đổi hình dạng
  (AC-67). Negative control: lỗi sản phẩm không bị heal thành xanh; 0 lần ghi file nguồn/case.
