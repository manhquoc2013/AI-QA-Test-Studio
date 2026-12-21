---
id: F-094
name: Role Catalog & Readiness Alignment
slug: role-catalog-readiness
module-id: M-028
status: proposed
classification: local
priority: high
created: 2026-12-19T02:56:11Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/catalog.py
  - services/agent-orchestrator/app/models/bindings.py
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/app/browser/browser_coder.py
  - services/agent-orchestrator/app/mcp/policy.py
  - services/agent-orchestrator/app/mcp/runtime.py
  - services/agent-orchestrator/app/api/agents_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_role_catalog.py
  - services/agent-orchestrator/tests/test/test_role_readiness.py
---
# Feature: Role Catalog & Readiness Alignment

## Description

Hiện có 5 role trong `models.bindings` (`test_architect`, `analyzer`, `optimizer`, `runner_healer`, `orchestrator`) nhưng chỉ 2 role thực sự gọi LLM (`TestArchitect` và `BrowserCoderAgent` chạy qua `AgentRuntime.run_step`), 3 role còn lại là tác nhân tất định; `BrowserCoderAgent` lại truyền `mcp_role="browser_coder"` trong khi vocabulary `ROLES` chỉ có `optimizer`, khiến rule policy MCP viết theo role không khớp. F-094 lập **một nguồn catalog vai trò** khai `uses_llm`, `mcp_policy_role`, `prompt_id` và alias `browser_coder` → `optimizer`, khớp đúng 5 key `models.bindings` hiện có; `LLMFactory.status()`/`/healthz` chỉ đòi bindings cho role `uses_llm=true`; policy MCP + spawn gate chuẩn hoá alias về role chuẩn; và `GET /agents/roles` phơi danh sách role kèm trạng thái binding + prompt id/version sau token gate.

## Business Intent

Readiness báo `degraded` vì 3 role không hề gọi LLM chưa có binding là tín hiệu sai, chặn oan vận hành và làm mờ role thực sự cần cấu hình; đồng thời rule policy MCP viết cho `optimizer` không bảo vệ/cho phép đúng BrowserCoder do lệch alias. Mục đích là để người vận hành thấy đúng "hệ thống đã sẵn sàng cho phần cần LLM chưa" và có một danh mục vai trò duy nhất làm nguồn sự thật cho bindings, profile, prompt và policy.

## Flow Summary

**Main:** `GET /agents/roles` sau token gate đọc catalog vai trò + `models.bindings` hiệu lực → trả 5 role theo thứ tự cố định kèm `uses_llm`, binding state, `mcp_policy_role`, `prompt_id`/`prompt_version`; `LLMFactory.status()` (và block `models` của `GET /healthz`) tính `missing_roles` chỉ trên tập role `uses_llm=true`; policy MCP + spawn gate ánh xạ `browser_coder` → `optimizer` để rule theo role khớp.

**Alternate:** 3 role tất định (`analyzer`, `runner_healer`, `orchestrator`) unbound ⇒ readiness vẫn `ready`; `GET /models/bindings` vẫn trả đủ 5 key (null cho role chưa bind) với `missing_roles` map-level như F-059; policy cũ khai `when.role=["browser_coder"]` vẫn hợp lệ và khớp BrowserCoder sau chuẩn hoá.

**Error:** thiếu/sai token gọi `/agents/roles` ⇒ 401 trước khi đọc; app boot mặc định (`DEFAULT_SETTING_KEYS = ()`) hoặc thiếu key cần thiết ⇒ route trả typed 503 `not_registered` (không 500) và app vẫn boot; thiếu binding/provider cho `test_architect` hoặc `optimizer` ⇒ readiness `degraded` với `missing_roles` chỉ gồm role gọi LLM còn thiếu; rule policy chỉ cho role khác ⇒ BrowserCoder bị từ chối theo default-deny/deny của F-065.

## Acceptance Criteria

