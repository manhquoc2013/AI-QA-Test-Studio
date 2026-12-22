---
module-id: M-002
module-name: "Core Storage (SQLite WAL + FTS5)"
slug: core-storage
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-30T03:08:43Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: []
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Core Storage (SQLite WAL + FTS5)

## Purpose

Lưu trữ SOP & trạng thái dự án trên SQLite WAL + FTS5 (9 bảng §4.1), lớp repository chuẩn hoá với single-writer queue, và các Pydantic model cho SOP Artifact (§4.2).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-002 |
| Slug | core-storage |
| Primary service | `—` |
| Depends-on | none |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-005 | Single-Writer Queue & FTS5 Rebuild Separation | planned |
| F-006 | SQLite WAL + FTS5 Schema (9 tables) | planned |
| F-007 | Repository Layer & SOP Pydantic Models | planned |
| F-106 | TestSuite Storage & Schema v9 | planned |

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
