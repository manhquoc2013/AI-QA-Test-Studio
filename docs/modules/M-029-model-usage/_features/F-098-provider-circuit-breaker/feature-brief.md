---
id: F-098
name: "Provider Cooldown & Quota Circuit Breaker"
slug: provider-circuit-breaker
module-id: M-029
status: proposed
classification: local
priority: medium
created: "2026-12-19T02:56:23Z"
last-updated: "2026-12-21T06:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_provider_circuit.py
---
# Feature: Provider Cooldown & Quota Circuit Breaker

## Description

F-098 thêm cơ chế circuit breaker theo từng provider để tránh gọi lặp lại một provider đang hết quota hoặc hỏng: 3 lỗi liên tiếp thuộc nhóm 429/402/timeout/5xx đưa provider vào trạng thái `open` (cooldown) trong `models.cooldown_seconds` giây (default 60, `0` = tắt). State machine `closed → open → half-open`: trong thời gian open, call không gửi request tới primary (0 request) mà dùng fallback nếu có và fallback không open, hoặc ném typed `provider_unavailable` nếu không có fallback/fallback cũng open; hết cooldown thì `half-open` thử primary đúng 1 lần (thành công ⇒ `closed`, lỗi ⇒ `open` lại). State nằm in-memory theo process, clock injectable để test tất định; sự kiện cooldown được chứng minh qua row `llm_usage` per-call của F-096 (không thêm bảng/cột event).

## Business Intent

Hiện tại fallback của F-060 chỉ là một bước duy nhất trên 5xx/timeout/429/402 và không có bộ nhớ giữa các call, nên một provider đang 429/402 hoặc sập vẫn bị gọi lại ở mọi step/retry, đốt thời gian chờ và tiền token. F-098 giảm request lãng phí tới provider đang cooldown, chuyển ngay sang fallback hoặc thất bại có kiểu rõ ràng (`provider_unavailable`), phục hồi tự động qua half-open, đồng thời không phá hành vi fallback 1 bước hiện có của F-060.

## Flow Summary

- **Main:** mỗi call provider qua `LLMFactory`/`FallbackClient` trả 429/402/timeout/5xx → breaker tăng bộ đếm consecutive theo `provider_id`; đủ 3 lỗi liên tiếp ⇒ chuyển `closed → open` với `open_until = now + cooldown_seconds` (default 60s, clock injectable) → call kế tiếp thấy provider open ⇒ không gửi request tới primary (0 request), gọi fallback nếu binding có fallback và fallback không open; hết hạn `now >= open_until` ⇒ `half-open` thử primary đúng 1 lần: success ⇒ `closed` (reset đếm), qualifying failure ⇒ `open` lại với `open_until` mới.
- **Alternate:** `models.cooldown_seconds = 0` ⇒ breaker tắt, fallback 1 bước như F-060; mới < 3 lỗi liên tiếp ⇒ chưa open, fallback 1 bước bình thường; provider A open nhưng provider B khác ⇒ B vẫn gọi bình thường (cô lập per provider); success bất kỳ trên provider đang `closed` ⇒ reset bộ đếm về 0; không có settings row P8 ⇒ dùng default 60s (chưa trip nên hành vi y hệt baseline).
- **Error:** provider open, không có fallback hoặc fallback cũng open ⇒ typed `provider_unavailable`, 0 request tới mọi provider đang cooldown, step FAILED reason `provider_unavailable`, không retry storm/không crash; lỗi không thuộc điều kiện (401/403/4xx khác, payload hỏng) không đếm, không mở cooldown; call bị bỏ do open hoặc typed unavailable ⇒ 0 row `llm_usage` (vì 0 provider call); settings `models.cooldown_seconds` sai kiểu/miền (âm, float, string, bool) ⇒ 422 typed, 0 row `app_settings` + 0 row audit.

## Acceptance Criteria

- **AC-13 (Must):** Given breaker theo provider với clock injectable và provider A, when provider A trả lỗi thuộc nhóm qualifying (HTTP 429, 402, timeout, 5xx) hoặc success xen kẽ, then mỗi lỗi qualifying tăng bộ đếm consecutive của provider A; lỗi thứ 1 và thứ 2 chưa open; lỗi thứ 3 liên tiếp ⇒ chuyển `closed → open` với `open_until = now + models.cooldown_seconds` (default 60s); một call success xen giữa reset bộ đếm về 0; lỗi không thuộc nhóm (401/403/4xx khác, malformed payload) không tăng bộ đếm và không mở; `models.cooldown_seconds = 0` ⇒ breaker tắt (không bao giờ open). [nguồn: phu-luc-P8 §D F-098(1) "3 lần 429 liên tiếp → provider vào cooldown; lần 4 không gọi primary (0 request) mà dùng fallback"; §C F-098 "Cooldown per provider sau 429/402/timeout/5xx (default 60s, `models.cooldown_seconds`); closed/open/half-open"; §F "`models.cooldown_seconds` | int | `60` | 0 = tắt cooldown"]

