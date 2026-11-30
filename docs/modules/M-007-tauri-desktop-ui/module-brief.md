---
module-id: M-007
module-name: "Tauri Desktop UI & Supervisor"
slug: tauri-desktop-ui
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-30T03:11:18Z"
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

# Module Brief: Tauri Desktop UI & Supervisor

## Purpose

Tauri v2 desktop shell 3 cột (Test Explorer / Workspace+Diff+Evidence / Agent Stream+Quick Chat) theo §8, với supervisor.rs giám sát Python sidecar & MCP servers, đảm bảo không còn tiến trình con mồ côi (§7.2).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-007 |
| Slug | tauri-desktop-ui |
| Primary service | `—` |
| Depends-on | none |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-023 | 3-Pane Desktop Layout (Tauri v2 + React/TS) | planned |
| F-024 | supervisor.rs (Process Lifecycle, No Orphans) | planned |
| F-025 | React Components & WebSocket Hooks | planned |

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
