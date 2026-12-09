---
id: F-048
name: Rule Engine
slug: rule-engine
module-id: M-014
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:44Z
last-updated: 2026-12-09T12:53:34Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/extensions/manifest.py
  - services/agent-orchestrator/app/extensions/loader.py
  - services/agent-orchestrator/app/extensions/rules/__init__.py
  - services/agent-orchestrator/app/extensions/rules/engine.py
  - services/agent-orchestrator/app/extensions/rules/pattern.py
  - services/agent-orchestrator/app/extensions/rule_engine.py
  - services/agent-orchestrator/app/extensions/builtin/rules/api-assertion.json
  - services/agent-orchestrator/tests/test/test_ext_manifest.py
  - services/agent-orchestrator/tests/test/test_ext_loader.py
  - services/agent-orchestrator/tests/test/test_ext_rule_engine.py
---
# Feature: Rule Engine

## Description

F-048 nạp plugin rule từ ba cấp thư mục `.qa/extensions/` — builtin (đóng gói sẵn trong sản phẩm), workspace (cấp workspace studio) và project (cấp dự án đích) — theo thứ tự builtin < workspace < project. Mỗi plugin là một manifest (id, version, kind, schema_version) cộng phần khai báo rule; loader validate manifest bằng schema chặt, gộp các plugin hợp lệ thành một `ResolvedRuleSet` trong đó cùng `rule_id` thì cấp cao hơn thắng cấp thấp hơn và mỗi lần ghi đè sinh một bản ghi audit. Rule là phép kiểm tra khai báo được (không phải mã tuỳ ý của plugin) chạy tại cổng trước pipeline: artifact sinh ra mang finding `severity=block` thì bị giữ lại, không được đẩy sang bước thực thi. Manifest sai schema bị từ chối ngay tại biên nạp — plugin vào danh sách `rejected` kèm lý do, các plugin còn lại vẫn nạp và không exception nào thoát ra runtime.

## Business Intent

Cho phép mở rộng bộ kiểm tra chất lượng mà không sửa mã lõi và không phát hành lại sản phẩm: một rule viết ở cấp dự án phải chặn được code xấu của chính dự án đó, còn rule chuẩn vẫn do builtin cung cấp. Đồng thời bảo vệ pipeline: extension là đầu vào không tin cậy, nên lỗi nạp phải dừng ở biên (rejected + audit) thay vì làm sập lượt sinh hay lượt chạy test — mất một plugin là mất một rule, không mất lượt chạy.

## Flow Summary

Quét `.qa/extensions/` theo thứ tự builtin → workspace → project, mỗi cấp đọc các manifest rule → validate schema từng manifest; sai ⇒ ghi `rejected` + audit `plugin_rejected` và bỏ qua plugin đó → plugin hợp lệ đăng ký theo `rule_id`; nếu id đã có từ cấp thấp hơn thì bản cấp cao thay thế và sinh audit `plugin_override` nêu cả hai nguồn → tập rule hợp nhất được sắp theo `rule_id` ổn định → tại cổng trước pipeline, từng rule chạy trên artifact đích (đường dẫn file + nội dung sinh ra) → finding `severity=block` giữ artifact lại kèm danh sách finding, `severity=warn` chỉ ghi nhận → kết quả trả caller gồm `rule_id`, file, dòng và thông điệp.

## Acceptance Criteria

- AC-F048-1 (Must): Given cả ba cấp builtin/workspace/project đều khai cùng `rule_id=R-01` với nội dung khác nhau, when nạp extension, then `ResolvedRuleSet` có đúng một `R-01` mang nội dung của cấp cao nhất đang tồn tại, và mỗi lần ghi đè sinh đúng một bản ghi audit nêu `rule_id`, cấp thắng và cấp bị che. (nguồn: "load order builtin < workspace < project (same id: higher level wins + audit)")
- AC-F048-2 (Must): Given cài đặt sạch chưa có `.qa/extensions/` cấp workspace lẫn project, when nạp extension, then đúng 3 plugin mẫu builtin nạp thành công, không plugin nào vào `rejected`, và tập rule hợp nhất chứa rule id của cả ba plugin đó. (nguồn: "3 sample plugins load")
- AC-F048-3 (Must): Given plugin rule `R-X` khai pattern cấm một cấu trúc mã, when artifact sinh ra chứa cấu trúc đó đi qua cổng rule, then artifact không được đẩy vào pipeline, kết quả trả finding `severity=block` mang `rule_id=R-X`, đường dẫn file và số dòng, và có đúng một bản ghi audit cho lần chặn. (nguồn: "a rule blocks bad code")
- AC-F048-4 (Must, unhappy — malformed): Given một plugin cấp project có manifest sai schema (thiếu trường bắt buộc hoặc sai kiểu), when nạp extension, then plugin đó nằm trong `rejected` kèm lý do schema và không rule nào của nó được đăng ký, các plugin hợp lệ khác vẫn nạp, lời gọi nạp trả kết quả bình thường và không exception nào thoát ra runtime. (nguồn: "a plugin with invalid schema is rejected BEFORE entering the pipeline (runtime never crashes)")
- AC-F048-5 (Must, boundary — determinism): Given cùng một cây `.qa/extensions/`, when nạp hai lần kể cả khi hệ thống tệp liệt kê theo thứ tự khác, then `ResolvedRuleSet` và thứ tự finding giống nhau từng byte, và lần nạp thứ hai không sinh thêm bản ghi audit trùng. [derived: điều kiện nghiệm thu không nói tính tất định; cần để cổng "3 plugin mẫu" tái lập được và audit không phình mỗi lần khởi động]