- AC-7 (Must): Given app có `SHIPPED_SETTING_KEYS` (đăng ký `models.bindings`) và client có token, when gọi `GET /agents/roles`, then 200 trả đúng 5 role hiện có theo thứ tự cố định (`test_architect`, `analyzer`, `optimizer`, `runner_healer`, `orchestrator`), mỗi role có tối thiểu `role`, `uses_llm` (chỉ `test_architect` và `optimizer` = true), `mcp_policy_role`, `prompt_id` + `prompt_version` mặc định (F-095 AC-13/14; role không gọi LLM là `null`/rỗng — OD-4) và binding state theo `models.bindings` hiệu lực; thiếu/sai token → 401 trước khi đọc; `GET /models/bindings` giữ nguyên 5 key + shape `{bindings, revision, etag, missing_roles}`. [nguồn: phu-luc-P8 §D F-094(1) "`GET /agents/roles` liệt kê từng role: `uses_llm`, binding state, prompt id/version; 5 key `models.bindings` không đổi"; module-brief §Purpose "catalog vai trò một nguồn (uses_llm, mcp policy role, prompt id) khớp 5 key models.bindings hiện có"; services/agent-orchestrator/app/models/bindings.py:21-27; services/agent-orchestrator/app/llm/factory.py; services/agent-orchestrator/app/api/server.py:223-243]
- AC-8 (Must): Given catalog vai trò một nguồn (`app/agents/catalog.py`, mới — tên do design chốt), when đối chiếu, then tập role của catalog == tập key `models.bindings.ROLES` (đúng 5 role, không thêm/bớt/đổi tên); `uses_llm`, `mcp_policy_role`, `prompt_id`, danh sách alias chỉ khai ở catalog, còn `ROLES`/bindings, `LLMFactory` readiness/role resolution, prompt registry và `McpPolicy`/`RunBindings` đọc hoặc đối chiếu từ catalog (identity test: mỗi `prompt_id` default tồn tại trong registry F-095; tập role cần cho readiness == tập `uses_llm=true`; alias chỉ xuất hiện trong catalog); không còn bảng role thứ hai hard-code lệch nhau. [nguồn: module-brief §Purpose "catalog vai trò một nguồn (uses_llm, mcp policy role, prompt id) khớp 5 key models.bindings hiện có"; phu-luc-P8 §C F-094 "Một nguồn role (`uses_llm`, mcp policy role, prompt id); reconcile `ROLES` 5 vs 2 vai trò gọi LLM + `mcp_role=browser_coder`"; §C seam "`app/agents/catalog.py` (mới); `app/models/bindings.py:21-27`; `app/llm/factory.py`"]
- AC-9 (Must): Given providers đã cấu hình và bindings chỉ đặt cho `test_architect` + `optimizer`, còn `analyzer`, `runner_healer`, `orchestrator` để `null`, when gọi `LLMFactory.status()` và `GET /healthz`, then `status == "ready"`, `missing_roles == []`, `/healthz.models.status == "ready"`; thiếu binding/provider cho một trong hai role gọi LLM → `"degraded"` với `missing_roles` chỉ gồm role gọi LLM còn thiếu (không bao giờ chứa role tất định); không có provider ⇒ `"unconfigured"` như hiện tại; `GET /models/bindings` vẫn trả đủ 5 key (null cho role chưa bind) và `missing_roles` map-level giữ nguyên hành vi F-059; các test hiện kiểm readiness 5 role (`tests/test/test_model_bindings.py`, `test_llm_factory.py`, `test_review_llm_agent_fixes.py`) được QA cập nhật theo hợp đồng mới. [nguồn: phu-luc-P8 §D F-094(2) "readiness = ready khi 2 role LLM (test_architect, optimizer) đã bound, không bị chặn bởi 3 role tất định (test thiếu bindings của analyzer/runner_healer/orchestrator)"; module-brief §Purpose "readiness chỉ đòi vai trò thực sự gọi LLM"; services/agent-orchestrator/app/llm/factory.py:339-364; services/agent-orchestrator/app/api/server.py:246-266; services/agent-orchestrator/tests/test/test_model_bindings.py:10-13,248-253,530-535]
- AC-10 (Must): Given BrowserCoder step chạy policy MCP với `mcp_role="browser_coder"` và policy có rule allow tool với `when.role=["optimizer"]`, when đánh giá policy (`decide`/`execute`/decision rows/simulate) hoặc spawn gate (`connection_condition_met`), then `browser_coder` được ánh xạ về role chuẩn `optimizer` nên rule theo `optimizer` khớp và BrowserCoder được phép; rule cũ khai `when.role=["browser_coder"]` vẫn được đọc/validate hợp lệ (alias chuẩn hoá về `optimizer`) và vẫn khớp BrowserCoder; rule chỉ cho role khác (`test_architect`) không mở quyền cho BrowserCoder (deny/default-deny F-065 giữ nguyên); spawn gate coi rule `when.role=["browser_coder"]` là thoả mãn (không còn rule vô hình vì alias ngoài `ROLES`). [nguồn: phu-luc-P8 §D F-094(3) "BrowserCoder được policy MCP đánh giá theo role chuẩn (`browser_coder` alias được ánh xạ); rule theo role khớp, legacy alias đọc được."; §C seam "`app/browser/browser_coder.py:229`; `app/mcp/policy.py:191-249`"; services/agent-orchestrator/app/mcp/policy.py:157-201; services/agent-orchestrator/app/mcp/runtime.py:92-102]
- AC-11 (Must): Given step của `TestArchitect` và step của `BrowserCoderAgent` cùng chạy trên một settings store, when tra profile/prompt/policy role theo role, then step `TestArchitect` nhận profile + prompt + policy role của `test_architect`, step `BrowserCoderAgent` nhận của `optimizer` (prompt BrowserCoder, `mcp_policy_role` mặc định `optimizer`, `mcp_role="browser_coder"` chuẩn hoá theo AC-10); `mcp_policy_role` khác trong profile hiệu lực được dùng khi đánh giá policy của step (nếu hợp lệ theo F-093 AC-2); không áp chéo profile/prompt giữa hai role; role tất định không bao giờ gọi LLM và không đọc profile. [nguồn: phu-luc-P8 §C F-094 "reconcile `ROLES` 5 vs 2 vai trò gọi LLM + `mcp_role=browser_coder`"; module-brief §Purpose "catalog vai trò một nguồn (uses_llm, mcp policy role, prompt id)" và "profile theo vai trò ... mcp_policy_role"; services/agent-orchestrator/app/browser/browser_coder.py:229; services/agent-orchestrator/app/agents/runtime.py:633] [derived: cơ chế gắn role cho step do solution designer chốt — OD-5]
- AC-12 (Must): Given app boot với cấu hình mặc định (`create_app()` không truyền key, `DEFAULT_SETTING_KEYS = ()`) hoặc registry của app thiếu key `models.bindings`/`agents.profiles`, when client đã qua bước auth gọi `/agents/roles` hoặc `/agents/profiles`, then app vẫn boot thành công và route trả lỗi typed 503 `not_registered` (không 500) với 0 row ghi; khi app có `SHIPPED_SETTING_KEYS` thì cả hai route trả 200; caller thiếu/sai token vẫn bị 401 trước khi chạm logic key. [nguồn: module-brief §Purpose; phu-luc-P8 §A.2 "không có settings row P8 ⇒ hành vi, prompt, payload ... y hệt hiện tại."; services/agent-orchestrator/app/api/skills_router.py:35-41 (mẫu 503 `not_registered`); services/agent-orchestrator/app/api/server.py:415-418]

