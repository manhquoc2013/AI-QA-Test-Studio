---
module-id: M-028
module-name: "Agent Profiles & Role Catalog"
slug: agent-profiles
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:56:05Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-004","M-014","M-015","M-016","M-018"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Agent Profiles & Role Catalog

## Purpose

Cấu hình agent & các tác nhân: profile theo vai trò trong settings có kiểu (prompt_id/version, temperature, max_tokens_cap, effort_min/max, skill_allowlist, mcp_policy_role, budget_tokens) với override theo scope + audit; catalog vai trò một nguồn (uses_llm, mcp policy role, prompt id) khớp 5 key models.bindings hiện có, readiness chỉ đòi vai trò thực sự gọi LLM; prompt template có version, mặc định byte-identical với hằng số hiện tại. Không lưu secret trong profile, không cho chạy mã, không đổi key models.bindings.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-028 |
| Slug | agent-profiles |
| Primary service | `—` |
| Depends-on | M-004, M-014, M-015, M-016, M-018 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-093 | Agent Profile Registry | planned |
| F-094 | Role Catalog & Readiness Alignment | planned |
| F-095 | Prompt Template Registry & Versioning | planned |
| F-125 | Role Catalog Tier & Complexity Inputs | planned |

## Business Rules (scoped)

| ID | Rule | Type | Applies-to | Severity | Source |
|---|---|---|---|---|---|

## Entities + Relationships (scoped)

```yaml
entities: []
relationships: []
state-machines: []
```

## NFRs Applicable

| Area | Requirement | Target | Source |
|---|---|---|---|
| Performance | | | |
| Security | | | |
| Reliability | | | |
| Audit/Logging | | | |