- **AC-14 (Must):** Given provider A đang `open` (fake clock < `open_until`), when một step cần gọi provider A, then 0 request tới provider A; nếu binding có fallback provider B và B không open ⇒ gọi đúng 1 lần provider B (không retry storm), row `llm_usage` có `provider_id=B`, `fallback_used=1` (status OK hoặc FAILED theo kết quả B); nếu không có fallback hoặc fallback B cũng open ⇒ ném typed `provider_unavailable`, 0 request tới cả A và B, step FAILED reason `provider_unavailable`, không crash; provider C độc lập vẫn được gọi bình thường (cô lập theo provider). [nguồn: phu-luc-P8 §C F-098 "trong cooldown dùng fallback hoặc typed unavailable"; §D F-098(1) "lần 4 không gọi primary (0 request) mà dùng fallback"; §A.2 thứ tự hook]

- **AC-15 (Must):** Given provider A `open` với `open_until = t0 + cooldown_seconds` và fake clock được chỉnh tiến (không sleep thật), when `now >= open_until` và có call kế tiếp, then breaker chuyển sang `half-open` và thử primary đúng 1 lần; primary success ⇒ `closed`, bộ đếm về 0, cooldown xoá; primary qualifying failure ⇒ `open` trở lại với `open_until = now + cooldown_seconds` mới; chuỗi chuyển trạng thái tất định theo clock tiêm. [nguồn: phu-luc-P8 §D F-098(2) "hết cooldown → half-open thử primary, success → closed"; §C F-098 "closed/open/half-open"; §A.6 "clock injectable cho circuit breaker/tests"]

- **AC-16 (Must):** Given breaker chưa open (mới < 3 lỗi liên tiếp, hoặc `models.cooldown_seconds = 0` tắt breaker), when primary gặp 5xx/timeout/429/402, then fallback vẫn xảy ra đúng 1 bước như hành vi F-060 hiện có (không hồi quy); ledger có 1 row FAILED cho primary (`provider_id=A`) và 1 row cho fallback (`provider_id=B`, `fallback_used=1`) khi fallback thành công; payload/hành vi fallback và các AC/test F-060 hiện có không đổi; khi lỗi thứ 3 mở cooldown, chính call đó vẫn được fallback 1 bước (cooldown chỉ chặn primary ở call kế tiếp). [nguồn: phu-luc-P8 §D F-098(3) "5xx/timeout vẫn fallback 1 bước như AC cũ của F-060 (không hồi quy)"; §D F-096(2); §2.2 "Fallback là một bước duy nhất trên 5xx/timeout/429/402 (`app/llm/factory.py:8-50`)"]

- **AC-17 (Must):** Given settings registry M-015 và app `create_app(settings_keys=SHIPPED_SETTING_KEYS)`, when đọc/ghi `models.cooldown_seconds` qua settings API/store, then key đăng ký type `int`, default `60`, non-secret, `0` = tắt cooldown, hỗ trợ ladder scope; giá trị hợp lệ (int ≥ 0) ghi được và phát sinh đúng 1 row audit/write; giá trị sai kiểu/miền (số âm, float, string, bool) ⇒ 422 typed, 0 row `app_settings` + 0 row audit; 0 secret trong response/audit; app dựng bằng `create_app()` mặc định vẫn boot (`DEFAULT_SETTING_KEYS=()`). [nguồn: phu-luc-P8 §F "`models.cooldown_seconds` | int | `60` | 0 = tắt cooldown"; §C F-098; §A.6; module-brief §Purpose "cooldown/circuit breaker cho provider sau 429/402/timeout/5xx với clock injectable"]

- **AC-18 (Must):** Given các call trip/recover breaker qua nhiều provider, when đọc ledger, schema DB và cấu hình dependency, then sự kiện cooldown được chứng minh bằng row `llm_usage` per-call của F-096 (trip = 3 row FAILED liên tiếp cùng `provider_id`; call fallback có `fallback_used=1`; call bị bỏ do open hoặc typed `provider_unavailable` ⇒ 0 row vì 0 request); không thêm bảng/cột/index mới ngoài DDL v8 do F-096 land, không thêm settings key nào khác ngoài `models.cooldown_seconds`, không thêm dependency runtime (stdlib + SQLite); breaker state chỉ in-memory per process (restart ⇒ `closed`, OD-4). [nguồn: phu-luc-P8 §C F-098 "event vào ledger; clock injectable"; §A.6 "Không thêm phụ thuộc runtime: stdlib + SQLite"; §E; §D F-096(2)]

## In Scope

- Circuit breaker per provider (`closed`/`open`/`half-open`, ngưỡng 3 lỗi liên tiếp 429/402/timeout/5xx) trong `app/llm/factory.py` (`LLMFactory`/`FallbackClient`) với clock injectable, state in-memory
- Khi open: 0 request tới primary; dùng fallback đúng 1 lần nếu có và không open; nếu không ⇒ typed `provider_unavailable` (step FAILED reason `provider_unavailable`, không retry storm)
- `half-open` sau `open_until`: thử primary 1 lần, success ⇒ `closed`, qualifying failure ⇒ `open` lại
- Settings key `models.cooldown_seconds` (int, default 60, 0 = tắt, non-secret, ladder M-015 + audit) trên `app/settings/registry.py` + `SHIPPED_SETTING_KEYS` (`app/api/server.py`)
- Chứng minh sự kiện qua row `llm_usage` của F-096 (không bảng/cột event mới); test `services/agent-orchestrator/tests/test/test_provider_circuit.py`