## In Scope

- Module mới `app/agents/catalog.py`: nguồn duy nhất cho 5 role (`role`, `uses_llm`, `mcp_policy_role`, `prompt_id`, alias `browser_coder` → `optimizer`) khớp 5 key `models.bindings`
- `app/models/bindings.py`: `ROLES`/kiểm tra role đối chiếu catalog; giữ nguyên 5 key, thứ tự, kiểu binding 4 field, `GET/PUT /models/bindings` và `missing_roles` map-level
- `app/llm/factory.py` + block `models` của `/healthz` (`app/api/server.py:246-266`): `missing_roles`/`degraded`/`ready` chỉ tính trên role `uses_llm=true`; cập nhật test readiness hiện có theo hợp đồng mới
- `app/mcp/policy.py` + `app/mcp/runtime.py` + `app/browser/browser_coder.py`: chuẩn hoá `browser_coder` → `optimizer` ở biên đánh giá policy và spawn gate; legacy alias `browser_coder` được đọc/validate
- `GET /agents/roles` trong `app/api/agents_router.py` (mới) sau `_require_settings_token`; 503 `not_registered` khi thiếu key; một dòng `include_router` trong `app/api/server.py`
- Sửa các test readiness hiện có đang pin 5 role (`tests/test/test_model_bindings.py`, `test_llm_factory.py`, `test_review_llm_agent_fixes.py`) do QA sở hữu

## Out of Scope

