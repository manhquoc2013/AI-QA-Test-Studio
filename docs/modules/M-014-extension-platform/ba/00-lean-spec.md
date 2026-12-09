---
module: M-014
stage: engineering-business-analyst
output: lean
verdict: Pass
source: docs/MODULE_PLAN.md §1.1 (M-014/P5/F-048..F-051); docs/intel/_intake/TRI-1796816740057-5b23.json; module-brief.md (read-only); acceptance conditions of the 2026-12-09 dispatch
features: F-048, F-049, F-050, F-051
revised: "rev3 (2026-12-09) — OD-4 tách `health.timeout_ms=2000` (mỗi lần probe) khỏi `interval_ms=5000` (chu kỳ) để khớp NFR-2/QA-3, đóng NFR-2-SOURCE-CONFLICT; rev2 — NFR-6..NFR-8 chốt ngưỡng QA-1/QA-3/QA-4/QA-5 từ `design/00-design-plan.md:34-38`; OD-3 trong tệp này là hình dạng `plugin_audit`, không phải mục thiếu NFR của design plan"
---
# Lean Spec — M-014 Extension Platform
Mục tiêu (module-brief, nguyên văn): "Mở rộng sản phẩm bằng .qa/extensions/ (rules, skills, MCP registry) với thứ tự nạp builtin < workspace < project, permission fs/network và audit append-only; plugin sai schema bị từ chối trước khi vào pipeline." — phụ thuộc M-011 (`app/generator/__init__.py::generate_all`) và M-013; M-014 cắm cổng rule, vòng đời MCP và biên quyền vào pipeline, không sở hữu pipeline.
[CẦN BỔ SUNG: bản kế hoạch P5 chi tiết — `reports/s-1468b6e3801b-.../KE-HOACH-trien-khai-P1-P5...md` và `docs/intel/_snapshot.md` không có trên đĩa; phạm vi dưới đây lấy từ module-brief, MODULE_PLAN §1.1 và điều kiện nghiệm thu của dispatch]
## Scope & Non-Goals
**Scope:** loader `.qa/extensions/<level>/{rules,skills,mcp}/` ba cấp (builtin < workspace < project) với validate schema, ghi đè theo id + audit; F-048 rule engine + cổng chặn artifact; F-049 skill registry (`token_budget`, `requires.mcp`); F-050 MCP registry (spawn song song, health, restart có trần, stop sạch); F-051 quyền fs/network khai báo + bảng append-only `plugin_audit` ở bậc migration 4 (sau `SCHEMA_VERSION=3` — `app/storage/migrations.py:29,274`).
**Non-goals:** màn hình quản lý extension (M-007); nội dung/giao thức công cụ MCP (M-005/M-006); thay `AgentRuntime`, `SecretMasker`, `generate_all`, `Repository` (M-004/M-009/M-011); auth/phân quyền người dùng (Q-04: một người dùng cục bộ); sandbox OS-level; tải plugin từ registry từ xa; chặn tuyệt đối mã độc.
## Actors & Flows
- **Extension author** — viết manifest dưới `.qa/extensions/<level>/`; đầu vào không tin cậy, quyền mặc định rỗng.
- **Extension loader / registries** (in-process, không UI) — validate, resolve theo cấp, dựng `ResolvedRuleSet`/`SkillRegistry`/`McpRegistryState`; không `eval`/import mã plugin.
- **Pipeline caller** — `generate_all` (M-011) giao artifact cho cổng rule; `AgentRuntime.run_step` (M-004, `app/agents/runtime.py:118-177`) chạy skill sau kiểm `requires.mcp` và trong `token_budget`.
- **Operator/QA** — bật/tắt extension, đọc `list_servers()`, finding, audit; **Repository** (M-009) là đường ghi DB duy nhất, **supervisor** (M-005) giữ vòng đời tiến trình con.
**Main:** quét 3 cấp → validate (sai ⇒ `rejected` + audit, không đăng ký) → resolve theo id, cấp cao thắng + audit `override` → cổng rule chặn artifact `severity=block` → skill chạy khi đủ `requires.mcp` và trong `token_budget` → MCP server spawn song song, health/restart → mọi sự kiện ghi `plugin_audit`.
**Alternate:** trùng id ⇒ chỉ bản cấp cao tồn tại, bản thấp `shadowed`; server `failed` ⇒ gỡ công cụ, server khác vẫn phục vụ; skill thiếu MCP ⇒ từ chối trước khi gọi LLM.
**Error:** manifest sai schema ⇒ `rejected` (không exception ra runtime); quyền ngoài phạm vi ⇒ `deny` + audit, đích không đổi; vượt ngân sách ⇒ `StepFailed("budget_exceeded")`, 0 lời gọi LLM; `UPDATE`/`DELETE` trên `plugin_audit` ⇒ trigger từ chối; DB mới hơn build ⇒ `RuntimeError` (`migrations.py:280`).
## Acceptance Index
| Feature | AC ids (priority; taxonomy edge) | Cổng đo (đề xuất — QA chốt tên khi dựng oracle) | Negative control |
|---|---|---|---|
| F-048 | AC-F048-1..5 (Must; malformed, duplicate-id, determinism) | `python -m pytest services/agent-orchestrator/tests/test/test_extension_rule_engine.py -q` | manifest sai schema không đăng ký rule nào, lời gọi nạp vẫn trả bình thường |
| F-049 | AC-F049-1..5 (Must; budget-boundary, missing-dependency, malformed) | `... tests/test/test_extension_skill_registry.py -q` | vượt budget ⇒ 0 lời gọi LLM, `tokens_used ≤ budget` |
| F-050 | AC-F050-1..5 (Must; concurrency, crash/restart, orphan, duplicate-id) | `... tests/test/test_extension_mcp_registry.py -q` | kill một server: registry vẫn sống, server kia vẫn healthy |
| F-051 | AC-F051-1..5 (Must; permission-denied, append-only, migration-boundary) | `... tests/test/test_extension_permissions_audit.py -q` | `DELETE` trên `plugin_audit` bị từ chối, số dòng không đổi |
Criterion text chỉ sống trong `## Acceptance Criteria` của từng `feature-brief.md` (id theo feature: `AC-F048-n` … `AC-F051-n`). Cổng hợp nhất module: 3 plugin mẫu nạp, một rule chặn code xấu, 2 MCP server sống đồng thời, một hành động ngoài quyền bị chặn, `plugin_audit` bất biến.
## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Thứ tự nạp builtin < workspace < project cho mọi loại plugin (rules/skills/mcp); cùng id cấp cao thắng và mỗi lần ghi đè sinh đúng một audit row. | "load order builtin < workspace < project (same id: higher level wins + audit)"; AC-F048-1 |
| BR-2 | Manifest sai schema bị từ chối tại biên nạp: plugin vào `rejected` kèm lý do, không đăng ký một phần, không exception nào thoát ra runtime. | "a plugin with invalid schema is rejected BEFORE entering the pipeline (runtime never crashes)"; AC-F048-4 |
| BR-3 | Rule `severity=block` giữ artifact lại trước pipeline; không có đường vượt cổng ngoài sửa/tắt rule có audit. | "a rule blocks bad code"; AC-F048-3 |
| BR-4 | `token_budget` là trần cứng trước mọi lời gọi LLM; `requires.mcp` kiểm với trạng thái F-050 trước khi chạy skill. | "skill respects token_budget and checks requires.mcp"; D-05 (`MODULE_PLAN.md` §4) |
| BR-5 | Quyền mặc định rỗng; fs/network ngoài phạm vi khai báo bị chặn sau khi chuẩn hoá đường dẫn (chặn `..`/symlink escape) và host. | "fs/network permissions outside the declared scope are blocked"; AC-F051-1..2 |
| BR-6 | `plugin_audit` append-only: chỉ `INSERT`, `UPDATE`/`DELETE` bị trigger từ chối; ghi audit lỗi ⇒ hành động bị từ chối (fail closed). | "audit is append-only"; AC-F051-3..4 |
| BR-7 | Chỉ một thay đổi schema trong module: bậc migration 4, một transaction `BEGIN IMMEDIATE` + bump `user_version`, không `CREATE TABLE IF NOT EXISTS`. | `app/storage/migrations.py:1-20,274-284`; AGENTS.md |
## Non-Functional Requirements
| ID | Quality characteristic | Measurable target | Source |
|---|---|---|---|
| NFR-1 | Audit integrity | 100% sự kiện nạp/ghi đè/deny/restart có đúng 1 row; 0 đường sửa/xoá thành công. | "audit is append-only" |
| NFR-2 | Availability | 2 MCP server khởi động song song; phát hiện chết trong ≤2 chu kỳ probe (≤10 s với `interval_ms=5000`); restart ≤ trần; server khác 0 gián đoạn. | "runs 2 servers concurrently with health/restart" |
| NFR-3 | Cost control | 0 lời gọi LLM khi thiếu `requires.mcp` hoặc vượt `token_budget`; `tokens_used ≤ token_budget` mọi lượt. | "skill respects token_budget" |
| NFR-4 | Robustness | 0 uncaught exception và 0 crash tiến trình chính từ manifest xấu, server chết, quyền bị chặn. | "(runtime never crashes)" |
| NFR-5 | Determinism | Cùng cây extension ⇒ cùng tập resolve và cùng thứ tự finding, 0 byte khác biệt giữa 2 lần nạp. | AC-F048-5; `pom_codegen` BR-3 (M-011) |
| NFR-6 | Performance — nạp extension | Cây `.qa/extensions/` ≤200 plugin nạp ≤500 ms trên máy dev, 0 syscall mạng khi nạp. | [derived] QA-1 (`design/00-design-plan.md:34`); chốt ở OD-4 |
| NFR-7 | Shutdown latency | Stop registry 2 server: 0 PID sống ≤6 s (3 s grace rồi kill), start lại sạch. | [derived] QA-4; AC-F050-4 |
| NFR-8 | Audit write latency | `INSERT` audit p99 ≤5 ms/row trong `BEGIN IMMEDIATE`, đo ở 10k row. | [derived] QA-5 (`design/00-design-plan.md:38`); R3 |
## Constraints & Data/Permission Boundaries
- Một người dùng cục bộ, không auth (Q-04): "role" trong brief là mức truy cập trong tiến trình, không phải RBAC. Mọi ghi DB qua `Repository`/single-writer queue (M-009 BR-1); F-051 chỉ `INSERT`, F-048/F-049/F-050 phát sự kiện audit chứ không mở bảng riêng.
- `.qa/extensions/` nằm trong dự án đích nên có thể bị người khác sửa: mọi manifest là đầu vào không tin cậy, không quyền ngầm định, không copy mã từ `knowledges/` (D-10), prompt đi qua `SecretMasker` trước LLM (KB-006). Không sửa mã M-004/M-009/M-011/M-013 ngoài seam đã đọc: `generate_all`, `run_step`, bậc migration, `Repository`.
## Open Decisions
- **OD-1 Layout + định dạng manifest (designer đã chốt — ADR-008):** `.qa/extensions/<level>/{rules,skills,mcp}/*.json` bằng stdlib `json` + Pydantic v2 (`extra="forbid"`); tệp `.yaml` vào `rejected` với lý do `unsupported_format`; layout thư mục giữ nguyên. Owner: engineering-solution-designer.
- **OD-2 Vị trí cổng rule:** mặc định sau `generate_all` trả artifact, trước bước chạy của M-013; không chèn giữa các tầng sinh. Owner: engineering-solution-designer.
- **OD-3 Hình dạng `plugin_audit`:** mặc định `(id, plugin_id, event, target, decision, detail_json, at)` + trigger `BEFORE UPDATE`/`BEFORE DELETE`; bậc 4 là cửa một chiều (TRI-1796816740057-5b23 route C3) nên chỉ chốt một lần. Owner: engineering-solution-designer (+ software-project-manager cho cửa một chiều).
- **OD-4 Ngưỡng vận hành (chốt ở rev2, rõ ở rev3):** NFR-6..NFR-8 lấy nguyên target QA-1/QA-3/QA-4/QA-5 của design plan làm nguồn NFR. Probe có hai số tách biệt: **timeout mỗi lần probe `health.timeout_ms=2000`** (C1) và **chu kỳ `interval_ms=5000`**; unhealthy sau 2 lần trượt liên tiếp ⇒ phát hiện ≤10 s, khớp NFR-2/QA-3. `max_restarts=3`, backoff 500 ms × 2^n; audit chỉ ghi `loaded`/`rejected`/`override`/`deny`/`restart`/`failed`, `allow` chỉ khi verbose. Owner/overturn: project owner (+ security design pass).
