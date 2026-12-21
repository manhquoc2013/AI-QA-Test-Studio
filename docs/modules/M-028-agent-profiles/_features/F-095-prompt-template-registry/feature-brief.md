---
id: F-095
name: Prompt Template Registry & Versioning
slug: prompt-template-registry
module-id: M-028
status: proposed
classification: local
priority: medium
created: 2026-12-19T02:56:12Z
last-updated: 2026-12-21T04:06:26Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/prompts.py
  - services/agent-orchestrator/app/agents/test_architect.py
  - services/agent-orchestrator/app/browser/browser_coder.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/agents/orchestrator.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/settings/store.py
  - services/agent-orchestrator/app/api/agents_router.py
  - services/agent-orchestrator/tests/test/test_prompt_templates.py
---
# Feature: Prompt Template Registry & Versioning

## Description

Hai system prompt đang là hằng số hard-code trong mã (`_SYSTEM_PROMPT` ở `app/agents/test_architect.py:30` và `SYSTEM_PROMPT` ở `app/browser/browser_coder.py:57`), không có định danh, không version, không thể override theo project mà không sửa mã. F-095 tách chúng thành **registry template có `prompt_id` + `version`** (`app/agents/prompts.py`, mới), giữ nguyên byte-for-byte nội dung mặc định hiện tại (SHA-256 golden), cho phép chọn version qua profile F-093 và override text theo scope lưu trong settings (ladder M-015 + audit) với allowlist placeholder + giới hạn `max_chars`; override lỗi lúc render thì fallback về template mặc định kèm một bản ghi audit thay vì crash; mỗi step ghi `prompt_id` + `prompt_version` vào trail/checkpoint. Template là văn bản trơ: không thực thi mã, không lưu nội dung prompt/response vào DB.

## Business Intent

Prompt hệ thống là đòn tinh chỉnh hành vi agent rẻ nhất nhưng hiện bị đóng băng trong mã và không truy vết được là version nào đã dùng cho một bước (không thể so sánh/đánh giá sau này ở M-030). Mục đích là để prompt có định danh + version bất biến, thay đổi được theo scope có kiểm soát (chỉ placeholder được phép, độ dài giới hạn, có audit), luôn an toàn khi lỗi (fallback mặc định, không crash) và mặc định tương thích tuyệt đối với hành vi hiện tại.

## Flow Summary

**Main:** step LLM chạy → tra catalog F-094 cho role → chọn `(prompt_id, prompt_version)` từ profile F-093 (thiếu ⇒ default catalog) → registry lấy template đã đăng ký, áp override ở lớp sâu nhất theo ladder M-015 nếu có → render thuần (chỉ thay placeholder dạng định danh nằm trong allowlist) → ghi `prompt_id` + `prompt_version` vào StepRecord/trail + checkpoint JSON của orchestrator (`task_steps.checkpoint`) → gọi LLM; operator ghi override hợp lệ qua settings (có audit) và bước sau dùng text mới.

**Alternate:** không có settings row/override ⇒ render default byte-identical hằng số hiện tại; `prompt_id`/`prompt_version` không đặt trong profile ⇒ dùng default của catalog; template mặc định chứa `{`/`}` JSON literal (như `_SYSTEM_PROMPT`) ⇒ giữ nguyên vì không phải placeholder dạng định danh trong allowlist; thêm version mới không đổi render version cũ.

**Error:** override có placeholder ngoài allowlist, cú pháp placeholder sai, vượt `max_chars` (mặc định 8000 — OD-2) hoặc secret literal ⇒ 422 typed (`placeholder_not_allowed`/`value_too_large`/`secret_literal`), 0 row + 0 audit; profile trỏ `prompt_id`/`prompt_version` chưa đăng ký ⇒ 422 `unknown_prompt`/`unknown_prompt_version`; override đã lưu nhưng render lỗi (hỏng/sửa tay/allowlist siết lại) ⇒ fallback template mặc định + đúng 1 bản ghi audit, step không crash; render không bao giờ `eval`/thực thi chuỗi.

## Acceptance Criteria