## In Scope

- Loader ba cấp `.qa/extensions/` (builtin < workspace < project), quét và parse manifest rule.
- Schema manifest plugin cho `kind=rules`: id, version, schema_version, khai báo rule; danh sách `rejected` kèm lý do.
- Gộp/ghi đè theo `rule_id` với audit `plugin_override`; sắp xếp ổn định.
- Cổng rule trước pipeline: chạy rule khai báo trên artifact, trả finding `block`/`warn` có `rule_id`, file, dòng.
- 3 plugin rule mẫu đóng gói ở cấp builtin.

## Out of Scope

- Skill và kiểm tra `requires.mcp` (F-049).
- Vòng đời MCP server, health/restart (F-050).
- Thực thi quyền fs/network và bảng audit `plugin_audit` (F-051 — F-048 chỉ phát sự kiện audit).
- Chạy mã tuỳ ý của plugin hay sandbox tiến trình riêng cho plugin: rule chỉ là check khai báo.
- Màn hình quản lý/duyệt extension (thuộc M-007), API công khai mới ngoài seam nạp.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Extension author | writer | Viết manifest rule dưới `.qa/extensions/<level>/`; không có quyền ghi vào mã lõi. |
| Loader / Rule Engine (in-process) | writer | Resolve, gộp, ghi audit qua F-051; không được sửa artifact, chỉ chặn hoặc cho qua. |
| Orchestrator (`generate_all`, `AgentRuntime.run_step`) | caller | Gọi nạp và gọi cổng rule; nhận `ResolvedRuleSet` + finding. |
| Operator/QA | reader | Đọc tập rule, `rejected` và finding qua kết quả trả về/audit. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `ExtensionLevel` | Enum đóng `builtin` < `workspace` < `project`; quyết định thứ tự ưu tiên khi trùng id. |
| `PluginManifest` | `plugin_id`, `version`, `kind` (`rules`/`skills`/`mcp`), `schema_version`, payload khai báo; validate bằng Pydantic. |
| `RuleDefinition` | `rule_id`, `summary`, `severity` (`block`/`warn`), điều kiện khai báo, `source` (cấp + đường dẫn manifest). |
| `ResolvedRuleSet` | Danh sách `RuleDefinition` sau gộp, gắn `effective_level` và `shadowed_sources`. |
| `RuleFinding` | `rule_id`, `severity`, `file`, `line`, `message`; chỉ finding của lần chạy, không lưu thành artifact. |
| `LoadOutcome` | `loaded: list[plugin_id]`, `rejected: list[{plugin_id, reason}]`, `overrides: list[{rule_id, from, to}]`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F048-1 | Cùng `rule_id` ở nhiều cấp: cấp cao hơn thắng và lần ghi đè phải sinh audit; không có cấp nào được "cộng dồn" hai bản cùng id. | resolve | "load order builtin < workspace < project (same id: higher level wins + audit)" |
| BR-F048-2 | Manifest sai schema bị từ chối tại biên nạp, không được đăng ký một phần; lỗi plugin không được ném ra runtime. | load | "a plugin with invalid schema is rejected BEFORE entering the pipeline (runtime never crashes)" |
| BR-F048-3 | Rule `severity=block` trên artifact ⇒ artifact không vào pipeline; không có đường bỏ qua cổng ngoài việc sửa/tắt rule có audit. | gate | "a rule blocks bad code" |
| BR-F048-4 | Rule do plugin khai báo là dữ liệu, không phải mã thực thi: engine không `eval`/import mã từ `.qa/extensions/`. | engine | module-brief "plugin sai schema bị từ chối trước khi vào pipeline"; ADR-003 tinh thần không tin đầu vào |
| BR-F048-5 | Mọi sự kiện nạp/ghi đè/từ chối/chặn đều đi qua audit append-only của F-051; F-048 không tự ghi bảng riêng. | audit | BR-F051-3; "… higher level wins + audit" |

## Testing Strategy

(populated by qa stage)