## Out of Scope

- Không lưu trạng thái breaker xuống DB/đĩa (state in-memory per process — OD-4); không thêm bảng/cột/index event cooldown (OD-4)
- Không thêm settings key khác ngoài `models.cooldown_seconds` (trần budget thuộc F-097; ledger thuộc F-096)
- Không đổi shape `models.bindings` (5 role key/4 field), replay cache, `WS_EVENT_NAMES`, verdict machine, payload gửi provider
- Không bỏ fallback 1 bước của F-060; không thêm retry mới; không gọi model/mạng thật khi test; không sleep thật trong test
- Không sửa `migrations.py` (v8 thuộc F-096), `docs/intel/**`, module khác, `docs/JOURNAL.md`; không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Bearer TM-1) | configure | Ghi `models.cooldown_seconds` (int ≥ 0, default 60) qua settings API (audit `local:operator`); 401 trước khi đọc/ghi khi thiếu/sai token |
| `LLMFactory` / `FallbackClient` | breaker state owner | Đếm lỗi qualifying per provider, mở/đóng/half-open theo clock injectable; quyết định gọi primary/fallback hoặc ném `provider_unavailable` |
| Settings registry M-015 | validate/audit | Typed int, non-secret, ladder; 1 audit row/write, 0 khi 422 |
| `AgentRuntime` / caller | observe typed error | Nhận `provider_unavailable` thành step FAILED reason tương ứng; không retry storm khi provider open |
| Caller chưa xác thực | none | 401 trước khi đọc/ghi |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `ProviderBreaker` (in-memory) | `provider_id` → `{state: closed|open|half_open, consecutive_failures: int, open_until: ts | null}`; qualifying failure = 429/402/timeout/5xx; ngưỡng 3 liên tiếp; reset khi restart (OD-4) |
| `models.cooldown_seconds` (settings) | int ≥ 0, default `60`, `0` = tắt breaker; non-secret; ladder M-015 + audit |
| `provider_unavailable` (typed error) | Lỗi typed khi primary open và không có fallback/fallback cũng open; 0 request; step FAILED reason `provider_unavailable` |
| Cooldown evidence (qua `llm_usage`) | 3 row FAILED liên tiếp cùng `provider_id` = trip; row `fallback_used=1` = call fallback; 0 row cho call bị bỏ/typed unavailable (0 request) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-7 | Breaker per provider: 3 lỗi liên tiếp `{429, 402, timeout, 5xx}` ⇒ open `models.cooldown_seconds` (default 60, 0 = tắt); `closed ↔ open ↔ half-open`; success reset đếm; lỗi khác không đếm; open ⇒ primary 0 request, fallback bound/không open ⇒ 1 call `fallback_used=1`, nếu không ⇒ typed `provider_unavailable` (0 request, không retry storm); half-open thử primary 1 lần; cô lập provider; clock injectable; state in-memory; event qua row `llm_usage` | `LLMFactory`/`FallbackClient`/ledger | §C/§D F-098, §F, §A.6, §E |
| BR-8 | Back-compat: `cooldown_seconds=0` hoặc < 3 lỗi liên tiếp ⇒ fallback 1 bước như F-060, payload/hành vi y hệt baseline; 0 dependency runtime mới; không đổi `WS_EVENT_NAMES`/verdict/`models.bindings`; không chạm `migrations.py` | cross-cutting | §A.2, §A.6, §D F-098(3), factory.py:43-142 |

## Testing Strategy

Test bắt buộc (phu-luc-P8 §G): `services/agent-orchestrator/tests/test/test_provider_circuit.py` — fake clock (không sleep thật) chứng minh 3 lần 429 liên tiếp ⇒ open; lần 4 trong cooldown 0 request primary mà gọi fallback đúng 1 lần; hết hạn half-open: success ⇒ closed, lỗi ⇒ open lại; 402/timeout/5xx đều đếm, 401/403/4xx khác không đếm, success reset; không fallback hoặc fallback cũng open ⇒ typed `provider_unavailable`, 0 request; cô lập per provider; negative control: tắt breaker hoặc `cooldown_seconds=0` làm trip case đỏ; hồi quy F-060 (5xx/timeout vẫn fallback 1 bước); `models.cooldown_seconds` 422 + audit row + 0 secret. Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_provider_circuit.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py` (cwd `.`); gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Không gọi model/mạng thật. (QA wave 1 có thể mở rộng chi tiết.) KB tham chiếu (chỉ đọc, không copy — D-10): KB-103, KB-105, KB-107, KB-109..KB-111, KB-113..KB-115, KB-120, KB-122, KB-127.
