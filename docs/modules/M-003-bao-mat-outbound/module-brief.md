---
module-id: M-003
module-name: "Bảo mật outbound (Zero-Leak)"
slug: bao-mat-outbound
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-28T10:09:31Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-001"]
metrics:
  features-in-scope: 2
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Bảo mật outbound (Zero-Leak)

## Purpose

không một chuỗi nào rời tiến trình tới LLM hoặc file log mà chưa qua `SecretMasker` (KB-012).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-003 |
| Slug | bao-mat-outbound |
| Primary service | `—` |
| Depends-on | M-001 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-008 | SecretMasker | planned |
| F-009 | Cổng outbound duy nhất | planned |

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
