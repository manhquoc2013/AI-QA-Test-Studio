---
module-id: M-004
module-name: "Tiếp nhận & chunking"
slug: tiep-nhan-va-chunking
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-28T10:11:43Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-002","M-003"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Tiếp nhận & chunking

## Purpose

biến chat/tài liệu thô thành ngữ cảnh có cấu trúc, có chỉ mục, và sinh theo lô không vỡ JSON (KB-004, KB-005).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-004 |
| Slug | tiep-nhan-va-chunking |
| Primary service | `—` |
| Depends-on | M-002, M-003 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-010 | Intent Router (4 mode) | planned |
| F-011 | Parser tài liệu | planned |
| F-012 | Chunker + chỉ mục | planned |
| F-013 | Vòng lặp Auto-Continuation | planned |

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
