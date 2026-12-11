# DR-01 — Seam chính sách effort và hình dạng trail của M-017

**Status:** Accepted (design stage) · **Module:** M-017 (F-061..F-063) · **Owner:** engineering-solution-designer
**Nguồn ràng buộc:** ADR-016 (Accepted), ADR-015 §3, ADR-017, `ba/00-lean-spec.md` BR-1..BR-8.

## Bối cảnh và lực ép

`decide_effort` (`app/agents/complexity.py:63-111`) đã chấm đúng nhưng kết thúc ở `effort = level`
(dòng 103): không có chỗ cho override của operator thắng auto. `AgentRuntime.run_step`
(`app/agents/runtime.py:114-239`) hiện tính charge **trước** khi có quyết định
(`attempt_charge(..., max_tokens)` dòng 138), ghi `reasoning_decisions` dạng tuple 3 phần tử
(dòng 204) và chỉ đọc `supports_reasoning_effort` (dòng 212). Catalog settings không khai key nào
(`registry.py:340` `DEFAULT_SETTING_KEYS = ()`). Ba lực ép cố định: ADR-016 §3 cấm mode người dùng;
BR-8 đóng băng `SCHEMA_VERSION`=6 (`migrations.py:36`) và 8 WS event (`events.py:31`); hai oracle
đóng băng `test_reasoning_complexity.py:90` (index 0 = `step_key`) và `test_test_architect.py:577`
(`max_tokens` tường minh "forwarded unchanged").

## Quyết định 1 — OD-4: trail giữ nguyên `reasoning_decisions`

Chọn: mở rộng phần tử thành `ReasoningTrace(NamedTuple)` với 10 trường, ba trường đầu vẫn là
`step_key, level, score`. Bác bỏ: thuộc tính mới `reasoning_trail` (buộc F-072 đọc hai nguồn, và
oracle dòng 90 phải sửa) và record dict (mất index 0/1/2). Hệ quả: additive, oracle cũ xanh,
đảo ngược = trả lại tuple 3 phần tử.

## Quyết định 2 — OD-3: `max_tokens` tường minh không bị nhân

Chọn: `base = max_tokens` tường minh khi caller truyền, **giữ nguyên trên wire**; `trần hiệu lực =
floor(base × MULTIPLIER[level])` chỉ dùng cho charge/budget. Khi caller không truyền, `base` = binding
M-016 và **trần hiệu lực đi lên wire** (đó là cách hệ số mức chạm provider). Bác bỏ: nhân cả wire
(đỏ `test_test_architect.py:577`, và tự ý nới hạn mức caller đặt). Trần tuyệt đối `2 × binding` chỉ
áp khi biết binding; không có base (seam `ScriptedLLM`) thì `ceiling = None`, charge giữ nguyên
hành vi cũ — đây là điều giữ `test_runtime_budget_gate_refuses_before_any_llm_call` xanh.

## Quyết định 3 — cổng ghi `invalid_effort_value` nằm ở store subclass

BR-1/F-062-AC-1 đòi 422 `invalid_effort_value`, 0 row, 0 audit. Đường ghi duy nhất là
`PUT /settings/reasoning.override` (M-015), nhưng `validate_value` của registry chỉ phát
`enum_violation` (`registry.py:192-198`) và `settings_router.py` không nằm trong ranh giới ghi của
lean spec (spec:52 chỉ cho phép composer ở `create_app`).

Chọn: `ReasoningSettingsStore(SettingsStore)` trong `app/agents/reasoning_settings.py` override
`put`/`validate` để gọi `validate_override` **trước** transaction (nên 0 row/0 audit), và
`create_app` nhận thêm kwarg tuỳ chọn `settings_store_cls` (`server.py:291`); chỉ `run()` truyền
subclass. `_failure` (`settings_router.py:238`) đã map `SettingValueError` → 422 `exc.as_dict()`, nên
code đi đúng mà không sửa M-015.

Bác bỏ: (a) sửa `put_setting` trong `settings_router.py` — ngoài ranh giới ghi đã duyệt của M-015;
(b) chấp nhận `enum_violation` — trượt một Must AC; (c) route ghi riêng `/reasoning/override` —
AC-1 chỉ định đúng path settings, thêm cửa ghi thứ hai trái BR-4. Reversal trigger: khi M-015 mở
lại `put_setting`, chuyển validator vào đó và xoá subclass.

## Quyết định 4 — OD-1/OD-2 đóng tại đây

OD-1: năng lực khai báo ở client (`supports_reasoning_effort` + `supported_reasoning_efforts`), không
thêm field vào provider record M-016. OD-2: giữ nguyên 6 tên `reason`; `override_<scope>` là giá trị
sinh ra từ scope thắng, không phải giá trị thứ bảy.

## Giả định BA — chốt

A1 **xác nhận**: `reasoning.override` là key có kiểu trên store M-015 (enum 4 mức, không default, ba
scope, không secret), hiển thị read-only; không phải tham số runtime do caller truyền. A2 **xác
nhận**: đúng 6 giá trị `reason`, không đổi tên. A3 **xác nhận, làm rõ**: tường minh → wire giữ
nguyên + là base của trần charge; binding → trần đi lên wire.

## Rollback

Mỗi work order hoàn nguyên độc lập: bỏ `REASONING_SETTING_KEYS` khỏi `run()` + bỏ
`settings_store_cls` → trở lại `SettingsStore` gốc (AC-1 đỏ, không đổi gì khác); trail trở lại tuple;
router `/reasoning` gỡ khỏi mount; dòng UI trở lại `<dd>` tĩnh. Không có migration, không có bảng
mới, `DEFAULT_SETTING_KEYS` giữ `()`.
