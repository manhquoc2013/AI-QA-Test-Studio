---
module-id: M-009
module-name: "Runtime Platform"
slug: runtime-platform
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-08T11:44:22Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-002","M-005"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Runtime Platform

## Purpose

Nền tảng chạy của AI-QA-Test-Studio (Phase P0): một Orchestrator service FastAPI chỉ bind loopback có gate token, phát đủ 7 sự kiện WS cho desktop UI; vòng đời project bền qua migration SQLite dựa trên PRAGMA user_version; Orchestrator DAG chạy được checkpoint/resume/cancel trên bảng task_steps; và tool snapshot trở thành tool IPC thứ 7 (additive) mà cả phía Rust lẫn Python cùng thấy.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-009 |
| Slug | runtime-platform |
| Primary service | `—` |
| Depends-on | M-002, M-005 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-026 | WS/HTTP Bridge | planned |
| F-027 | Project Lifecycle &amp; Migration | planned |
| F-028 | Orchestrator DAG (checkpoint/resume/cancel) | planned |
| F-029 | Tool snapshot (7th IPC tool) | planned |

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
