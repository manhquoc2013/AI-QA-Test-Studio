---
module-id: M-006
module-name: "Lớp MCP runtime (Rust)"
slug: lop-mcp-runtime
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-28T10:11:51Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-005"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Lớp MCP runtime (Rust)

## Purpose

đưa mọi tác vụ nặng/không an toàn ra khỏi tiến trình chính qua MCP (bất biến 1) và ánh xạ case lên UI thật (KB-010, KB-015).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-006 |
| Slug | lop-mcp-runtime |
| Primary service | `—` |
| Depends-on | M-005 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-017 | qa-runner-mcp | planned |
| F-018 | qa-workspace-mcp | planned |
| F-019 | Cầu @playwright/mcp + Accessibility Tree rút gọn | planned |
| F-020 | BrowserCoderAgent (bind + sinh POM) | planned |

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
