---
module-id: M-005
module-name: "Dịch vụ Orchestrator"
slug: dich-vu-orchestrator
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-28T10:11:47Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-002","M-003","M-004"]
metrics:
  features-in-scope: 3
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Dịch vụ Orchestrator

## Purpose

bộ não điều phối — `OrchestratorAgent` + `TestArchitectAgent` + cầu FastAPI/WebSocket (KB-003, KB-006, KB-015).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-005 |
| Slug | dich-vu-orchestrator |
| Primary service | `—` |
| Depends-on | M-002, M-003, M-004 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-014 | OrchestratorAgent & TaskStep DAG | planned |
| F-015 | TestArchitectAgent | planned |
| F-016 | FastAPI + WebSocket bridge | planned |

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