- AC-13 (Must): Given hai hằng số hiện tại `_SYSTEM_PROMPT` (`app/agents/test_architect.py:30`) và `SYSTEM_PROMPT` (`app/browser/browser_coder.py:57`) được tách thành template trong registry (`app/agents/prompts.py`, mới), when render mặc định từng `(prompt_id, version)` hiện hành, then mỗi template có `prompt_id` ổn định + `version` tường minh (chuỗi; mặc định `"1"` — OD-4), id/version khớp catalog F-094; text render mặc định byte-identical với hằng số trước khi tách (SHA-256 golden khớp, giữ nguyên cả các `{`/`}` JSON literal trong prompt); prompt mà `TestArchitect`/`BrowserCoderAgent` gửi LLM ở cấu hình mặc định (không settings row) cũng byte-identical (golden snapshot "mặc định = hành vi cũ"). [nguồn: phu-luc-P8 §D F-095(1) "template mặc định render byte-identical với hằng số hiện tại (SHA-256 golden)"; §C F-095 "Tách `_SYSTEM_PROMPT`/`SYSTEM_PROMPT` thành template có `prompt_id` + version"; §G "golden snapshot \"mặc định = hành vi cũ\" cho F-093/F-095/F-097/F-101"; services/agent-orchestrator/app/agents/test_architect.py:30-42; services/agent-orchestrator/app/browser/browser_coder.py:57-65]
- AC-14 (Must): Given registry có nhiều version cho một `prompt_id` (fixture) và profile F-093 có `prompt_id`/`prompt_version`, when một step của role chạy, then renderer dùng đúng template theo `(prompt_id, prompt_version)` hiệu lực — profile thiếu trường thì lấy prompt id + version mặc định của catalog; profile trỏ `prompt_id` chưa đăng ký → 422 `unknown_prompt`; `prompt_version` không có cho `prompt_id` đó → 422 `unknown_prompt_version` (theo F-093 AC-2, 0 row/0 audit); thêm version mới vào registry không làm đổi render của version cũ (bất biến/additive); version đã dùng được ghi tường minh ở trail/checkpoint (AC-18). [nguồn: module-brief §Purpose "prompt template có version, mặc định byte-identical với hằng số hiện tại"; phu-luc-P8 §C F-095 "template có `prompt_id` + version"; §D F-095(2) "override project-scope có hiệu lực ở bước sau"; §F F-093 profile "prompt_id/version"] [derived: quy tắc version bất biến/additive + lỗi typed cho prompt/version chưa đăng ký]
- AC-15 (Must): Given prompt override lưu qua settings key M-028 (`agents.prompts`, object default `{}`, non-secret — OD-1) theo ladder/audit M-015, when (a) ghi override hợp lệ ở project scope (text chỉ dùng placeholder trong allowlist của template, độ dài ≤ `max_chars` — mặc định 8000, OD-2), then write thành công tạo đúng 1 row `app_settings_audit`, lớp project thắng global/workspace, và bước LLM kế tiếp của role dùng text override; (b) override chứa placeholder dạng định danh `{name}` ngoài allowlist, cú pháp placeholder sai, hoặc vượt `max_chars`, then 422 typed (`placeholder_not_allowed`/`value_too_large`), 0 row + 0 audit; (c) override chứa secret literal → 422 `secret_literal` (F-093 AC-3); (d) override là plain text, 0 đường thực thi mã (0 eval/exec/compile/import/subprocess). [nguồn: phu-luc-P8 §D F-095(3) "placeholder ngoài allowlist hoặc vượt `max_chars` → refused typed"; §C F-095 "override scope có allowlist placeholder + giới hạn ký tự"; §D F-095(2) "override project-scope có hiệu lực ở bước sau"; module-brief §Purpose "không cho chạy mã", "Không lưu secret trong profile"]
- AC-16 (Must): Given một override đã lưu trong settings nhưng lúc render không hợp lệ (dữ liệu bị hỏng/sửa tay, placeholder không còn nằm trong allowlist sau khi siết allowlist, renderer không render được), when một step LLM của role chạy, then renderer fallback về template mặc định của `(prompt_id, prompt_version)` đó (byte-identical AC-13), step tiếp tục chạy không ném exception/không crash, có đúng một bản ghi audit cho lần fallback nêu `prompt_id`, `prompt_version`, lý do (không chứa prompt body/secret), và không lặp retry vô hạn. [nguồn: phu-luc-P8 §D F-095(2) "override lỗi → fallback mặc định + audit, không crash"]
- AC-17 (Must): Given template/override chứa cả placeholder trong allowlist lẫn dấu ngoặc nhọn không phải placeholder (ví dụ JSON mẫu `{}` / `{"sop_version": str}` như `_SYSTEM_PROMPT`), when render với giá trị placeholder chứa `{}`/`{other}`/`<script>`/chuỗi dài, then chỉ placeholder dạng định danh `{name}` có trong allowlist được thay đúng một lần bằng giá trị dạng văn bản thô (không diễn giải lại placeholder bên trong giá trị, không truy cập thuộc tính/chỉ mục kiểu `{x.__class__}`/`{x[0]}`, không format lồng), mọi `{`/`}` khác giữ nguyên byte-for-byte; render là hàm thuần, tất định (cùng input ⇒ cùng byte), chỉ dùng stdlib. [nguồn: module-brief §Purpose "prompt template có version, mặc định byte-identical với hằng số hiện tại"; phu-luc-P8 §D F-095(3) "placeholder ngoài allowlist ... → refused typed"; services/agent-orchestrator/app/agents/test_architect.py:30-42 (JSON mẫu chứa `{`/`}`)] [derived: quy tắc nhận diện placeholder dạng định danh và chống traversal/re-interpretation]
- AC-18 (Must): Given một step LLM chạy (thành công hay thất bại) với template đã chọn, when runtime ghi step record/trail và orchestrator ghi checkpoint (`task_steps.checkpoint` JSON), then mỗi bản ghi step có `prompt_id` + `prompt_version` đã dùng (mặc định: default catalog), checkpoint JSON của step đó chứa `prompt_id` + `prompt_version` (additive); không lưu nội dung prompt/response vào DB/checkpoint của M-028; M-028 không thêm cột/bảng/migration (`app/storage/migrations.py`, `SCHEMA_VERSION` không đổi). [nguồn: phu-luc-P8 §D F-095(2) "checkpoint/trace của mỗi step ghi `prompt_id` + `prompt_version`"; §A.3 "Không lưu nội dung prompt/response"; §A.1; services/agent-orchestrator/app/agents/runtime.py:633; services/agent-orchestrator/app/agents/orchestrator.py:244-246,274-276]