- Không thêm/bớt/đổi tên role trong `models.bindings`; không đổi shape `GET/PUT /models/bindings` hay `missing_roles` map-level (F-059)
- Không thực thi LLM cho role tất định; không đổi luồng/agent logic của `analyzer`/`runner_healer`/`orchestrator`
- Không đổi thuật toán precedence/ngữ nghĩa policy F-065 ngoài chuẩn hoá alias; không nới quyền policy cho role khác
- Không lưu/đọc secret, không thêm UI, không migration schema, không thêm dependency runtime
- Không sửa module đã phát hành ngoài seam nêu; không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator cục bộ (có token TM-1) | read | `GET /agents/roles` sau token gate; thấy binding state + prompt id/version, không thấy secret |
| Caller chưa xác thực | none | 401 trước khi đọc |
| `LLMFactory`/`/healthz` (M-009/M-016) | consume catalog | `missing_roles`/`degraded`/`ready` chỉ trên role `uses_llm=true` |
| `McpPolicy`/`RunBindings` (M-018) + `BrowserCoderAgent` | consume catalog | Role đánh giá chuẩn `optimizer`; legacy alias `browser_coder` chuẩn hoá khi đọc |
| `TestArchitect`/`BrowserCoderAgent` | consume catalog | Nhận `prompt_id`, `mcp_policy_role`, profile theo role của mình |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| RoleCatalogEntry | `role` (1 trong 5 key `models.bindings`), `uses_llm: bool`, `mcp_policy_role: str`, `prompt_id: str|null`, alias list; nguồn duy nhất |
| RoleAlias | `browser_coder` → `optimizer` (legacy alias đọc được, chuẩn hoá về canonical) |
| RoleStatus (response `GET /agents/roles`) | `role`, `uses_llm`, binding state (bound/missing), `mcp_policy_role`, `prompt_id`, `prompt_version`, thứ tự cố định |
| ReadinessStatus (`LLMFactory.status()`/`/healthz.models`) | `status` ∈ {`ready`, `degraded`, `unconfigured`, `not_registered`}, `missing_roles` chỉ gồm role `uses_llm=true` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-5 | Catalog vai trò một nguồn: 5 role = key `models.bindings`; `uses_llm=true` chỉ `test_architect`, `optimizer`; alias `browser_coder` → `optimizer`; `prompt_id`, `mcp_policy_role`, readiness đọc từ catalog | catalog/readiness/policy | module-brief §Purpose; phu-luc-P8 §C/§D F-094 |
| BR-6 | Readiness chỉ đòi role `uses_llm=true`; `GET /models/bindings` giữ shape + 5 key + `missing_roles` map-level như F-059 | readiness/bindings | phu-luc-P8 §D F-094(2); factory.py:339-364; server.py:246-266 |
| BR-7 | BrowserCoder policy MCP đánh giá theo role chuẩn `optimizer`; legacy alias `browser_coder` chuẩn hoá/đọc được; rule role khác không mở quyền; spawn gate coi alias thoả | MCP policy + spawn gate | phu-luc-P8 §D F-094(3); browser_coder.py:229; policy.py:157-201; mcp/runtime.py:92-102 |
| BR-10 | Back-compat: không row P8 ⇒ hành vi/prompt/payload y hệt hiện tại; M-028 không migration/dependency mới | cross-cutting | phu-luc-P8 §A.1-§A.2, §A.6, §F |

## Testing Strategy

Test bắt buộc (phu-luc-P8 §G): `services/agent-orchestrator/tests/test/test_role_catalog.py` (identity catalog ↔ `ROLES` ↔ registry prompt, `GET /agents/roles` 401/200, binding state, alias, policy `browser_coder`/`optimizer`/role khác, spawn gate, 503 khi thiếu key) và `services/agent-orchestrator/tests/test/test_role_readiness.py` (ready với 2 LLM role bound + 3 role tất định null; degraded chỉ khi thiếu LLM role; `missing_roles` chỉ LLM role; `/healthz.models`; `GET /models/bindings` không đổi). Cập nhật test hiện có pin readiness 5 role: `tests/test/test_model_bindings.py`, `tests/test/test_llm_factory.py`, `tests/test/test_review_llm_agent_fixes.py`. Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py tests/test/test_review_llm_agent_fixes.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py` (cwd `.`); gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Không gọi model thật, không gọi mạng. (QA wave 1 có thể mở rộng chi tiết.)
