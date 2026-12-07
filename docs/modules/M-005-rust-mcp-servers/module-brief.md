---
module-id: M-005
module-name: "Rust MCP Servers & IPC Contract"
slug: rust-mcp-servers
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-30T03:10:36Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: []
metrics:
  features-in-scope: 3
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Rust MCP Servers & IPC Contract

## Purpose

Rust MCP servers qa-runner-mcp (thực thi test + evidence) và qa-workspace-mcp (filesystem workspace + diff an toàn), cùng một nguồn hợp đồng IPC dùng chung (JSON Schema/OpenAPI) giữa Rust và Python với test contract trong CI.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-005 |
| Slug | rust-mcp-servers |
| Primary service | `—` |
| Depends-on | none |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-016 | Shared IPC Contract (Rust ↔ Python) | planned |
| F-017 | qa-runner-mcp (Test Execution & Evidence) | planned |
| F-018 | qa-workspace-mcp (Safe Filesystem & Diff) | planned |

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