## In Scope

- Module mới `app/agents/prompts.py`: registry template `(prompt_id, version)`, allowlist placeholder dạng định danh, render thuần/tất định, hash/golden test; hai template mặc định tách từ `_SYSTEM_PROMPT` và `SYSTEM_PROMPT`
- `app/agents/test_architect.py` + `app/browser/browser_coder.py`: lấy prompt qua registry theo role/template id (không còn hằng số rời); giữ nguyên prompt mặc định byte-identical
- Override theo scope: settings key `agents.prompts` (object, default `{}`, non-secret — OD-1) cùng validator typed (placeholder allowlist, `max_chars` mặc định 8000 — OD-2, secret literal) và ladder/audit M-015
- `app/agents/runtime.py` + `app/agents/orchestrator.py`: chọn template theo profile F-093, fallback mặc định + audit khi override lỗi, ghi `prompt_id` + `prompt_version` vào StepRecord/trail và checkpoint JSON
- Cập nhật `app/settings/registry.py` (+ `SHIPPED_SETTING_KEYS` trong `app/api/server.py`) cho key `agents.prompts`; không migration, không dependency mới

## Out of Scope

- Không lưu nội dung prompt/response vào DB/ledger/scorecard (chỉ `prompt_id` + `prompt_version`); không lưu secret trong template/override
- Không cho prompt chạy mã/định dạng thực thi (`eval`/`exec`/`compile`/`import`/subprocess); không hỗ trợ biểu thức/attribute/index/lồng trong placeholder
- Không đổi prompt `user` message hay logic nghiệp vụ của agent; không thêm UI quản lý prompt; không mang prompt từ remote/marketplace
- Không sửa `app/storage/migrations.py`/schema (v8 thuộc F-096); không thêm/đổi `WS_EVENT_NAMES`; không đổi 5 key `models.bindings`
- Không tính usage/cost (F-096), không đánh giá chất lượng/effort (F-100/F-101); không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator cục bộ (có token TM-1) | write override (qua settings) | Ghi `agents.prompts` sau token gate; override được validate allowlist/`max_chars`/secret trước khi ghi; audit 1 row/write |
| `AgentRuntime`/`TestArchitect`/`BrowserCoderAgent` | read/render | Chọn `(prompt_id, prompt_version)` theo role + profile; render thuần; không ghi settings |
| `SettingsStore`/`RegistryCatalog` (M-015) | owner storage | Ladder scope, CAS revision/ETag, audit; fallback ghi 1 audit record |
| Caller chưa xác thực | none | 401 trước khi đọc/ghi |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| PromptTemplate | `prompt_id` ổn định, `version` (chuỗi), `text` mặc định bất biến, `placeholders` allowlist (chỉ tên dạng định danh `{name}`; rỗng cho 2 prompt hiện có), `max_chars` giới hạn override |
| PromptRef | `(prompt_id, prompt_version)` hiệu lực của một step (từ profile F-093 hoặc default catalog F-094) |
| `agents.prompts` (settings row) | object default `{}` non-secret map `prompt_id` → override theo version (text ≤ `max_chars`, placeholder trong allowlist); ladder M-015 + audit |
| RenderedPrompt + PromptTrace | text sau render (thuần, tất định) + `prompt_id`/`prompt_version` ghi vào StepRecord/trail và `task_steps.checkpoint` JSON khi override lỗi kèm audit record |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-3 | Không secret trong template/override: credential literal → `secret_literal` 422; leak-scan 0 secret thô | override/audit | module-brief §Purpose "Không lưu secret trong profile"; AGENTS.md/ADR-006 |
| BR-4 | Không thực thi mã từ template/override: văn bản trơ, renderer thuần chỉ thay placeholder allowlist dạng `{name}`, 0 eval/exec/compile/import/subprocess | renderer | module-brief §Purpose "không cho chạy mã"; phu-luc-P8 §D F-095(3); D-05 |
| BR-8 | Prompt template có `prompt_id` + version bất biến/additive; default render byte-identical hằng số hiện tại (kể cả `{`/`}` JSON literal); override theo scope ≤ `max_chars` (mặc định 8000 — OD-2), placeholder ngoài allowlist bị từ chối | registry/override | phu-luc-P8 §C/§D F-095; test_architect.py:30; browser_coder.py:57 |
| BR-9 | Mỗi step trail/checkpoint ghi `prompt_id` + `prompt_version` (không lưu prompt body); override lỗi lúc render ⇒ default + 1 audit, không crash/không retry vô hạn | runtime/orchestrator | phu-luc-P8 §D F-095(2); §A.3; orchestrator.py:274-276 |
| BR-10 | Back-compat: không row/override P8 ⇒ prompt gửi LLM byte-identical hiện tại; M-028 không migration/dependency mới | cross-cutting | phu-luc-P8 §A.1-§A.2, §A.6, §F |

## Testing Strategy

Test bắt buộc (phu-luc-P8 §G): `services/agent-orchestrator/tests/test/test_prompt_templates.py` — SHA-256 golden của 2 prompt mặc định so với hằng số trước khi tách; render default = text gửi LLM khi không có settings row; chọn version qua profile + 422 `unknown_prompt`/`unknown_prompt_version`; override project-scope có hiệu lực ở bước sau + 1 audit row; override ngoài allowlist/quá `max_chars`/secret literal → 422, 0 row; override hỏng lúc render → fallback default + 1 audit, không crash; placeholder chứa `{}`/`<script>`/`{x.__class__}` không bị diễn giải lại; trail/checkpoint chứa `prompt_id` + `prompt_version` và 0 prompt body trong DB. Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_prompt_templates.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py` (cwd `.`); gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Không gọi model thật, không gọi mạng. (QA wave 1 có thể mở rộng chi tiết.)
